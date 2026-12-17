"""Compare a third historical OAM per pilot case with two archived rule outputs."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from netpolguard.remediation.core import digest, propose_rule, validate_proposal

ARCHIVE = "3140b0a0790212b7658bdd22734f88b259ecaf6d"
REPLAY = "41df221aa19f34ab727a84b89d4242f4112528ff"


def read(commit, name):
    return json.loads(subprocess.check_output(["git", "show", f"{commit}:{name}"]))


def require(condition, name):
    if not condition:
        raise ValueError(name)


def evaluate():
    history = read(REPLAY, "docs/experiments/rq3-history.json")
    replay = read(REPLAY, "docs/experiments/rq3-same-input.json")
    result = {}
    for case in ("blocked", "open"):
        folder = f"docs/sprint-7-8/evidence/historical-44660099443/{case}/"
        tam, oam, model = [read(ARCHIVE, folder + f) for f in
                           ("tam.json", "before/oam.json", "proposal.json")]
        before, model_policy = validate_proposal(model, tam)
        ref = replay["cases"][case]
        runs = {r["method"]: r for r in history["runs"] if r["case"] == case}
        old = runs["rule-based"]["bindings"]
        runtime = runs["model-import"]["observations"]["before"]
        require(runtime["oamSha256"] == digest(oam), "OAM origin")
        require(all(model[k] == v for k, v in ref["input"].items()), "model input")
        require(digest(model_policy) == ref["model"]["afterSha256"], "model output")
        hashes = [old["oamSha256"], model["oamSha256"], digest(oam)]
        require(len(set(hashes)) == 3, "duplicate OAM")
        rule = propose_rule(tam, oam, before, model["targetRelationId"])
        _, policy = validate_proposal(rule, tam)
        require(rule["oamSha256"] == hashes[2], "replay OAM")
        for k in ("beforeSha256", "tamSha256"):
            require(old[k] == model[k] == rule[k], k)
        require(rule["targetClassification"] == model["targetClassification"]
                and runtime["drift"] == {rule["targetRelationId"]:rule["targetClassification"]},
                "target drift")
        outputs = [old["afterSha256"], ref["rule"]["afterSha256"], digest(policy)]
        result[case] = dict(oamSha256=hashes, rulePolicySha256=outputs,
                            sameRuleOutput=len(set(outputs)) == 1,
                            ruleIngress=policy["spec"]["ingress"],
                            modelIngress=model_policy["spec"]["ingress"])
    return dict(archive=ARCHIVE, replay=REPLAY, code=subprocess.check_output(
        ["git","rev-parse","HEAD"], text=True).strip(), checkedAt=datetime.now(timezone.utc).isoformat(),
        runtimeExecuted=False, modelExecuted=False, independentEvaluation=False, cases=result)


if __name__ == "__main__":
    data = evaluate()
    with Path(sys.argv[1]).open("x", encoding="utf8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print({k:v["sameRuleOutput"] for k,v in data["cases"].items()})
