"""Exploratory local comparison only. No cluster access or patch application."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from netpolguard.remediation.local import exchange, candidate, lost_declared_grants, unwanted_declared_grants
from netpolguard.remediation.snapshot import assess
from scripts.audit_ledger_qwen import MODEL, COMMIT, CASES, replay, check, read, save

ENDPOINT = "http://127.0.0.1:11439"
HASHES = {"port-union": "2c651d8d4d560ed69e25dd59cebc4fa54d8a5fa15e2e685093c80084f03cc420",
          "peer-intersection": "639889c3c2edc9824c85bfd840a1de3073fdf2db6081aee357f5a75c45b6a97f"}


def focus(request):
    target = request["target"]
    row, = [r for r in request["tam"]["relations"] if r["id"] == target["relationId"]]
    check(all(row[k] == target[k] for k in ("source","destination","port","protocol","expected")), "Target mismatch")
    return dict(request, targetRequirement=row)


def screen(raw, inputs, evidence):
    check(raw["done"] and raw["done_reason"] == "stop", "Incomplete output")
    return screen_content(json.loads(raw["message"]["content"]), inputs, evidence)


def screen_content(content, inputs, evidence):
    explanation = content["explanation"]
    check(isinstance(explanation, str) and len(explanation) <= 600, "Explanation")
    tam, oam = inputs["tam"], inputs["oam"]
    proposal = candidate(tam, oam, inputs["policy"], inputs["request"]["target"]["relationId"],
                         content["policy"], "model-import", explanation)
    lost = lost_declared_grants(tam, proposal["before"], proposal["after"])
    unwanted = unwanted_declared_grants(tam, proposal["after"])
    verdict = assess(tam, oam, evidence, proposal)
    return dict(lost=lost, unwanted=unwanted, snapshot=verdict, passed=not lost and not unwanted
                and not verdict["remainingAlerts"] and not verdict["newAlerts"])


def run(source, original, output, mode="focus"):
    check(mode in ("focus", "retrieval"), "Mode")
    work = {}
    for case in CASES:
        path = original/case/"inference-request.json"
        check(sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == HASHES[case], "Changed payload")
        payload = read(path)
        trial = source/case/"trial"
        inputs, _ = replay(trial, case, COMMIT)
        message = payload["messages"][-1]
        check(json.loads(message["content"]) == inputs["request"], "Wrong case")
        context = focus(inputs["request"])
        if mode == "retrieval":
            from scripts.ledger_retrieve import retrieve
            context["referenceNotes"] = retrieve(inputs["policy"])
        message["content"] = json.dumps(context, ensure_ascii=False)
        work[case] = payload, inputs, read(trial/"reference/synthetic/evidence.json")
    output.mkdir()
    for case,(payload,inputs,evidence) in work.items():
        dest = output/case
        dest.mkdir()
        model, = [m for m in exchange(ENDPOINT,"/api/tags")["models"] if m["name"] == "qwen3:4b"]
        check(model["digest"] == MODEL, "Model mismatch")
        info = exchange(ENDPOINT,"/api/show",{"model":model["name"]})
        check(not info.get("remote_host") and not info.get("remote_model"), "Local model required")
        save(dest/"payload.json", payload)
        result = dict(start=datetime.now(timezone.utc).isoformat(), model=MODEL, passed=False,
                      exploratory=True, runtimeExecuted=False, server=exchange(ENDPOINT,"/api/version"))
        t = time.monotonic()
        try:
            raw = exchange(ENDPOINT,"/api/chat",payload)
            result["seconds"] = time.monotonic()-t
            save(dest/"raw.json",raw)
            result.update(screen(raw,inputs,evidence))
        except (ValueError,KeyError,TypeError,OSError) as exc:
            result["error"] = str(exc)
        save(dest/"result.json",result)
        print(case,result["passed"],result.get("error"),flush=True)


if __name__ == "__main__":
    run(*map(Path,sys.argv[1:4]), *sys.argv[4:])
