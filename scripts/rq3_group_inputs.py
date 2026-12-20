"""Freeze existing v3 requests for the two grouped rule trials. No reference patch in model inputs."""
from pathlib import Path
import json
import sys

from netpolguard.remediation.core import digest, model_request
from netpolguard.remediation.snapshot import assess
from scripts.tea_recommender_trial import replay, DOCS, read, save, check
from scripts import catalog_patch_screen, tea_patch_screen


def prepare(tea, shop, dest):
    dest.mkdir()
    summary = {}
    for key, root, module, group, name in (
        ("tea", tea, tea_patch_screen, "both", "app-teastore-recommender"),
        ("catalog", shop, catalog_patch_screen, "+".join(catalog_patch_screen.IDS), "app-productcatalogservice")
    ):
        recorded = read(DOCS / ("catalog-runtime.json" if key == "catalog" else "tea-recommender-runtime.json"))
        check(replay(root, key == "catalog") == {k: v for k, v in recorded.items() if k != "sha256"},
              "Trial mismatch")
        source = root / "reference/synthetic"
        tam, oam, evidence = read(root / "tam.json"), read(source / "oam.json"), read(source / "evidence.json")
        policy, = [p for p in read(root / "after.json")["items"]
                   if p["kind"] == "NetworkPolicy" and p["metadata"]["name"] == name]
        rule = dict(module.proposals(tam, oam, policy))[group]
        verdict = assess(tam, oam, evidence, rule)
        check(verdict == read(DOCS / (key + "-patch-screens.json"))[group], "Rule input changed")
        request = model_request(tam, oam, policy, rule["targetRelationId"])
        check(request["oamSha256"] == verdict["oamSha256"] and request["currentPolicy"] == rule["before"],
              "Unpaired input")
        size = len(json.dumps(request))
        check(size <= 24000, "Local input limit")
        folder = dest / key
        folder.mkdir()
        objects = dict(tam=tam, oam=oam, policy=policy, request=request, evidence=evidence)
        for stem, obj in objects.items():
            save(folder / (stem + ".json"), obj)
        summary[key] = dict(target=rule["targetRelationId"], obligations=len(request["connectivityObligations"]),
                            requestChars=size, runId=verdict["runId"],
                            digests={k: digest(v) for k, v in objects.items()})
    save(dest / "manifest.json", dict(inputs=summary, modelExecuted=False, independentEvaluation=False))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
