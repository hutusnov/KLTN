"""Check every nonempty subset of three missing catalog grants."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import sys

from netpolguard.remediation.core import candidate, propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.tea_recommender_trial import DOCS, check, read, replay, save

IDS = ("r006", "r012", "r016")
TARGET = "productcatalogservice"


def proposals(tam, oam, before):
    check(before["spec"]["ingress"] == [], "Unexpected initial grants")
    grants = {}
    for rid in IDS:
        single = propose_rule(tam, oam, before, rid)
        grant, = single["after"]["spec"]["ingress"]
        grants[rid] = grant
    for size in range(1, len(IDS) + 1):
        for subset in combinations(IDS, size):
            combined = deepcopy(before)
            combined["spec"]["ingress"] = [grants[r] for r in subset]
            yield "+".join(subset), candidate(
                tam, oam, before, subset[0], combined, "rule-based",
                "Restore individual same-namespace grants for " + ", ".join(subset))


def run(root, dest):
    ref = read(DOCS / "catalog-runtime.json")
    check(replay(root, True) == {k: v for k, v in ref.items() if k != "sha256"}, "Source changed")
    folder = root / "reference/synthetic"
    tam, oam = read(root / "tam.json"), read(folder / "oam.json")
    evidence = read(folder / "evidence.json")
    before, = [p for p in read(root / "after.json")["items"]
               if p["kind"] == "NetworkPolicy" and p["metadata"]["name"] == "app-" + TARGET]
    dest.mkdir()
    rows = {}
    for key, proposal in proposals(tam, oam, before):
        rows[key] = assess(tam, oam, evidence, proposal)
        save(dest / (key + ".json"), proposal)
    save(dest / "screens.json", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
