"""Reconcile archived RQ3 results and frozen E4 inputs. No cluster access."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.e4_input_check import rows
from scripts.audit_e4_overlap import compare


def check(ok, label):
    if not ok:
        raise ValueError(label)


def evaluate(history, pilot):
    runs = history["runs"]
    responses = pilot["rows"]
    check(len(responses) == pilot["responses"] == 14, "pilot size")
    check(len({(r["case"], r["trial"]) for r in responses}) == 14, "duplicate trial")
    summary = {}
    for name in ("blocked", "open"):
        group = [r for r in responses if r["case"] == name]
        stages = Counter(r["replay"]["stage"] for r in group)
        check(len(group) == 7 and set(stages) <= {"invalid","rejected","prepared"}, name)
        summary[name] = dict(stages=stages, exported=sum(
            r["originalStatus"] == "prepared-unverified" for r in group))
    check(sum(x["exported"] for x in summary.values()) == pilot["savedYaml"], "exports")
    check(Counter(r["replay"]["stage"] for r in responses) == pilot["replayStages"], "stages")
    index = {(r["case"], r["method"]): r for r in runs}
    expected = {(c,"rule-based") for c in ("blocked","open","teastore","online-boutique")}
    expected.update((c,"model-import") for c in summary)
    check(len(index) == len(runs) and set(index) == expected, "run set")
    scores = {}
    for key, r in index.items():
        before, after = (r["observations"][k] for k in ("before","after"))
        check(r["target"] and before["drift"] == r["target"] and
              before["matches"] + len(r["target"]) == r["relations"], key)
        check(after["matches"] + len(after["drift"]) == r["relations"] and
              before["attempts"] > 0 and after["attempts"] > 0, key)
        check(r["fixed"] is True and r["apiAccepted"] is True and r["newDrift"] == []
              and after["drift"] == {} and r["restoredPolicy"] is True, key)
        scores["/".join(key)] = dict(matches=after["matches"], accepted=True, fixed=True,
                                     newDrift=[], rollbackProbed=r["rollbackProbed"])
    for case in summary:
        rule, model = (index[case, m]["bindings"] for m in ("rule-based","model-import"))
        link, = [r for r in responses if r["case"] == case and r["matchesVerifiedRun"]]
        check(link["replay"]["stage"] == "prepared" and
              link["replay"]["policyDigest"] == model["afterSha256"] and
              link["modelDigest"] == index[case,"model-import"]["generation"]["modelDigest"], case)
        summary[case]["sameInput"] = {k: rule[k] == model[k] for k in
                                      ("tamSha256","beforeSha256","oamSha256")}
        summary[case]["verifiedTrial"] = link["trial"]
    return dict(pilot=summary, historical=scores)


def main():
    hashes = {}
    def read(name):
        raw = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf8")
    result = evaluate(*(json.loads(read("docs/experiments/rq3-"+k+".json"))
                        for k in ("history","pilot")))
    for key, records in (("inputs", rows()), ("overlap", compare())):
        archived = list(csv.DictReader(read("research-design/e4-"+key+".csv").splitlines()))
        check(archived == [{k:str(v) for k,v in row.items()} for row in records], key)
    frozen = json.loads(read("research-design/e4-candidates.json"))
    result["candidates"] = {}
    for app in frozen["applications"]:
        cases = app["cases"]
        result["candidates"][app["application"]] = dict(
            cases=len(cases), multiple=sum(len(c["preliminaryDrift"]) > 1 for c in cases),
            preliminary=Counter(v for c in cases for v in c["preliminaryDrift"].values()))
    result.update(sha256LF=hashes, runtimeExecuted=False, independentEvaluation=False)
    with Path(sys.argv[1]).open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
