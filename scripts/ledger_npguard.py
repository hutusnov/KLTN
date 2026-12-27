"""Static cross-check only. Never supply these predictions as runtime evidence."""
from hashlib import sha256
from pathlib import Path
import sys

from scripts.compare_npguard_ticket import analyzer
from scripts.ledger_holdout import generate, freeze, check, save
from scripts.prepare_s2 import read

ROOT = Path(__file__).resolve().parents[1]


def run(binary, out):
    check(freeze() == read(ROOT / "research-design/ledger-holdout.json"), "Changed inputs")
    digest = sha256(binary.read_bytes()).hexdigest()
    check(digest == read(ROOT / "docs/experiments/npguard-metadata.json")["binarySha256"], "Binary")
    out.mkdir()
    results = {}
    for case, data in generate():
        analyze = analyzer(binary.resolve(), out, "ledger", [], {"tam":data["tam"]})
        for stage in ("before", "after"):
            key = case + "-" + stage
            predicted = analyze(key, data[stage]["items"])["tam"]
            expected = {"ledger/" + rid: v for rid, v in data["static_labels"].items()
                        if stage == "after" and v != "match"}
            results[key] = dict(predicted=predicted, agrees=expected == predicted,
                                files={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted((out/key).iterdir())})
    return dict(binarySha256=digest, runtimeExecuted=False, results=results)


if __name__ == "__main__":
    b, folder = map(Path, sys.argv[1:])
    save(folder/"summary.json", run(b, folder))
