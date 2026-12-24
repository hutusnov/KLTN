"""Replay isolated kind evidence without treating absent trials as negative results."""
from pathlib import Path
import sys

from scripts.extended_kind_schedule import ROOT, load
from scripts.tea_recommender_trial import replay, read, save, check


def score(row, result):
    app = row["case"].split("/")[0]
    prefix = app + "/"
    comp = result["comparison"]
    full, selected = comp["referenceDrift"], comp["selectedDrift"]
    planned = {rid.removeprefix(prefix) for rid in row["planned"].split()}
    stages = result["stages"]
    check(stages["selected"]["relations"] == len(planned) and
          stages["reference"]["relations"] == len(planned) + len(comp["untested"]) and
          not planned.intersection(comp["untested"]) and selected.keys() <= planned,
          "Unexpected tested subset")
    hits = sorted(k for k, v in full.items() if selected.get(k) == v)
    return dict(case=row["case"], phase=row["phase"], commit=result["run"]["commit"],
                tested=sorted(prefix + k for k in planned), untested=len(comp["untested"]),
                referenceAlerts=len(full), sameDirection=hits,
                skippedAlerts=comp["omittedDrift"], disagreements=comp["disagreementOnTested"],
                missedOnTested=sorted((full.keys() & planned) - selected.keys()),
                reversed=sorted(k for k in full.keys() & selected.keys() if full[k] != selected[k]),
                extraAlerts=sorted(selected.keys() - full.keys()),
                recall=len(hits) / len(full) if full else None,
                predictionMatches=result["predictionMatches"], stages=stages)


def summarize(phase, roots):
    rows = {r["case"]: r for r in load("extended-kind-schedule.csv") if r["phase"] == phase}
    check(rows and roots, "Unknown phase or no evidence")
    seen, results, commits = set(), {}, set()
    for root in roots:
        if phase == "archived":
            run = read(root / "run.json")
            sources = {"teastore/app-teastore-recommender/missing-rule": "tea-recommender-runtime.json",
                       "online-boutique/app-productcatalogservice/missing-rule": "catalog-runtime.json"}
            key, = [k for k in rows if read(ROOT / sources[k])["run"] == run]
        else:
            meta = read(root.parent / "extended-case.json")
            key = meta["case"]
            check(key in rows and sorted(key.split("/")[0] + "/" + x for x in meta["selected"]) ==
                  rows[key]["planned"].split(), "Unexpected case or selection")
        check(key not in results, "Duplicate case")
        result = replay(root, case=key)
        check(result == read(root / "verified.json"), "Replay differs")
        commit = result["run"]["commit"]
        if phase == "archived":
            original = read(ROOT / sources[key])
            check(all(original[k] == v for k, v in result.items()), "Archive mismatch")
        else:
            check(commit == (root.parent / "extended-commit.txt").read_text().strip(), "Wrong commit")
            commits.add(commit)
            check(len(commits) == 1, "Mixed revisions")
        for stage in result["stages"].values():
            check(stage["runId"] and stage["runId"] not in seen, "Repeated observation")
            seen.add(stage["runId"])
        results[key] = score(rows[key], result)
    return dict(phase=phase, missing=sorted(rows.keys() - results.keys()), distinctRuns=len(seen),
                uniqueTested=sorted({r for v in results.values() for r in v["tested"]}),
                results=[results[k] for k in sorted(results)])


if __name__ == "__main__":
    phase, output, *roots = sys.argv[1:]
    save(Path(output), summarize(phase, list(map(Path, roots))))
