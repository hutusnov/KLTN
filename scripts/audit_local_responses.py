"""Re-screen archived local responses and link accepted policies to cluster records."""
import argparse
import json
from pathlib import Path

from scripts.coder_transfer import CASES, ROOT, check, digest, read
from scripts.paired_prompts import inputs, score


def compare(raw, body, data, evidence, response_hash, expected, verification):
    check(digest(raw) == response_hash, "Response mismatch")
    text = raw["message"]["content"]
    result = score(text, body, data, evidence)
    check("error" not in result and result["passed"] is expected, "Screen mismatch")
    policy = digest(json.loads(text)["policy"])
    if verification is not None:
        check(expected and verification["afterSha256"] == policy and
              verification["apiAccepted"] is True and verification["verifiedInTam"] is True
              and verification["drift"] == {}, "Deployed policy mismatch")
    else:
        check(not expected, "Missing verification")
    return dict(responseSha256=response_hash, policySha256=policy, staticPassed=expected,
                previousRuntimeVerified=True if verification is not None else None)


def audit(ledger, relay, coder, ledger_rag, relay_local):
    docs = ROOT / "docs/experiments"
    coder_rows = read(docs / "coder-transfer.json")["cases"]
    ledger_rows = {r["case"]: r for r in read(docs / "ledger-retrieval.json")["rows"]
                   if r["mode"] == "retrieval"}
    relay_rows = read(docs / "relay-local.json")["cases"]
    wsl = read(docs / "ledger-retrieval-wsl.json")
    verified = {wsl["case"]: wsl["verification"]}
    for row in read(docs / "relay-verified.json"):
        if "retrieval" in row["modes"]:
            verified[row["case"]] = row["verification"]
    check(set(verified) == {"lost-port", "peer-intersection"} and
          wsl["responseSha256"] == ledger_rows[wsl["case"]]["response"], "Runtime sources")
    rows = {}
    for case, body, data, ev in inputs(ledger, relay).values():
        original = coder_rows[case]
        left = compare(read(coder / case / "raw.json"), body, data, ev,
                       original["response"], original["passed"], None)
        if case in CASES[:2]:
            folder = ledger_rag / case
            record = ledger_rows[case]
            passed = record["screenPassed"]
        else:
            folder = relay_local / case / "retrieval"
            record = relay_rows[case]["retrieval"]
            passed = record["passed"]
        payload = read(folder / "payload.json")
        check(payload["format"] == json.loads(body)["format"], "Response schema")
        reused = (folder / "reuse.json").exists()
        if reused:
            check(case == "extra-peer" and read(folder / "reuse.json")["mode"] == "fixed", "Reuse")
            folder = folder.parent / "fixed"
            check(read(folder / "payload.json") == payload, "Different reused input")
        right = compare(read(folder / "raw.json"), body, data, ev, record["response"],
                        passed, verified.get(case))
        rows[case] = dict(coder=left, retrieval=right, reusedFixedResponse=reused)
    return dict(runtimeExecuted=False, cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ledger", "relay", "coder", "ledger_rag", "relay_local"):
        parser.add_argument(name, type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2))
