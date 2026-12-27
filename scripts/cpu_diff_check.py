"""Post hoc CPU sensitivity check on four saved trials. No Kubernetes mutations."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import yaml

from scripts.coder_transfer import (CASES, NAME, PIN, ENDPOINT, check, digest, evaluate,
                                    exchange, fingerprint, paired_input, read, save)


def diff(old, current):
    check(old["metadata"] == current["metadata"] and old != current, "Different policy or no change")
    with TemporaryDirectory() as tmp:
        for name, doc in (("base", old), ("head", current)):
            path = Path(tmp) / name / "policy.yaml"
            path.parent.mkdir()
            path.write_bytes(yaml.safe_dump(doc, sort_keys=True).encode())
        proc = subprocess.run(["git", "diff", "--no-index", "--no-ext-diff", "--no-textconv",
                               "--no-color", "--unified=3", "base/policy.yaml", "head/policy.yaml"],
                              cwd=tmp, capture_output=True, timeout=15)
    check(proc.returncode == 1 and b"@@" in proc.stdout, "No Git hunk")
    return "@@" + proc.stdout.decode().split("@@", 1)[1]


def request(original, patch):
    body = deepcopy(original)
    body["options"].update(num_gpu=0, num_ctx=8192)
    if patch:
        msg = json.loads(body["messages"][1]["content"])
        msg["reconstructedGitDiff"] = patch
        body["messages"][1]["content"] = json.dumps(msg, ensure_ascii=False)
    return body


def invoke(body, folder):
    folder.mkdir()
    tag, = [x for x in exchange(ENDPOINT, "/api/tags")["models"] if x["name"] == NAME]
    info = exchange(ENDPOINT, "/api/show", {"model": NAME})
    check(tag["digest"] == PIN and not info.get("remote_host") and not info.get("remote_model"), "Local model")
    save(folder/"payload.json", body)
    samples = []
    with ThreadPoolExecutor(1) as pool:
        start = time.monotonic()
        job = pool.submit(exchange, ENDPOINT, "/api/chat", body)
        while not job.done():
            time.sleep(1)
            for m in exchange(ENDPOINT, "/api/ps")["models"]:
                if m["digest"] == PIN:
                    samples.append(m["size_vram"])
        response = job.result()
    save(folder/"raw.json", response)
    save(folder/"vram.json", samples)


def run(mode, ledger, relay, out):
    check(mode in ("run", "audit"), "Mode")
    if mode == "run":
        out.mkdir()
        version = exchange(ENDPOINT, "/api/version")["version"]
        check(version == "0.40.16", "Unexpected server")
        save(out/"run.json", dict(start=datetime.now(timezone.utc).isoformat(), version=version,
             model=NAME, pin=PIN, revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()))
    meta = read(out/"run.json")
    check(meta["version"] == "0.40.16" and meta["pin"] == PIN and meta["model"] == NAME, "Model pin")
    rows = []
    for i, case in enumerate(CASES):
        root, data, original = paired_input(case, ledger, relay)
        policy = data["policy"]
        old, = [x for x in read(root/"before.json")["items"]
                if x["kind"] == "NetworkPolicy" and x["metadata"] == policy["metadata"]]
        patch = diff(old, policy)
        for enabled in (bool(i % 2), not bool(i % 2)):
            body = request(original, patch if enabled else None)
            folder = out / (case + ("-diff" if enabled else "-control"))
            if mode == "run":
                invoke(body, folder)
            samples = read(folder/"vram.json")
            check(samples and set(samples) == {0}, "CPU allocation unconfirmed")
            check(fingerprint(body) == fingerprint(read(folder/"payload.json")), "Changed request")
            raw = read(folder/"raw.json")
            check(raw["done"] and raw["done_reason"] == "stop" and
                  raw["prompt_eval_count"] + raw["eval_count"] < 8192, "Incomplete response")
            row = evaluate(raw, data, read(root/"reference/synthetic/evidence.json"),
                           read(root/"after.json")["items"])
            row.update(case=case, diff=enabled, samples=len(samples), vramBytes=max(samples),
                       payload=fingerprint(body), sameAsBaseline=row.get("afterSha256")==digest(old))
            rows.append(row)
            print(case, enabled, row["passed"], row["sameAsBaseline"], flush=True)
    result = dict(run=meta, rows=rows)
    if mode == "run":
        save(out/"summary.json", result)
    else:
        check(read(out/"summary.json") == result, "Summary mismatch")


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
