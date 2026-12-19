"""Compare both strategy orders on the same three Train Ticket service mutations."""
from pathlib import Path
import sys

from scripts.audit_ticket_slice import WEB, audit, check, read, save


def compare(a, b):
    check(a.get("first", "reference") == "reference" and b["first"] == "selected", "Wrong order")
    for key in ("case", "config", "kubernetes", "cilium", "selected", "comparison"):
        check(a[key] == b[key], "Different " + key)
    for stage in a["stages"]:
        for key in ("attempts", "probePods", "exitCode"):
            check(a["stages"][stage][key] == b["stages"][stage][key], stage)
    return dict(case=a["case"], drift=a["comparison"]["referenceDrift"],
                selectedExit=b["stages"]["selected"]["exitCode"],
                fullExit=b["stages"]["reference"]["exitCode"],
                times=[dict(first=row.get("first", "reference"),
                            full=row["stages"]["reference"]["seconds"],
                            selected=row["stages"]["selected"]["seconds"]) for row in (a, b)])


def paired(roots):
    old, new = [], []
    for case, left, right in zip(WEB, roots[:3], roots[3:], strict=True):
        for key in ("tam", "controls", "before", "after", "open_tam", "opened", "plan", "sequence"):
            check(read(left / (key + ".json")) == read(right / (key + ".json")), key)
        old.append(audit(left, case))
        new.append(audit(right, case))
    check({row["case"]: row for row in old} ==
          read(Path(__file__).resolve().parents[1] / "docs/experiments/ticket-web.json"), "First run mismatch")
    check(len({row["commit"] for row in new}) == 1, "Mixed revisions")
    return dict(pairs=[compare(a, b) for a, b in zip(old, new)], selectedFirst=new)


if __name__ == "__main__":
    *roots, out = map(Path, sys.argv[1:])
    save(out, paired(roots))
