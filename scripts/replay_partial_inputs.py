"""Replay missing policy inputs against the same combined full-matrix observations."""
import json
from pathlib import Path

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.synthetic_lab import generate

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def replay(split, comparison, predicted):
    files = dict(generate(split))["combined"]
    before, after = (files[k]["items"] for k in ("before", "after"))
    tam = files["tam"]
    old, = [x for x in before if x not in after]
    added = [x for x in after if x not in before]
    ingress, = [x for x in added if x["metadata"] == old["metadata"]]
    egress, = [x for x in added if x != ingress]
    if (len(tam["relations"]) != comparison["fullAttempts"] or comparison["fullAttempts"] != 9
            or {} not in ingress["spec"]["ingress"] or egress["spec"]["policyTypes"] != ["Egress"]
            or comparison["referenceDrift"] != predicted or len(predicted) != 5
            or predicted != {k: v for k, v in files["static_labels"].items() if v != "match"}):
        raise ValueError("Unexpected combined reference")
    profiles = {
        "complete": after,
        "ingress-only": [x for x in after if x != egress],
        "egress-only": [old if x == ingress else x for x in after],
        "unchanged": before,
    }
    results = {}
    for name, snapshot in profiles.items():
        plan = plan_relations(tam, before, snapshot, tam)
        selected = set(plan["selected"])
        visible = {k: v for k, v in predicted.items() if k in selected}
        missed = {k: v for k, v in predicted.items() if k not in selected}
        if name == "complete" and (visible != comparison["selectedDrift"]
                                   or len(selected) != comparison["selectedAttempts"]
                                   or set(comparison["untested"]) != {r["id"] for r in tam["relations"]} - selected):
            raise ValueError("Changed complete plan")
        results[name] = dict(selected=sorted(selected), visible=visible, missed=missed,
                             recall=len(visible) / len(predicted), hasAlert=bool(visible))
    return results


def study():
    actual = json.loads((DOCS / "synthetic-study-results.json").read_text(encoding="utf8"))
    static = json.loads((DOCS / "npguard-synthetic.json").read_text(encoding="utf8"))["rows"]
    layouts = {}
    for layout in ("single", "split"):
        obs, ref = ([r for r in rows if r["case"] == "combined" and r["layout"] == layout]
                    for rows in (actual, static))
        observation, = obs
        reference, = ref
        layouts[layout] = replay(layout == "split", observation["comparison"], reference["drift"])
    return dict(runtimeExecuted=False, case="combined", layouts=layouts)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2))
