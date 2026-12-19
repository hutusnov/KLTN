"""Compare synthetic lab paths with a pinned offline NP-Guard executable."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from scripts.compare_npguard_ticket import ROOT, analyzer, check, digest, read
from scripts.synthetic_lab import generate, helper, model, verify


def compare(binary, out, cases=generate):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(ROOT.parent / "docs/experiments/npguard-ticket.json")["binarySha256"], "Binary mismatch")
    out.mkdir()
    cache, rows = {}, []
    start = datetime.now(timezone.utc).isoformat()
    for layout in ("single", "split"):
        for case, files in cases(layout == "split"):
            sentinel = helper("sentinel", files["controls"]["sentinel"]["namespace"])
            snapshots = {}
            for stage in ("opened", "before", "after"):
                docs = files[stage]["items"]
                tam = files["open_tam" if stage == "opened" else "tam"]
                actual = model(docs, tam)
                extended = verify(docs, tam, sentinel, actual)
                check(len(extended["relations"]) == 18 and
                      all(r["source"] != r["destination"] for r in extended["relations"]), case)
                key = digest([docs, extended])
                snapshots[stage] = key
                if key not in cache:
                    analyze = analyzer(binary, out, layout, [], {"all": extended})
                    cache[key] = analyze(key, docs)["all"]
                predicted = {k.split("/", 1)[1]: v for k, v in cache[key].items()}
                expected = {r["id"]: "under-permission" if r["expected"] == "allow" else "over-permission"
                            for r in tam["relations"] if r["expected"] != actual[r["id"]]}
                check(predicted == expected, (layout, case, stage, predicted, expected))
                check(stage == "after" or not predicted, stage)
            check(predicted == {rid: label for rid, label in files["static_labels"].items()
                                if label != "match"}, (layout, case, "static labels"))
            rows.append(dict(layout=layout, case=case, snapshots=snapshots, drift=predicted,
                             missed=sorted(set(predicted) - set(files["plan"]["selected"])),
                             fallback=files["plan"]["fallbackReason"]))
    return dict(start=start, end=datetime.now(timezone.utc).isoformat(), runtimeExecuted=False,
                binarySha256=sha, uniqueInputs=len(cache), rows=rows)


if __name__ == "__main__":
    dest = Path(sys.argv[2])
    result = compare(Path(sys.argv[1]).resolve(), dest)
    (dest / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
