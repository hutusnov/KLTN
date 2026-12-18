"""Compare archived NP-Guard snapshots at source, destination, protocol and port level."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from scripts.prepare_s2 import prepare, check, save
from netpolguard.remediation.core import digest


def ports(value):
    if value is None:
        return set()
    grants = set()
    for group in re.split(r";|,(?=\s*(?:TCP|UDP|SCTP) )", value):
        match = re.fullmatch(r"(TCP|UDP|SCTP) ([0-9]+(?:,[0-9]+)*)", group.strip())
        check(match, f"Unsupported changed grant: {group}")
        for number in match[2].split(","):
            check(1 <= int(number) <= 65535, number)
            grants.add((match[1], int(number)))
    return grants


def index(rows):
    result = {(r["src"], r["dst"]): r["conn"] for r in rows}
    check(len(result) == len(rows), "Duplicate pair")
    return result


def classify(base, before, after):
    tables = [index(rows) for rows in (base, before, after)]
    groups = {k: [] for k in ("restored", "remainingMissing", "remainingExtra", "newMissing", "newExtra")}
    for key in sorted(set().union(*tables)):
        values = [t.get(key) for t in tables]
        if len(set(values)) == 1:
            continue
        a, b, c = map(ports, values)
        for category, subset in (("restored", (a ^ b) - (a ^ c)),
                                 ("remainingMissing", a - b - c), ("remainingExtra", (b & c) - a),
                                 ("newMissing", (a & b) - c), ("newExtra", c - a - b)):
            groups[category].extend((*key, *g) for g in sorted(subset))
    return groups


def declared(inputs):
    out = {}
    for app, data in inputs.items():
        names = {w["id"]: f'{w["namespace"]}/{w["name"]}[Deployment]' for w in data["tam"]["workloads"]}
        for r in data["tam"]["relations"]:
            key = names[r["source"]], names[r["destination"]], r["protocol"], r["port"]
            check(key not in out, "Ambiguous TAM relation")
            out[key] = app + "/" + r["id"]
    return out


def audit(path):
    inputs = prepare("small")["inputs"]
    names = declared(inputs)
    results = []
    with ZipFile(path) as z:
        check(len(set(z.namelist())) == len(z.namelist()), "Duplicate member")
        def snapshot(prefix):
            check(not z.read(prefix + "/diagnostic.log").strip(), prefix)
            return json.loads(z.read(prefix + "/connections.json"))
        base = snapshot("baseline")
        report = json.loads(z.read("report.json"))
        for i, row in enumerate(report["cases"]):
            if row["status"] != "proposed":
                continue
            prefix = f"case{i:02d}"
            proposal = json.loads(z.read(prefix + "/proposal.json"))
            app = row["case"].split("/")[0]
            check(proposal["tamSha256"] == digest(inputs[app]["tam"])
                  and proposal["afterSha256"] == row["afterSha256"]
                  and proposal["oamSha256"] == row["oamSha256"], "Proposal binding changed")
            groups = classify(base, snapshot(prefix + "/before"), snapshot(prefix + "/after"))
            results.append(dict(case=row["case"], counts={k: len(v) for k, v in groups.items()},
                                declared={k: [names[g] for g in v if g in names] for k, v in groups.items()}))
    return dict(archiveSha256=hashlib.sha256(path.read_bytes()).hexdigest(), runtimeExecuted=False, cases=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    save(args.output, audit(args.archive))
