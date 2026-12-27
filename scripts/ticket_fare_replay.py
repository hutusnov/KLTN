"""Replay the price/train cohort from extracted GitHub artifacts in both orders."""
from pathlib import Path
import sys
from scripts.ticket_order import compare, audit, check, read, save
from scripts.run_ticket_slice import FARES, inputs

RUNS = {"reference": ("50642984717", "3f0433ec1ec5ecc2ff409af890571d7fd1f440d5"),
        "selected": ("50641534152", "1cec6cad75cc0f2a3b8735e1df726f1ddaa8025d")}


def verify(parent):
    earlier = {r["id"] for r in inputs("peer-mismatch")["tam"]["relations"]}
    ids, seen, pairs = set(), set(), []
    for case, (_, rid, label) in FARES.items():
        logs = []
        for order, (run, sha) in RUNS.items():
            root = parent / f"ticket-{case}-{run}-1" / "trial"
            data = audit(root, case)
            check(data["commit"] == sha and data["first"] == order, "Unexpected trial provenance")
            current = {r["id"] for r in read(root / "tam.json")["relations"]}
            check(not ids or ids == current, "Different TAM coverage")
            ids = current
            for stage in data["stages"]:
                ev = read(root / stage / "synthetic/evidence.json")
                check(ev["runId"] not in seen, "Duplicate stage")
                seen.add(ev["runId"])
            logs.append(data)
        record = compare(*logs)
        check(record["drift"] == ({rid: label} if rid else {}), "Wrong target")
        pairs.append(record)
    check(len(seen) == 30 and len(ids - earlier) == 10, "Incomplete paired coverage")
    return dict(runtimeExecuted=False, origins=RUNS, stageCount=len(seen), newRelationIds=sorted(ids-earlier),
                commonRelationIds=sorted(ids & earlier), distinctRelations=len(ids | earlier), pairs=pairs)


if __name__ == "__main__":
    save(Path(sys.argv[2]), verify(Path(sys.argv[1])))
