"""Replay a single deviating endpoint pair per multi-probe relation, offline."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

from netpolguard.diff import compare
from scripts.score_single_node import check, read


def variants(tam, original):
    base = compare(tam, original)
    check(base["exitCode"] == 0 and base["summary"]["coverage"] == 1
          and original["strategy"] == "full-matrix" and original["config"]["attempts"] == 1,
          "Need complete matching single-attempt full baseline")
    for relation in base["relations"]:
        probes = relation["probes"]
        if len(probes) < 2:
            continue
        check(relation["protocol"] == "TCP", "Only TCP")
        check(len({(p["source"]["uid"], p["destination"]["uid"]) for p in probes}) == len(probes),
              "Repeated endpoint pair")
        allow = relation["expected"] == "allow"
        record = dict(relation=relation["relationId"], expected=relation["expected"],
                      pairs=len(probes), first=probes[0]["probeId"], second=probes[1]["probeId"])
        for mode in ("oneMismatch", "oneUncertain", "both"):
            oam = deepcopy(original)
            attempts = {a["probeId"]: a for a in oam["attempts"]}
            if mode != "oneUncertain":
                attempts[record["first"]].update(outcome="timeout" if allow else "connected",
                                                 reason="simulation")
            if mode != "oneMismatch":
                trial = attempts[record["second"]]
                trial["checks"]["controlsHealthy"] = False
                trial["reason"] = "simulation"
            result = compare(tam, oam)
            check(not result["issues"], mode)
            changed = [r for r in result["relations"] if r["classification"] != "match"]
            check(all(r["relationId"] == record["relation"] for r in changed), "Unrelated change")
            record[mode] = dict(classification=changed[0]["classification"] if changed else "match",
                                code=result["exitCode"], complete=result["summary"]["fullyObservedRelations"])
        yield record


def analyze(folder):
    outputs = {}
    for app in ("teastore", "online-boutique"):
        paths = [folder / app / (k + ".json") for k in ("tam", "oam")]
        tam, oam = map(read, paths)
        outputs[app] = dict(sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                            runId=oam["metadata"]["runId"], totalRelations=len(tam["relations"]),
                            probes=len(oam["plan"]), simulations=list(variants(tam, oam)))
    return dict(runtimeExecuted=False, applications=outputs)


if __name__ == "__main__":
    result = analyze(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
