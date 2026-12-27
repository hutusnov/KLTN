"""One local generation per distinct Relay input. No Kubernetes actions."""
import json
from pathlib import Path
import sys
import time
import subprocess
from hashlib import sha256

from netpolguard.remediation.local import response_schema
from netpolguard.remediation.core import propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.ledger_focus import ENDPOINT, MODEL, focus, screen, exchange
from scripts.ledger_retrieve import retrieve, NOTES
from scripts.replay_relay import read, save, replay, check, ROOT, generate


def variants(data):
    for mode in ("original", "focus", "fixed", "retrieval"):
        payload = read(ROOT / "research-design/relay-prompt.json")
        payload["format"] = response_schema(data["policy"])
        msg = data["request"] if mode == "original" else focus(data["request"])
        if mode == "fixed":
            msg["referenceNotes"] = {k: NOTES[k] for k in ("NetworkPolicyIngressRule.from", "NetworkPolicyIngressRule.ports")}
        if mode == "retrieval":
            msg["referenceNotes"] = retrieve(data["policy"])
        payload["messages"].append(dict(role="user", content=json.dumps(msg, ensure_ascii=False)))
        yield mode, payload


def fingerprint(payload):
    return sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()


def run(source, out):
    out.mkdir()
    save(out/"run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                              model=MODEL, server=exchange(ENDPOINT, "/api/version"), started=time.time()))
    for case, _ in generate():
        data, row = replay(source/case, case)
        ev = read(source/case/"reference/synthetic/evidence.json")
        folder = out/case
        folder.mkdir()
        save(folder/"input.json", row)
        proposal = propose_rule(data["tam"], data["oam"], data["policy"], data["request"]["target"]["relationId"])
        save(folder/"rule.json", dict(proposal=proposal, snapshot=assess(data["tam"], data["oam"], ev, proposal)))
        seen = {}
        for mode, payload in variants(data):
            dest = folder/mode
            dest.mkdir()
            key = fingerprint(payload)
            save(dest/"payload.json", payload)
            if key in seen:
                save(dest/"reuse.json", dict(mode=seen[key], sha256=key))
                continue
            seen[key] = mode
            model, = [m for m in exchange(ENDPOINT, "/api/tags")["models"] if m["name"] == payload["model"]]
            info = exchange(ENDPOINT, "/api/show", {"model": model["name"]})
            check(model["digest"] == MODEL and not info.get("remote_host") and not info.get("remote_model"), "Model")
            start = time.monotonic()
            raw = exchange(ENDPOINT, "/api/chat", payload)
            result = dict(seconds=time.monotonic()-start, sha256=key, passed=False)
            save(dest/"raw.json", raw)
            try:
                result.update(screen(raw, data, ev))
            except (ValueError, TypeError, KeyError) as exc:
                result["error"] = str(exc)
            save(dest/"result.json", result)
            print(case, mode, result["passed"], flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
