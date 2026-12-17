"""Replay exported medium R1 fragments without counting them as a completed block."""
import argparse
import json
from pathlib import Path

from netpolguard.probe_planner import build_plan
from scripts.audit_s2_pair import FULL, S2, audit, measure
from scripts.prepare_s2 import check, prepare, read


def replay(root):
    plan = prepare("medium")
    tams = {key: app["tam"] for key, app in plan["inputs"].items()}
    rows = [r for r in plan["schedule"] if r["round"] == 1][:6]
    seen = set()

    def register(path, app):
        token = read(path / app / "evidence.json")["runId"]
        check(token and token not in seen, "Duplicate run")
        seen.add(token)

    def baseline(path):
        for app, tam in tams.items():
            register(path, app)
            labels, tries, _ = measure(path / app, tam, build_plan(tam), plan["before"])
            check(set(labels.values()) == {"match"}, "Baseline or restore mismatch")
            check(tries == {"teastore": 356, "online-boutique": 117}[app], "Unexpected scale")

    check({p.name for p in root.iterdir()} ==
          {f"baseline{i}" for i in range(3)} | {f"case{i:02d}" for i in range(6)}, "Wrong fragments")
    for i in range(3):
        baseline(root / f"baseline{i}")
    results = []
    for row in rows:
        folder = root / ("case%02d" % row["index"])
        case = plan["cases"][row["key"]]
        check(read(folder / "order.json") == row and read(folder / "after.json") == case["after"],
              "Unexpected case")
        for strategy in (FULL, S2):
            for app in tams:
                register(folder / strategy, app)
        result = audit(folder, plan["before"], tams)
        check(result == read(folder / "verified.json"), "Pair replay differs")
        check(result["attempts"] == case["plannedAttempts"] and result["order"] == row["order"],
              "Attempts or order mismatch")
        baseline(folder / "restored")
        results.append({"case": row["key"], **{k: result[k] for k in (
            "attempts", "strategyWallSeconds", "timeReductionPct", "referenceDrift", "selectedDrift")}})
    return {"blockVerified": False, "uniqueRuns": len(seen), "fragments": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(replay(parser.parse_args().root), indent=2))
