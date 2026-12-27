"""Validate one pinned retrieval candidate against a fresh disposable kind cluster."""
import json
from pathlib import Path
import sys
import time

from netpolguard.remediation.core import candidate, digest
from netpolguard.remediation.snapshot import assess
from scripts.run_ledger import CONFIG, ROOT, Trial, check, prepare, read, save
from scripts.verify_ledger_rule import verify
from scripts.audit_ledger_rule import audit

CASE = "peer-intersection"


def bind(raw):
    pin, = [r for r in read(ROOT/"docs/experiments/ledger-retrieval.json")["rows"]
            if r["case"] == CASE and r["mode"] == "retrieval"]
    check(pin["screenPassed"] is True and digest(raw) == pin["response"], "Unapproved response")
    content = json.loads(raw["message"]["content"])

    def provider(files, case, oam, evidence):
        check(case == CASE, "Wrong case")
        pair = read(ROOT/"docs/experiments/ledger-rule-static.json")["cases"][case]
        before, = [item for item in files["after"]["items"] if digest(item) == pair["inputs"]["policy"]]
        proposal = candidate(files["tam"], oam, before, pair["target"], content["policy"],
                             "model-import", content["explanation"])
        result = assess(files["tam"], oam, evidence, proposal)
        check(not result["remainingAlerts"] and not result["newAlerts"], "Static screen")
        return proposal
    return provider


if __name__ == "__main__":
    mode, output, commit, *args = sys.argv[1:]
    root = Path(output)
    if mode == "run":
        config, response = map(Path, args)
        raw = read(response)
        provider = bind(raw)
        files, seq = prepare(CASE, root)
        save(root/"response.json", raw)
        save(root/"run.json", dict(commit=commit, started=time.time(), config=CONFIG, case=CASE,
                                   method="retrieval", responseSha256=digest(raw)))
        verify(Trial(root, files, config.resolve(strict=True)), CASE, seq, provider=provider)
    elif mode != "audit":
        raise ValueError(mode)
    raw = read(root/"response.json")
    check(digest(raw) == read(root/"run.json")["responseSha256"], "Changed response")
    result = audit(root, CASE, commit, provider=bind(raw))
    result.update(method="retrieval", responseSha256=digest(raw))
    if mode == "run":
        save(root/"audit.json",result)
    else:
        check(read(root/"audit.json") == result, "Audit mismatch")
    print(json.dumps(result["verification"]["drift"]))
