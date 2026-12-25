"""Paired local code-model replay on the four existing multi-port cases."""
import json
from pathlib import Path
import sys
import time
import subprocess

from scripts.ledger_focus import ENDPOINT, exchange, screen, check, read, save, COMMIT, replay
from scripts.relay_local import variants, fingerprint
from scripts.replay_relay import ROOT, digest, replay as relay
from scripts.ledger_rules import replacement
from scripts.synthetic_lab import model

NAME = "qwen2.5-coder:1.5b"
PIN = "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668"
CASES = ("port-union", "peer-intersection", "extra-peer", "lost-port")


def payload(data):
    mode, body = next(variants(data))
    check(mode == "original", "Original prompt required")
    body["model"] = NAME
    body.pop("think")
    return body


def evaluate(raw, data, evidence, items):
    check(raw["model"] == NAME, "Model")
    result = dict(response=digest(raw), passed=False, prompt=raw.get("prompt_eval_count"),
                  generated=raw.get("eval_count"), runtimeVerified=None)
    try:
        result.update(screen(raw, data, evidence))
    except (ValueError, KeyError, TypeError) as exc:
        result["error"] = str(exc)
    try:
        after = json.loads(raw["message"]["content"])["policy"]
        result["afterSha256"] = digest(after)
        docs = replacement(items, dict(before=data["policy"], after=after))
        obs = model(docs, data["tam"])
        result["predictedDrift"] = {r["id"]: obs[r["id"]] for r in data["tam"]["relations"]
                                    if obs[r["id"]] != r["expected"]}
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        result["predictionError"] = str(exc)
    check(not result["passed"] or result.get("predictedDrift") == {}, "Static disagreement")
    return result


def paired_input(case, ledger, relay_dir):
    if case in CASES[:2]:
        base = ledger/case/"trial"
        data, record = replay(base, case, COMMIT)
        pin = read(ROOT/"docs/experiments/ledger-rule-static.json")["cases"][case]["inputs"]
    else:
        base = relay_dir/case
        data, record = relay(base, case)
        pin = read(ROOT/"docs/experiments/relay-observations.json")[case]["sha256"]
    check(record["sha256"] == pin, "Input mismatch")
    body = payload(data)
    return base, data, body


def run(mode, ledger, relay_dir, out):
    check(mode in ("run", "audit"), "Mode")
    if mode == "run":
        out.mkdir()
        version = exchange(ENDPOINT, "/api/version")
        check(version["version"] == "0.40.16", "Server")
        save(out/"run.json", dict(model=NAME, digest=PIN, server=version, started=time.time(),
                                  commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    meta = read(out/"run.json")
    check(meta["model"] == NAME and meta["digest"] == PIN, "Model pin")
    rows = {}
    for case in CASES:
        base, data, body = paired_input(case, ledger, relay_dir)
        folder = out/case
        if mode == "run":
            folder.mkdir()
            info = exchange(ENDPOINT, "/api/show", {"model": NAME})
            tag, = [m for m in exchange(ENDPOINT, "/api/tags")["models"] if m["name"] == NAME]
            check(tag["digest"] == PIN and not info.get("remote_host") and not info.get("remote_model"), "Local")
            save(folder/"payload.json", body)
            start = time.monotonic()
            response = exchange(ENDPOINT, "/api/chat", body)
            elapsed = time.monotonic() - start
            save(folder/"raw.json", response)
            save(folder/"elapsed.json", elapsed)
        check(fingerprint(read(folder/"payload.json")) == fingerprint(body), "Prompt changed")
        row = evaluate(read(folder/"raw.json"), data, read(base/"reference/synthetic/evidence.json"),
                       read(base/"after.json")["items"])
        row.update(seconds=read(folder/"elapsed.json"), request=digest(data["request"]), payload=fingerprint(body))
        rows[case] = row
        print(case, row["passed"], row.get("predictedDrift"), flush=True)
    summary = dict(run=meta, cases=rows)
    if mode == "run":
        save(out/"summary.json", summary)
    else:
        check(read(out/"summary.json") == summary, "Summary mismatch")


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
