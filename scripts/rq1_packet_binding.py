"""Match anonymous review inputs to S1 archives without scoring any labels."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from scripts.replay_s2_ec2 import APPS, ROOT, match_archive, records, read, check


def signature(items):
    names = {(x["metadata"]["namespace"], x["metadata"]["name"]) for x in items}
    check(len(names) == len(items) and all(x["kind"] == "NetworkPolicy" for x in items), "Policy set")
    return tuple(sorted(json.dumps(x, sort_keys=True) for x in items))


def packet(folder, slot):
    result = {}
    with ZipFile(folder / (slot + ".zip")) as z:
        check(len(z.namelist()) == len(set(z.namelist())), "Duplicate member")
        for app in APPS:
            prefix = "inputs/" + app + "/"
            manifest = z.read(prefix + "input-hashes.json")
            files = {}
            for name, expected in json.loads(manifest).items():
                raw = z.read(prefix + name)
                check(sha256(raw).hexdigest() == expected, name)
                files[name] = json.loads(raw)
            template = json.loads(z.read(f"forms/{slot}/{app}.json"))
            check(template["inputManifestSha256"] == sha256(manifest).hexdigest(), app)
            page = z.read(app + ".html").decode()
            payload = json.loads(page.split('id="payload">', 1)[1].split("</script>", 1)[0])
            check(payload == dict(slot=slot, files=files, template=template), "Browser payload")
            ids = {r["id"] for r in files["tam.json"]["relations"]}
            check(len(template["cases"]) == 9 and all(
                c["independentLabels"] == dict.fromkeys(ids) for c in template["cases"]), "Nonblank labels")
            result[app] = files
    return result


def audit(folder, source):
    inputs = packet(folder, "slot-1")
    check(inputs == packet(folder, "slot-2"), "Packet mismatch")
    lookup = {}
    for app, files in inputs.items():
        for i in range(1, 10):
            key = f"case-{i:02d}"
            policies = []
            for other, data in inputs.items():
                policies.extend(data[key + "/after.json" if app == other else "baseline.json"]["items"])
                policies.extend(data["control-policies.json"]["items"])
            sig = signature(policies)
            check(sig not in lookup, "Ambiguous mutation")
            lookup[sig] = (app, key)
    hashes = {p: read(ROOT / (p + "-archives.json"))["archives"] for p in ("small", "medium")}
    seen, mapping, archives = set(), {}, set()
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            profile, block, name = row["profile"], row["block"], "case%02d" % int(row["index"])
            path = source / block / name / "data.tar.xz"
            check(path not in archives, "Duplicate archive")
            archives.add(path)
            match_archive(path, hashes[profile][block][name])
            saved = records(path, "out/" + name + "/")
            for app, files in inputs.items():
                check(saved["full-matrix/" + app + "/tam.json"] == files["tam.json"], "Changed TAM")
            sig = signature([x for x in saved["after.json"] if x["kind"] == "NetworkPolicy"])
            check(sig in lookup, "Unmatched policies")
            case = lookup[sig]
            check(case[0] == row["application"] and mapping.setdefault(case, row["case"]) == row["case"],
                  "Inconsistent case identity")
            seen.add((profile, int(row["round"]), case))
    expected = {(p, n, case) for p in hashes for n in range(1, 6) for case in lookup.values()}
    check(len(archives) == 180 and seen == expected and len(set((k[0], v) for k, v in mapping.items())) == 18,
          "Incomplete coverage")
    return dict(archives=len(archives), anonymousCases=len(mapping), tamComparisons=2 * len(archives),
                evaluationEligible=False, decision="pending")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder, args.source)))
