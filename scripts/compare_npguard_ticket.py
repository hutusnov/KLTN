"""Cross-check both Train Ticket TAMs against netpolicy list, offline only."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

import yaml

from scripts.rq2_extended_pilot import ROOT, load, read, review_tam, edits, check, digest
from scripts.compare_npguard import project


def analyzer(binary, dest, app, common, variants):
    prefix = yaml.safe_dump_all(common, explicit_start=True, sort_keys=False)

    def analyze(name, items):
        d = dest / name
        d.mkdir()
        text = prefix + yaml.safe_dump_all(items, explicit_start=True, sort_keys=False)
        (d / "input.yaml").write_text(text, encoding="utf8")
        proc = subprocess.run([binary, "list", "--dirpath", str(d), "-o", "json"],
                              capture_output=True, timeout=90)
        (d / "diagnostic.log").write_bytes(proc.stderr)
        (d / "connections.json").write_bytes(proc.stdout)
        proc.check_returncode()
        check(not proc.stderr.strip(), name)
        connections = json.loads(proc.stdout)
        return {k: project({app: {"tam": v}}, connections) for k, v in variants.items()}

    return analyze


def run(binary, dest):
    app = "train-ticket"
    manifest, tam, _ = load(app, 1)
    folder = ROOT / "applications/train-ticket/generated"
    common = manifest["items"] + read(folder / "control-policies.json")["items"]
    policies = read(folder / "baseline.json")["items"]
    variants = {"static": tam, "review": review_tam(tam)}
    tables = {}
    for key, matrix in variants.items():
        path = ROOT.parent / f"docs/experiments/train-ticket-{key}.csv"
        with path.open(encoding="utf-8-sig") as stream:
            rows = list(csv.DictReader(stream))
        tables[key] = {r["afterSha256"]: r for r in rows}
        check(len(rows) == len(tables[key]) == 204, key)
        check(all(r["source"] != r["destination"] for r in matrix["relations"]), key)
    dest.mkdir()
    meta = dict(start=datetime.now(timezone.utc).isoformat(), runtimeExecuted=False,
                binarySha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                commonDigest=digest(common), baselineDigest=digest(policies),
                tamDigests={k: digest(v) for k, v in variants.items()})
    analyze = analyzer(binary, dest, app, common, variants)
    check(not any(analyze("baseline", policies).values()), "Baseline drift")
    results = []
    for target, mode, changed in edits(policies):
        sha = digest(changed)
        predictions = analyze(sha, changed)
        for k, labels in predictions.items():
            row = tables[k].pop(sha)
            check((target, mode) == (row["target"], row["mutation"]), sha)
            modeled = set(row["modeledDrift"].split())
            results.append(dict(target=target, mutation=mode, tam=k, afterSha256=sha,
                                drift=json.dumps(labels, sort_keys=True), agrees=set(labels) == modeled,
                                missedByS2=" ".join(sorted(set(labels) - set(row["selected"].split())))))
    check(not any(tables.values()), "Missing inputs")
    with (dest / "comparison.csv").open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    meta["end"] = datetime.now(timezone.utc).isoformat()
    (dest / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf8")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
