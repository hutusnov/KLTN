"""Recompute one extracted synthetic trial without contacting Kubernetes."""
import argparse
import json
from pathlib import Path

from scripts.run_synthetic_lab import generate, steps, measure, differences, endpoints
from scripts.prepare_s2 import read, check


def replay(root, layout, case):
    files = dict(generate(layout == "split"))[case]
    for k, v in files.items():
        check(read(root / (k + ".json")) == v, k)
    seq = list(steps(files))
    check(json.loads(json.dumps(seq)) == read(root / "sequence.json"), "sequence")
    obs = {}
    for step in seq:
        name = step["stage"]
        path = root / name / "synthetic"
        labels, count, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        if inv:
            inv["endpointIdentities"] = endpoints(read(path / "evidence.json"))
            check(inv["controlConfig"] == files["controls"], name)
            for obj in files[step["snapshot"]]["items"]:
                if obj["kind"] == "Namespace":
                    meta = obj["metadata"]
                    check(inv["policySnapshot"]["namespaceLabels"][meta["name"]]["zone"]
                          == meta["labels"]["zone"], name)
        if name in ("open", "baseline", "restore"):
            check(len(labels) == 9 and set(labels.values()) == {"match"}, name)
        obs[name] = labels, count, inv
    full, n, a = obs["reference"]
    selected, m, b = obs["selected"]
    check(a == b if selected else b is None, "inventory")
    predicted = files["static_labels"]
    check(full.keys() == predicted.keys(), "scope")
    mismatch = {rid: dict(predicted=v, observed=full[rid]) for rid, v in predicted.items() if full[rid] != v}
    result = dict(fullAttempts=n, selectedAttempts=m, staticVsFull=mismatch, **differences(full, selected))
    check(result == read(root / "comparison.json"), "comparison")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", choices=["single", "split"])
    parser.add_argument("case")
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.root, args.layout, args.case), indent=2))
