"""Verify pinned Gemini proposals on disposable Ledger and Relay clusters."""
import json
from pathlib import Path
import sys
import time

from scripts.audit_ledger_rule import audit_files
from scripts.ledger_holdout import generate as ledger
from scripts.relay_holdout import generate as relay
from scripts.run_ledger import ROOT, CONFIG, Trial, check, read, save, steps
from scripts.verify_ledger_rule import verify
from scripts.verify_relay import digest, provider

PINS = read(ROOT / "docs/experiments/gemini-pins.json")


def bind(case, raw):
    pin = PINS[case]
    check(digest(raw) == pin["response"] and raw["modelVersion"] == "gemini-3.1-flash-lite", "Response")
    answer, = raw["candidates"]
    check(answer["finishReason"] == "STOP", "Incomplete response")
    part, = answer["content"]["parts"]
    check(digest(json.loads(part["text"])["policy"]) == pin["patch"], "Policy")
    source = {"message": {"content": part["text"]}}
    rows = {"gemini": dict(passed=True, predictedDrift={}, afterSha256=pin["patch"],
                           response=digest(source), target=pin["target"])}
    return provider(rows, pin["patch"], {"gemini": source})


def main(action, case, output, commit, *args):
    root = Path(output)
    def fresh():
        return (dict(ledger()) | dict(relay()))[case]
    if action == "run":
        source, config = map(Path, args)
        raw = read(source / (PINS[case]["key"] + ".response.json"))
        bound = bind(case, raw)
        files = fresh()
        seq = [s for s in steps(files) if s["stage"] != "selected"]
        root.mkdir()
        for key, obj in files.items():
            save(root / (key + ".json"), obj)
        save(root / "sequence.json", seq)
        save(root / "response.json", raw)
        save(root / "run.json", dict(commit=commit, started=time.time(), config=CONFIG,
                                     case=case, method="gemini", responseSha256=digest(raw)))
        verify(Trial(root, files, config.resolve(strict=True)), case, seq, provider=bound)
    else:
        check(action == "audit", action)
    bound = bind(case, read(root / "response.json"))
    result = audit_files(root, case, commit, fresh(), bound)
    check(result["verification"]["afterSha256"] == PINS[case]["patch"], "Digest")
    if action == "run":
        save(root / "audit.json", result)
    else:
        check(read(root / "audit.json") == result, "Audit mismatch")
    print(case, result["verification"]["verifiedInTam"], flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        for key, val in PINS.items():
            print(key, val["patch"])
    else:
        main(*sys.argv[1:])
