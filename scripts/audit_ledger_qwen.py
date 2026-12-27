"""Reconstruct the two rejected Ledger responses. Never invoke a model or cluster."""
import json
from pathlib import Path
from hashlib import sha256
import sys
import yaml

from netpolguard.remediation.core import candidate, policy
from netpolguard.remediation.snapshot import assess
from scripts.ledger_rules import COMMIT, CASES, ROOT, analyzer, check, read, replay, replacement, save

DOCS = ROOT / "docs/experiments"
MODEL = "359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7"


def audit(source, outputs, binary, dest):
    check(sha256(binary.read_bytes()).hexdigest() == read(DOCS/"npguard-metadata.json")["binarySha256"], "Binary")
    dest.mkdir()
    run = read(outputs/"run.json")
    check(run["digest"] == MODEL and run["observation"] == COMMIT, "Revision")
    results = {}
    for case in CASES:
        folder, trial = outputs/case, source/case/"trial"
        inputs, record = replay(trial, case, COMMIT)
        check(record["sha256"] == read(DOCS/"ledger-rule-static.json")["cases"][case]["inputs"], "Pair")
        req, raw, gen, reply = [read(folder/(key+".json")) for key in
                                ("inference-request","raw-response","generation","response")]
        check(req["model"] == raw["model"] == "qwen3:4b" and gen["modelDigest"] == MODEL, "Model")
        check(req["options"] == dict(seed=42, temperature=0, num_ctx=4096, num_predict=2048), "Settings")
        check(json.loads(req["messages"][-1]["content"]) == inputs["request"] == read(folder/"request.json"), "Request")
        check(raw["done_reason"] == "stop" and json.loads(raw["message"]["content"]) == reply, "Response")
        check(gen["status"] == "failed" and gen["retryCount"] == 0 and gen["kubernetesAccepted"] is None
              and not gen["runtimeExecuted"] and not (folder/"candidate.yaml").exists(), "Disposition")
        tam, before = inputs["tam"], inputs["policy"]
        target = record["target"]
        after = policy(reply["policy"])
        check(yaml.safe_load(yaml.safe_dump(after)) == after, "Serialization")
        items = read(trial/"after.json")["items"]
        if before == after:
            check(gen["error"] == "Proposal must change the policy", "Unexpected rejection")
            new = []
        else:
            proposal = candidate(tam, inputs["oam"], before, target, after, "model-import", reply["explanation"])
            check(proposal == read(folder/"rejected-candidate.json"), "Candidate")
            verdict = assess(tam, inputs["oam"], read(trial/"reference/synthetic/evidence.json"), proposal)
            check(verdict["unresolved"] and gen["preservationScreenPassed"] is False, "Screen")
            new = verdict["newAlerts"]
            items = replacement(items, proposal)
        predicted = analyzer(binary.resolve(), dest, "ledger", [], {"tam":tam})(case, items)["tam"]
        check(predicted["ledger/"+target] == record["classification"] and
              set(predicted) == {"ledger/"+rid for rid in [target,*new]}, "Static disagreement")
        results[case] = dict(target=target, request=record["sha256"]["request"], wallSeconds=gen["wallSeconds"],
            usage=gen["usage"], changed=before != after, rejection=gen["error"], staticDrift=predicted,
            newStaticAlerts=new, yamlEmitted=False, kubernetesAccepted=None, runtimeVerified=None)
    save(dest/"summary.json",dict(run=run, cases=results))


if __name__ == "__main__":
    audit(*map(Path,sys.argv[1:]))
