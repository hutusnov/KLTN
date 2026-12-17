"""Offline comparison of the Online Boutique E1 summary to two archived kind cohorts."""
import argparse
import csv
import hashlib
import json
import tarfile
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest
from scripts.audit_scale_method import INPUT
from scripts.audit_scale_oam import derive
from scripts.audit_scale_policies import compare, index
from scripts.score_single_node import read, check, verify_pairs

ROOT = Path(__file__).resolve().parents[1]
APP = "online-boutique"
GENERATED = ROOT / "benchmarks/applications" / APP / "generated"
E1 = ROOT / "docs/eks/runs/e1-20261214144050-online-boutique-1.json"
EC2 = ROOT / "docs/experiments/ec2-180"
LOCAL = ROOT / "results/s4-online-boutique-20261020-03"
CASES = {"peer-mismatch", "extra-peer", "equivalent-peer"}
FILES = ("tam", "oam", "evidence", "report")


def summary_sha256(raw):
    """Match the tracked LF text across checkouts. Raw experiment files stay byte-exact."""
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def hashed(path, sha):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == sha, path)
    return json.loads(raw)


def inputs():
    eks = read(E1)
    check(eks["diagnosticOnly"] is True and eks["application"] == APP, E1)
    originals = {k: hashed(GENERATED / Path(k).name, v) for k,v in eks["inputs"].items()}
    check(eks["commit"] == originals["inputs/profile.json"]["sourceCommit"], E1)
    cases = {c["id"]: c for c in originals["inputs/cases.json"]}
    check(cases.keys() == CASES and len(eks["cases"]) == 3 and
          {r["case"] for r in eks["cases"]} == CASES, E1)
    check(len(eks["baselines"]) == 3, E1)
    for s in eks["baselines"] + [c[k] for c in eks["cases"] for k in
                                  ("baselineBefore", "mutation", "baselineAfter")]:
        check(s["main"] == 27 and s["controls"] == 135, s["artifact"])
    check(all(not s["drift"] for s in eks["baselines"]), E1)
    return eks, originals, cases


def observe(data, tam, policies):
    check(data["tam"] == tam, "Different TAM")
    oam, evidence = data["oam"], data["evidence"]
    check(oam["strategy"] == "full-matrix" and evidence["status"] == "complete", "Partial run")
    check(verify_pairs(tam, evidence, oam) == 27, "Different replica count")
    ns = "kltn-s4-online-boutique"
    check(all(p[k]["namespace"] == ns for p in oam["plan"] for k in ("source", "destination")), ns)
    snapshot = index(evidence["policySnapshot"]["policies"])
    compare(index(policies), {k:v for k,v in snapshot.items() if k[0] == ns})
    labels = {rid: seen for rid, seen, _ in derive(tam, oam, True)}
    recorded = data["report"]["relations"]
    check(len(recorded) == 27 and labels == {x["relationId"]: x["classification"] for x in recorded},
          "Classification mismatch")
    return {k:v for k,v in labels.items() if v != "match"}


def archive(block, name, hashes, stages, extra=False):
    path = block / name / "data.tar.xz"
    check(hashlib.sha256(path.read_bytes()).hexdigest() == hashes[block.name][name], path)
    needed = {f"out/{stage}/{APP}/{k}.json" for stage in stages for k in FILES}
    if extra:
        needed.add("out/" + name + "/after.json")
    got = {}
    with tarfile.open(path, "r|xz") as tar:
        for member in tar:
            if member.name in needed:
                check(member.isfile() and member.name not in got, member.name)
                got[member.name] = json.load(tar.extractfile(member))
    check(got.keys() == needed, path)
    return [{k:got[f"out/{stage}/{APP}/{k}.json"] for k in FILES} for stage in stages], got.get(
        "out/" + name + "/after.json")


def verify_bundle(block, original, cases):
    path = block / "input.tgz"
    check(hashlib.sha256(path.read_bytes()).hexdigest() == INPUT, path)
    with tarfile.open(path) as tar:
        for key in ("app", "controls", "tam", "baseline", "control-policies"):
            filename = key + ".json"
            check(json.load(tar.extractfile(APP + "/" + filename)) == original["inputs/" + filename], key)
        source = {v["id"]: v for v in json.load(tar.extractfile(APP + "/cases.json"))}
        for name in CASES:
            for key in ("mutation", "afterSha256"):
                check(source[name][key] == cases[name][key], (name, key))


def compare_runs(source):
    eks, original, cases = inputs()
    local_hashes = read(LOCAL / "artifact-hashes.json")
    for key, sha in eks["inputs"].items():
        hashed(LOCAL / key, sha)
    tam = original["inputs/tam.json"]
    app = original["inputs/app.json"]["items"]
    base = original["inputs/baseline.json"]["items"]
    controls = original["inputs/control-policies.json"]["items"]
    hashes = read(EC2 / "small-archives.json")["archives"]
    with (EC2 / "pairs.csv").open(encoding="utf8") as f:
        rows = [r for r in csv.DictReader(f) if r["application"] == APP and
                r["profile"] == "small" and r["case"] in CASES]
    check(len(rows) == 15 and {(r["case"],int(r["round"])) for r in rows}
          == {(c,i) for c in CASES for i in range(1,6)}, "Missing cases")
    baselines, result = {}, []
    for item in eks["cases"]:
        name = item["case"]
        changed = apply_mutation(base, cases[name]["mutation"])
        check(digest(changed) == cases[name]["afterSha256"], name)
        local = []
        for stage in ("before", "mutant", "restored"):
            prefix = f"raw/{name}/{stage}/"
            files = {k: hashed(LOCAL / prefix / (k+".json"), local_hashes[prefix+k+".json"]) for k in FILES}
            local.append(observe(files, tam, (changed if stage == "mutant" else base) + controls))
        summary = [item[k]["drift"] for k in ("baselineBefore", "mutation", "baselineAfter")]
        runs = []
        for row in sorted((x for x in rows if x["case"] == name), key=lambda x:int(x["round"])):
            block = source / row["block"]
            if block.name not in baselines:
                verify_bundle(block, original, cases)
                check(read(block / "out/online-boutique-app.json") == original["inputs/app.json"], block)
                stages = archive(block, "baseline0", hashes, ["base"])[0]
                stages += archive(block, "baseline12", hashes, ["base1","base2"])[0]
                baselines[block.name] = [observe(s, tam, base + controls) for s in stages]
            case = f"case{int(row['index']):02}"
            data, snapshot = archive(block, case, hashes, [case+"/full-matrix", case+"/restored"], True)
            scoped = [o for o in snapshot if o["metadata"]["namespace"] == "kltn-s4-online-boutique"]
            check(sorted(map(digest, scoped)) == sorted(map(digest, app + controls + changed)), case)
            mutation = observe(data[0], tam, changed + controls)
            restored = observe(data[1], tam, base + controls)
            runs.append(dict(block=block.name, caseFolder=case, round=int(row["round"]),
                             during=mutation, restored=restored, matchesSummary=(
                                 all(x == summary[0] for x in baselines[block.name]) and
                                 [mutation,restored] == summary[1:])))
        result.append(dict(case=name, afterSha256=digest(changed), eksSummary=summary,
                           localWindows=local, localMatchesSummary=local == summary, ec2Small=runs))
    return dict(application=APP, diagnosticOnly=True, eksArchiveReplayed=False,
                eksSummarySha256=summary_sha256(E1.read_bytes()),
                ec2BlockBaselines=baselines, cases=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = compare_runs(args.source)
    with args.output.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
