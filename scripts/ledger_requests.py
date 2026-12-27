"""Export only pinned model requests from the two measured Ledger cases."""
from pathlib import Path
from zipfile import ZipFile
import json
import sys

from netpolguard.remediation.core import model_request
from scripts.replay_ledger import ROOT, digest, read, check
from scripts.run_ledger import CASES


def validate(objects, pin):
    check(set(objects) == {"request", "tam", "oam", "policy"}, "Unexpected inputs")
    check({k: digest(v) for k, v in objects.items()} == pin["inputs"], "Changed input")
    request = model_request(objects["tam"], objects["oam"], objects["policy"], pin["target"])
    check(request == objects["request"], "Request differs from measured inputs")
    body = json.dumps(request, ensure_ascii=False)
    check(len(json.dumps(request)) <= 24000, "Request exceeds input limit")
    check(not any(c in body for c in CASES), "Case identifier in request")
    return body.encode("utf8")


def export(bundle, output):
    pins = read(ROOT / "docs/experiments/ledger-rule-static.json")["cases"]
    requests = {}
    with ZipFile(bundle) as raw:
        for case in CASES:
            objects = {key: json.loads(raw.read(f"inputs/{case}/{key}.json"))
                       for key in ("request", "tam", "oam", "policy")}
            pin = pins[case]
            name = pin["inputs"]["request"][:16] + ".json"
            check(name not in requests, "Duplicate request")
            requests[name] = validate(objects, pin)
    with ZipFile(output, "x") as out:
        for name in sorted(requests):
            out.writestr(name, requests[name])


if __name__ == "__main__":
    export(*map(Path, sys.argv[1:]))
