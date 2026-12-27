"""Verify the warning and subsequent explicit full run from extracted lab evidence."""
from pathlib import Path
import sys

from scripts.audit_s2_pair import measure
from scripts.run_scope_retry import CONFIG, check, inputs, read, save, steps, warning


def durations(timing, elapsed):
    a, b, c, d = (timing[k] for k in ("start", "guardEnd", "retry", "finish"))
    check(all(type(v) is int for v in (a, b, c, d)) and 0 <= a < b <= c < d, "Clock order")
    check(0 < elapsed <= (d - c) / 1e9, "CLI duration outside retry")
    return dict(guard=(b-a)/1e9, validation=(c-b)/1e9, retry=(d-c)/1e9,
                fullCLI=elapsed, total=(d-a)/1e9)


def audit(root, split):
    files = inputs(split)
    for k, v in files.items():
        check(read(root / (k + ".json")) == v, k)
    run = read(root / "run.json")
    check(run["fullConfig"] == CONFIG, "Probe settings")
    check(read(root / "order.json") == ["open", "baseline", "guard", "reference", "restore"], "Order")
    missing, pods = warning(files, root)
    check(missing == sorted(r["id"] for r in files["tam"]["relations"]
                            if r["destination"] == "beta"), "Guard scope")
    uid = read(root / "beta.json")["metadata"]["uid"]
    sequence = list(steps(files))
    for i in (0, 1, 2, 4):
        step = sequence[i]
        stage = step["stage"]
        labels, n, inv = measure(root / stage / "synthetic", files[step["tam"]],
                                 step["plan"], files[step["snapshot"]]["items"])
        check(n == len(labels) == 9 and inv["controlConfig"] == files["controls"], stage)
        beta, = inv["originalInventory"]["beta"]
        check(beta["uid"] == uid and beta["labels"].get("injected") ==
              (None if i == 0 else "yes"), stage)
        if i == 2:
            check(labels == files["static_labels"] and pods == inv["originalInventory"], stage)
        else:
            check(set(labels.values()) == {"match"}, stage)
    cli = read(root / "reference/synthetic.time.json")
    check(cli["exit"] == 1 and "full-matrix" in cli["cmd"], "Reference exit")
    return dict(**run, betaUid=uid, warned=missing, reference=files["static_labels"],
                seconds=durations(read(root / "timing.json"), cli["elapsed"]))


if __name__ == "__main__":
    single, split, output = map(Path, sys.argv[1:])
    results = dict(single=audit(single, False), split=audit(split, True))
    check(results["single"]["commit"] == results["split"]["commit"], "Mixed versions")
    save(output, results)
