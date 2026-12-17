"""Necessary coverage test only. Never create a proposal or synthesize OAM."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.prepare_e4_candidates import ROOT, generate, read, check


def outside_grant(target, other, selectors, labels):
    return (any(target[k] != other[k] for k in ("destination","port","protocol")) or
            not selectors[target["source"]].items() <= labels[other["source"]].items())


def inspect():
    data = read(ROOT.parent / "research-design/e4-candidates.json")
    check(data == generate(), "Inputs changed")
    result = []
    for group in data["applications"]:
        app = group["application"]
        folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                         else "extended-candidates-v2/" + app)
        tam = read(folder/"tam.json")
        rel = {r["id"]: r for r in tam["relations"]}
        deployments = {d["metadata"]["name"]:d for d in read(folder/"app.json")["items"]
                       if d["kind"]=="Deployment"}
        selectors = {w["id"]:w["matchLabels"] for w in tam["workloads"]}
        labels = {}
        for w in tam["workloads"]:
            dep = deployments[w["name"]]
            check(dep["metadata"]["namespace"] == w["namespace"], "Namespace")
            labels[w["id"]] = dep["spec"]["template"]["metadata"]["labels"]
            check(selectors[w["id"]].items() <= labels[w["id"]].items(), "Deployment labels")
        for c in group["cases"]:
            target = rel[c["targetRelationId"]]
            drift = c["preliminaryDrift"]
            if set(drift.values()) != {"under-permission"}:
                check(set(drift.values()) == {"over-permission"}, "Mixed drift")
                continue
            check(target["id"] in drift and all(rel[k]["expected"]=="allow" for k in drift),
                  "Inconsistent target")
            not_covered = [k for k in drift if outside_grant(target, rel[k], selectors, labels)]
            check(target["id"] not in not_covered, "Target excluded")
            result.append(dict(case=c["id"],target=target["id"],predictedUnder=len(drift),
                               outsideTargetGrant=not_covered))
    return dict(scope="static-under-permission-only", independentEvaluation=False,
                proposalsGenerated=False, runtimeExecuted=False, rows=result)


if __name__ == "__main__":
    data = inspect()
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2)
        f.write("\n")
    for row in data["rows"]:
        print(row["case"], row["predictedUnder"], len(row["outsideTargetGrant"]))
