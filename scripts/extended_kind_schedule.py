"""Plan isolated trials without counting simulated alerts as observed outcomes."""
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1] / "docs/experiments"


def schedule(pilot, evidence):
    previous = {r["relation"]: r for r in evidence}
    if len(previous) != 44 or len(evidence) != 44:
        raise ValueError("Unexpected relation set")
    rows = []
    covered = set()
    for item in pilot:
        if item["profile"] != "small":
            continue
        tested = set(item["selected"].split())
        drift = set(item["modeledDrift"].split())
        app, = {r.split("/")[0] for r in tested}
        if not drift <= tested <= previous.keys() or drift & covered:
            raise ValueError("Invalid or repeated prediction")
        covered.update(drift)
        key = "/".join((app, item["target"], item["mutation"]))
        if any(previous[r]["destination"] != item["target"][4:] for r in tested):
            raise ValueError("Target mismatch")
        if any(previous[r]["simulatedMutation"] != item["mutation"] for r in drift):
            raise ValueError("Mutation mismatch")
        seen = {r for r in tested if previous[r]["kindMissingRule"] != "outside-two-trials"}
        if seen and seen != tested:
            raise ValueError("Incomplete prior coverage")
        if seen and item["mutation"] == "missing-rule":
            if drift != {r for r in seen if previous[r]["kindMissingRule"] == "under-permission"}:
                raise ValueError("Prior trial differs")
            phase = "archived"
        elif not drift:
            phase = "control"
        elif seen:
            phase = "other-direction"
        elif item["mutation"] == "missing-rule" or len(tested) == 1:
            phase = "new-target"
        else:
            phase = "other-direction"
        rows.append(dict(phase=phase, case=key, policySha256=item["afterSha256"],
                         planned=" ".join(sorted(tested)), predicted=" ".join(sorted(drift))))
    if covered != previous.keys() or len({r["case"] for r in rows}) != len(rows) or len(rows) != 48:
        raise ValueError("Incomplete schedule")
    order = ["new-target", "other-direction", "control", "archived"]
    return sorted(rows, key=lambda r: (order.index(r["phase"]), -len(r["planned"].split()), r["case"]))


def load(name):
    with (ROOT / name).open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


if __name__ == "__main__":
    rows = schedule(load("rq2-pilot.csv"), load("s2-extended-evidence.csv"))
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
