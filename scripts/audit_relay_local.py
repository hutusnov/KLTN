"""Reconstruct Relay proposals, score all declared links, and bind eligible patches."""
from pathlib import Path
import sys
import json
import yaml

from netpolguard.remediation.core import digest
from scripts.relay_local import (MODEL, variants, fingerprint, replay, screen, generate, check,
                                 propose_rule, assess, read, save)
from scripts.synthetic_lab import model

REVISION = "f3bf0650d1584f39df0d17b0d52db89de92597c9"


def summarize(source, outputs):
    run = read(outputs/"run.json")
    check(run["commit"] == REVISION and run["model"] == MODEL, "Generation identity")
    results = {}
    for case, files in generate():
        data, record = replay(source/case, case)
        folder = outputs/case
        check(read(folder/"input.json") == record, "Observation mismatch")
        ev = read(source/case/"reference/synthetic/evidence.json")
        tam, oam, before = data["tam"], data["oam"], data["policy"]
        target = data["request"]["target"]["relationId"]
        proposal = propose_rule(tam, oam, before, target)
        verdict = assess(tam, oam, ev, proposal)
        check(read(folder/"rule.json") == dict(proposal=proposal, snapshot=verdict), "Rule changed")
        rows = results[case] = {}

        def score(mode, after, passed, **metadata):
            check(yaml.safe_load(yaml.safe_dump(after)) == after, "YAML")
            items = files["after"]["items"]
            check(items.count(before) == 1, "Policy")
            observed = model([after if v == before else v for v in items], tam)
            drift = {r["id"]: observed[r["id"]] for r in tam["relations"] if observed[r["id"]] != r["expected"]}
            check(not passed or not drift, "Inconsistent screening")
            rows[mode] = dict(target=target, predictedDrift=drift, passed=passed, afterSha256=digest(after),
                              runtimeVerified=None, **metadata)

        score("rule", proposal["after"], not (verdict["newAlerts"] or verdict["remainingAlerts"]))
        seen = {}
        for mode, payload in variants(data):
            dest = folder/mode
            key = fingerprint(payload)
            check(fingerprint(read(dest/"payload.json")) == key, "Payload")
            if key in seen:
                check(read(dest/"reuse.json") == dict(mode=seen[key], sha256=key), "Reuse")
                rows[mode] = dict(rows[seen[key]], reusedFrom=seen[key])
                continue
            seen[key] = mode
            raw, result = read(dest/"raw.json"), read(dest/"result.json")
            check(raw["model"] == payload["model"] and result["sha256"] == key, "Response")
            try:
                decision = screen(raw, data, ev)
            except (ValueError, TypeError, KeyError) as exc:
                decision = dict(passed=False, error=str(exc))
            check(all(result[k] == v for k, v in decision.items()), "Decision")
            score(mode, json.loads(raw["message"]["content"])["policy"], decision["passed"],
                  response=digest(raw), prompt=raw["prompt_eval_count"], generated=raw["eval_count"],
                  seconds=result["seconds"], notes=list(json.loads(payload["messages"][-1]["content"]).get("referenceNotes", {})))
    return dict(run=run, cases=results)


if __name__ == "__main__":
    source, outputs, destination = map(Path, sys.argv[1:])
    save(destination, summarize(source, outputs))
