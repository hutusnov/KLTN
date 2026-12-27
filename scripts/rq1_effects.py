"""Distinguish edited configurations, predicted connections and observed TAM outcomes."""
from collections import defaultdict
import hashlib
from pathlib import Path
import sys

import yaml

from scripts.compare_npguard import project
from scripts.prepare_s2 import check, prepare, read, save
from scripts.rq3_rule_delta import digest, index

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def group(rows, field):
    groups = defaultdict(list)
    for name, record in sorted(rows.items()):
        groups[record[field]].append(name)
    return list(groups.values())


def analyze(root, profile):
    plan = prepare(profile)
    meta = read(root / "metadata.json")
    check(meta.get("profile", "small") == profile and meta["binarySha256"] ==
          read(DOCS / "npguard-metadata.json")["binarySha256"], "Wrong analysis")
    reference = read(DOCS / ("npguard-comparison.json" if profile == "small" else "npguard-medium-r1.json"))
    check(reference == read(root / "comparison.json") and len(reference) == 18, "Comparison mismatch")
    check(all(r["agrees"] and not r.get("excludedTeaStoreR008") for r in reference),
          "Unexpected disagreement or excluded drift")
    observations = {r["case"]: r["fullMatrix"] for r in reference}
    check(observations.keys() == plan["cases"].keys(), "Case mismatch")
    rows = {}
    for key, case in plan["cases"].items():
        folder = key.replace("/", "_")
        path = root / folder
        for name in ("input.yaml", "connections.json", "diagnostic.log"):
            check(hashlib.sha256((path / name).read_bytes()).hexdigest() == meta["snapshots"][folder][name], key)
        check(not (path / "diagnostic.log").read_bytes().strip(), key)
        docs = list(yaml.safe_load_all((path / "input.yaml").read_bytes()))
        check(docs == case["after"], key)
        connections = read(path / "connections.json")
        predicted = project(plan["inputs"], connections)
        check(predicted == observations[key], key)
        rows[key] = dict(configuration=digest(docs), connections=digest(sorted(index(connections).items())),
                         observed=digest(observations[key]), drift=observations[key])
    return dict(groups={k: group(rows, k) for k in ("configuration", "connections", "observed")}, cases=rows)


if __name__ == "__main__":
    small, medium, out = map(Path, sys.argv[1:])
    result = {k: analyze(root, k) for k, root in (("small", small), ("medium", medium))}
    check(result["small"]["groups"] == result["medium"]["groups"], "Grouping differs by scale")
    save(out, result)
