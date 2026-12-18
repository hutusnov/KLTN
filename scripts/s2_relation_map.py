"""Link each previously unselected TAM relation to a frozen exploratory slot."""
import csv
from pathlib import Path
import sys

from scripts.prepare_s2 import prepare, read, check

BASE = Path(__file__).resolve().parents[1] / "docs/experiments"
FIRST = {18, 19, 20, 39, 40, 41}


def rows():
    old = set(read(BASE / "s2-coverage.json")["relations"])
    with (BASE / "rq2-pilot.csv").open(encoding="utf8") as stream:
        frozen = {(r["profile"], r["target"], r["mutation"]): r for r in csv.DictReader(stream)}
    result = []
    for profile in ("small", "medium"):
        plan = prepare("extended-" + profile)
        tam = {a + "/" + r["id"]: r for a, data in plan["inputs"].items()
               for r in data["tam"]["relations"]}
        check(len(old) == 4 and old <= tam.keys() and len(tam) == 48, "TAM changed")
        predicted, selected = {}, set()
        for slot in plan["schedule"]:
            app, target, mode = slot["key"].split("/")
            record = frozen[profile, target, mode]
            picked = set(record["selected"].split())
            selected.update(picked)
            for key in record["modeledDrift"].split():
                check(key in picked and key not in predicted and key.startswith(app + "/"), key)
                rel = tam[key]
                under = rel["expected"] == "allow"
                check(mode == ("missing-rule" if under else "extra-peer"), key)
                predicted[key] = dict(profile=profile, relation=key, source=rel["source"],
                                      destination=rel["destination"], port=rel["port"],
                                      protocol=rel["protocol"], expected=rel["expected"],
                                      predicted="under-permission" if under else "over-permission",
                                      offset=slot["index"], mutation=mode, first=slot["order"][0],
                                      priority=slot["index"] in FIRST, runtimeExecuted=False)
        check(predicted.keys() == selected == tam.keys() - old, "Incomplete coverage")
        result.extend(predicted[k] for k in sorted(predicted))
    return result


if __name__ == "__main__":
    data = rows()
    with Path(sys.argv[1]).open("x", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
