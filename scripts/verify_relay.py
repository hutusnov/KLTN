"""Apply each distinct screened Relay policy once on a clean disposable kind lab."""
import json
from pathlib import Path
import sys
import time

from netpolguard.remediation.core import candidate, digest, propose_rule
from netpolguard.remediation.snapshot import assess
from scripts.audit_ledger_rule import audit_files
from scripts.relay_holdout import generate, freeze
from scripts.replay_ledger import changed_policy
from scripts.run_ledger import ROOT, CONFIG, Trial, read, check, save, steps
from scripts.verify_ledger_rule import verify


def groups(rows):
    out = {}
    for mode, row in rows.items():
        if row["passed"] is True:
            check(not row["predictedDrift"], "Static drift")
            out.setdefault(row["afterSha256"], []).append(mode)
    return out


def provider(rows, patch, sources):
    modes = groups(rows)[patch]

    def bind(files, case, oam, evidence):
        target, = [k for k, v in files["static_labels"].items() if v != "match"]
        tam = files["tam"]
        policy = changed_policy(tam, target, files["before"]["items"], files["after"]["items"])
        proposals = []
        for mode in modes:
            row = rows[mode]
            check(row["target"] == target, "Target")
            if mode == "rule":
                prop = propose_rule(tam, oam, policy, target)
            else:
                raw = sources[row.get("reusedFrom", mode)]
                check(digest(raw) == row["response"], "Wrong response")
                content = json.loads(raw["message"]["content"])
                prop = candidate(tam, oam, policy, target, content["policy"], "model-import", content["explanation"])
            verdict = assess(tam, oam, evidence, prop)
            check(verdict["afterSha256"] == patch and not verdict["remainingAlerts"]
                  and not verdict["newAlerts"], "Patch or evidence changed")
            proposals.append(prop)
        check(all(p["after"] == proposals[0]["after"] for p in proposals), "Distinct policies")
        return proposals[0]
    return bind


def main(action, case, patch, out, commit, *args):
    root = Path(out)
    check(freeze() == read(ROOT/"research-design/relay-holdout.json"), "Frozen inputs")
    rows = read(ROOT/"docs/experiments/relay-local.json")["cases"][case]
    modes = groups(rows)[patch]
    files = dict(generate())[case]
    if action == "run":
        source, config = map(Path, args)
        raw = {m: read(source/case/m/"raw.json") for m in modes if m != "rule" and "reusedFrom" not in rows[m]}
        seq = [s for s in steps(files) if s["stage"] != "selected"]
        root.mkdir()
        for key, obj in files.items():
            save(root/(key+".json"), obj)
        save(root/"sequence.json", seq)
        save(root/"sources.json", raw)
        save(root/"run.json", dict(commit=commit, started=time.time(), config=CONFIG, case=case, modes=modes))
        verify(Trial(root, files, config.resolve(strict=True)), case, seq, provider=provider(rows, patch, raw))
    else:
        check(action == "audit", action)
    check(read(root/"run.json")["modes"] == modes, "Method binding")
    bound = provider(rows, patch, read(root/"sources.json"))
    result = audit_files(root, case, commit, dict(generate())[case], bound)
    result.update(modes=modes)
    if action == "run":
        save(root/"audit.json", result)
    else:
        check(read(root/"audit.json") == result, "Audit mismatch")
    print(case, modes, result["verification"]["verifiedInTam"], flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        for key, values in read(ROOT/"docs/experiments/relay-local.json")["cases"].items():
            for sha in groups(values):
                print(key, sha)
    else:
        main(*sys.argv[1:])
