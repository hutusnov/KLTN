"""Compare frozen E4 candidates to prior S2 edits on the original TAM."""
import csv
from pathlib import Path

from scripts.package_e4_review import FROZEN
from scripts.prepare_e4_candidates import APPS, ROOT, apply_mutation, check, digest, generate, read
from scripts.rq2_extended_pilot import edits


def compare():
    cohort = read(FROZEN)
    check(cohort == generate(), "E4 input mismatch")
    for apps, file in ((APPS[:2], "rq2-pilot.csv"), (APPS[2:], "train-ticket-static.csv")):
        base, expected, owner = [], {}, {}
        for app in apps:
            folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                             else "extended-candidates-v2/" + app)
            base.extend(read(folder / "baseline.json")["items"])
            for obj in read(folder / "baseline.json")["items"]:
                name = obj["metadata"]["name"]
                check(name not in owner, "Ambiguous policy name")
                owner[name] = app
            for r in read(folder / "tam.json")["relations"]:
                expected[app + "/" + r["id"]] = ("under-permission" if r["expected"] == "allow"
                                                else "over-permission")
        with (ROOT.parent / "docs/experiments" / file).open(encoding="utf8") as stream:
            history = list(csv.DictReader(stream))
        lookup = {}
        for target, mode, changed in edits(base):
            matches = [r for r in history if r["target"] == target and r["mutation"] == mode]
            check(sorted(r["profile"] for r in matches) == sorted(
                ["small", "medium"] if len(apps) == 2 else ["train-ticket"]), "Missing profile")
            check(all(r["afterSha256"] == digest(changed) and r["modeledDrift"] == matches[0]["modeledDrift"]
                      for r in matches), "S2 history mismatch")
            obj = next(o for o in changed if o["metadata"]["name"] == target)
            drift = {k: expected[k] for k in matches[0]["modeledDrift"].split()}
            lookup.setdefault((owner[target], target), []).append((mode, digest(obj), drift))
        for group in cohort["applications"]:
            app = group["application"]
            if app not in apps:
                continue
            policies = [o for o in base if owner[o["metadata"]["name"]] == app]
            for case in group["cases"]:
                changed = apply_mutation(policies, case["mutation"])
                check(digest(changed) == case["afterSha256"], "E4 mutation mismatch")
                name = case["mutation"]["resource"].split("/")[-1]
                obj = next(o for o in changed if o["metadata"]["name"] == name)
                drift = {app + "/" + k: v for k, v in case["preliminaryDrift"].items()}
                prior = lookup.get((app, name), [])
                yield dict(case=case["id"], source=file, sameTarget=bool(prior),
                           samePolicy=" ".join(m for m, h, _ in prior if h == digest(obj)),
                           sameModeledDrift=" ".join(m for m, _, d in prior if d == drift),
                           relations=len(drift))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    rows = list(compare())
    with parser.parse_args().output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
