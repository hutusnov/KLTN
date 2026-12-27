"""Replay single-source and combined grants on one observed TeaStore mutation."""
from copy import deepcopy
from pathlib import Path
import sys

from netpolguard.remediation.core import candidate, propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.tea_recommender_trial import DOCS, check, read, replay, save


def proposals(tam, oam, before):
    first = propose_rule(tam, oam, before, "r008")
    second = propose_rule(tam, oam, before, "r013")
    yield "r008", first
    yield "r013", second
    combined = deepcopy(first["after"])
    combined["spec"]["ingress"].extend(second["after"]["spec"]["ingress"])
    yield "both", candidate(tam, oam, before, "r008", combined, "rule-based",
                            "Combine the two exact grants for the same empty ingress policy.")


def run(root, dest):
    check(replay(root) == read(DOCS / "tea-recommender-runtime.json"), "Unexpected source")
    folder = root / "reference/synthetic"
    tam = read(root / "tam.json")
    oam, evidence = read(folder / "oam.json"), read(folder / "evidence.json")
    before, = [p for p in read(root / "after.json")["items"]
               if p["metadata"]["name"] == "app-teastore-recommender"]
    check(before["spec"]["ingress"] == [], "Expected missing rule")
    dest.mkdir()
    rows = {}
    for key, proposal in proposals(tam, oam, before):
        rows[key] = assess(tam, oam, evidence, proposal)
        save(dest / (key + ".json"), proposal)
    save(dest / "screens.json", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
