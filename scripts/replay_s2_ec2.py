"""Retrospective coverage of S2 using pinned S0 attempts, without executing S2."""
import argparse
import csv
import hashlib
import json
import tarfile
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest
from netpolguard.probe_planner import build_plan
from scripts.audit_scale_method import INPUT
from scripts.audit_scale_oam import derive
from scripts.audit_scale_policies import compare, index
from scripts.score_single_node import check, read, verify_pairs

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments/ec2-180"
APPS = ("teastore", "online-boutique")


def match_archive(path, sha):
    check(hashlib.sha256(path.read_bytes()).hexdigest() == sha, path)


def records(path, prefix):
    wanted = {"after.json"}
    for app in APPS:
        wanted.add(f"change-aware/{app}/logical-plan.json")
        for name in ("tam", "oam", "evidence"):
            wanted.add(f"full-matrix/{app}/{name}.json")
    data = {}
    with tarfile.open(path, "r|xz") as archive:
        for entry in archive:
            key = entry.name.removeprefix(prefix)
            if entry.name.startswith(prefix) and key in wanted:
                check(entry.isfile() and key not in data, entry.name)
                data[key] = json.load(archive.extractfile(entry))
    check(wanted == data.keys(), path)
    return data


def project(tam, plan, oam, evidence, app):
    check(evidence["status"] == "complete" and oam["strategy"] == "full-matrix", app)
    verify_pairs(tam, evidence, oam)
    ids = {r["relationId"] for r in plan["selectedRelations"]}
    chosen, drift = {}, {}
    total = 0
    for rid, label, n in derive(tam, oam, True):
        key = app + "/" + rid
        total += n
        if rid in ids:
            chosen[key] = n
        if label != "match":
            drift[key] = label
    return chosen, drift, total


def replay(row, source, hashes):
    case = f"case{int(row['index']):02}"
    block = source / row["block"]
    path = block / case / "data.tar.xz"
    match_archive(path, hashes[row["profile"]][block.name][case])
    data = records(path, f"out/{case}/")
    before = read(block / "out/before.json")
    after = data["after.json"]
    target = row["application"]
    match_archive(block / "input.tgz", INPUT)
    with tarfile.open(block / "input.tgz") as archive:
        def get(name):
            return json.load(archive.extractfile(name + ".json"))
        base = get(target + "/baseline")["items"]
        spec = next(c for c in get(target + "/cases") if c["id"] == row["case"])
        tams = {app: get(app + "/tam") for app in APPS}
    changed = apply_mutation(base, spec["mutation"])
    check(digest(changed) == spec["afterSha256"], case)
    check(after == [x for x in before if x not in base] + changed, path)
    selected, drift, fallback = {}, {}, {}
    total = 0
    for app, tam in tams.items():
        directory = "full-matrix/" + app + "/"
        check(tam == data[directory + "tam.json"], path)
        plan = build_plan(tam, "change-aware", before, after, tam,
                          selection_rule="relation-endpoints-v1")
        saved = data[f"change-aware/{app}/logical-plan.json"]
        for field in ("manifestDigests", "tamSha256", "baselineTamSha256"):
            check(plan[field] == saved[field], (path, field))
        if plan["fallbackReason"]:
            fallback[app] = plan["fallbackReason"]
        evidence = data[directory + "evidence.json"]
        compare(index(after), index(evidence["policySnapshot"]["policies"]))
        kept, seen, n = project(tam, plan, data[directory + "oam.json"], evidence, app)
        selected.update(kept)
        drift.update(seen)
        total += n
    check(total == int(row["full_attempts"]), path)
    for direction in ("over", "under"):
        check(sum(x == direction+"-permission" for x in drift.values()) ==
              int(row["full_" + direction]), path)
    return dict(profile=row["profile"], round=row["round"], application=target,
                case=row["case"], block=block.name, archive=case, fullAttempts=total,
                projectedAttempts=sum(selected.values()), selected=" ".join(sorted(selected)),
                observed=" ".join(k+"="+v for k, v in sorted(drift.items())),
                missed=" ".join(sorted(drift.keys()-selected.keys())),
                fallback=json.dumps(fallback, sort_keys=True), runtimeS2=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    profiles = ("small", "medium")
    hashes = {p: read(ROOT / (p + "-archives.json"))["archives"] for p in profiles}
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    keys = {(r["block"], r["index"]) for r in rows}
    check(len(keys) == len(rows) == 180, "Pair count")
    results = [replay(row, args.source, hashes) for row in rows]
    with args.output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    for p in profiles:
        group = [r for r in results if r["profile"] == p]
        print(p, len(group), sum(r["fullAttempts"] for r in group),
              sum(r["projectedAttempts"] for r in group),
              sum(len(r["observed"].split()) for r in group),
              sum(bool(r["missed"]) for r in group))


if __name__ == "__main__":
    main()
