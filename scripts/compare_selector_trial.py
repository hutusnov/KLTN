"""Check transferred selectors with NP-Guard and replay the matching kind trials."""
import argparse
import hashlib
from pathlib import Path

from scripts.compare_npguard_ticket import analyzer, ROOT
from scripts.replay_synthetic_lab import replay
from scripts.run_selector_trial import CASES, inputs, check, save, read


def predict(binary, output):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(ROOT.parent / "docs/experiments/npguard-ticket.json")["binarySha256"], "Binary")
    output.mkdir()
    predictions = {}
    for case in CASES:
        files = inputs(case)
        tool = analyzer(binary, output, case, [], {"all": files["tam"]})
        for stage in ("before", "after"):
            rows = tool(case + "-" + stage, files[stage]["items"])["all"]
            labels = {k.split("/", 1)[1]: v for k, v in rows.items()}
            if stage == "before":
                check(not labels, "Baseline mismatch")
            else:
                check(labels == {k: v for k, v in files["static_labels"].items() if v != "match"}, case)
                predictions[case] = labels
    return dict(binarySha256=sha, predictions=predictions)


def compare(data, result):
    observations = {}
    for case in CASES:
        root = data / case / "trial"
        row = replay(root, "single", case)
        check(row["referenceDrift"] == result["predictions"][case], case)
        run = read(root / "run.json")
        cluster = read(root / "cluster.json")
        check(len(cluster["nodes"]["items"]) == 1, "Node count")
        observations[case] = dict(run=run, comparison=row,
                                  kubernetes=cluster["server"]["serverVersion"]["gitVersion"],
                                  cilium=cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"])
    check(len({o["run"]["commit"] for o in observations.values()}) == 1, "Mixed commits")
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archives", type=Path)
    args = parser.parse_args()
    result = predict(args.binary.resolve(), args.output)
    if args.archives:
        result["observations"] = compare(args.archives, result)
    save(args.output / "summary.json", result)
