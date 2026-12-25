"""Export pinned synthetic prompts and screen archived text offline, without network access."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from jsonschema import validate, ValidationError
from scripts.coder_transfer import CASES, ROOT, check, read, save, paired_input, fingerprint
from scripts.ledger_focus import screen_content


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf8")


def packet(body, pin):
    check(fingerprint(body) == pin["payload"], "Prompt or order changed")
    result = {k: body[k] for k in ("messages", "format", "options")}
    check([m["role"] for m in result["messages"]] == ["system", "user"], "Roles")
    content = encode(result)
    check(len(content) < 24000 and not any(c.encode() in content for c in CASES), "Unexpected input")
    return sha256(content).hexdigest(), content


def inputs(ledger, relay):
    pins = read(ROOT / "docs/experiments/coder-transfer.json")["cases"]
    records = {}
    for case in CASES:
        base, data, body = paired_input(case, ledger, relay)
        key, content = packet(body, pins[case])
        check(key not in records, "Duplicate prompt")
        records[key] = case, content, data, read(base / "reference/synthetic/evidence.json")
    return records


def unique_fields(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def reject_constant(value):
    raise ValueError("Non-JSON constant")


def score(text, body, data, evidence):
    try:
        if isinstance(text, bytes):
            text = text.decode("utf8")
        obj = json.loads(text, object_pairs_hook=unique_fields, parse_constant=reject_constant)
        validate(obj, json.loads(body)["format"])
        result = screen_content(obj, data, evidence)
    except (ValueError, TypeError, KeyError, ValidationError, AttributeError, RecursionError) as exc:
        return dict(passed=False, error=type(exc).__name__)
    return result


def grade(records, responses):
    check({p.name for p in responses.iterdir()} == {k + ".txt" for k in records}, "Response set mismatch")
    rows = {}
    for key, (case, body, data, ev) in records.items():
        raw = (responses / (key + ".txt")).read_bytes()
        check(len(raw) <= 65536, "Response exceeds limit")
        result = score(raw, body, data, ev)
        rows[case] = dict(inputSha256=key, outputSha256=sha256(raw).hexdigest(),
                          staticScreen=result, runtimeVerified=None)
    return dict(runtimeExecuted=False, providerIdentityVerified=False, cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("relay", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--responses", type=Path)
    args = parser.parse_args()
    records = inputs(args.ledger, args.relay)
    if args.responses:
        save(args.output, grade(records, args.responses))
    else:
        with ZipFile(args.output, "x") as z:
            for key in sorted(records):
                z.writestr(key + ".json", records[key][1])
