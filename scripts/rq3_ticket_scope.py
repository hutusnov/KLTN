"""Link frozen rule outputs to a separate kind trial and full static policy scope."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from hashlib import sha256

from scripts.audit_ticket_rule import CASES, audit
from scripts.ticket_rule_replay import DOCS, SOURCE, check, classify, predict, read, replace, save
from scripts.rq3_ticket_rules import FIRST, DIGEST, digest, replay, unpack

KIND = "NetPolGuard-TrainTicket-RQ3-50491173750.zip"
SHA = "a0236adc4df93b4f503082b311f1bf84563b7577e05634fec7a9259fb74f4a6a"


def link(row, proposal, trial, other):
    for field in ("tamSha256", "beforeSha256", "afterSha256", "targetRelationId", "targetClassification"):
        check(proposal[field] == other[field], field)
    check(trial["case"] == row["case"] and trial["patchSha256"] == row["candidateSha256"]
          and trial["oamSha256"] != row["oamSha256"], "Not a distinct observed input")
    return trial["oamSha256"]


def run(archives, binary, dest):
    records = read(DOCS / "rq3-ticket-rules.json")
    check(sha256(binary.read_bytes()).hexdigest() == records["binarySha256"], "Binary mismatch")
    dest.mkdir()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        unpack(archives / KIND, root, SHA)
        trials = [audit(root / c / "trial", c) for c in CASES]
        check(trials == read(DOCS / "ticket-rule-runtime.json")["cases"], "Historical trial")
        others = {c: read(root / c / "trial/proposal.json") for c in CASES}
        unpack(archives / FIRST, root / "inputs", DIGEST)
        rows = replay(root / "inputs", binary, dest)
        check(rows == records["trials"], "Rule replay")
    tam = read(SOURCE / "tam.json")
    base = [x for name in ("app", "control-policies", "baseline") for x in read(SOURCE / (name+".json"))["items"]]
    cache, results = {}, {}
    baseline, alerts = predict(binary, dest, cache, tam, base)
    check(not alerts and baseline == read(DOCS / "ticket-projection.json")["fullBaseline"], "Baseline")
    for row in rows:
        if "candidateSha256" not in row:
            continue
        case = row["case"]
        if case in results:
            check(results[case]["patch"] == row["candidateSha256"], "Different repeated patch")
            continue
        proposal = read(dest / row["run"] / "proposal.json")
        old, new = proposal["before"], proposal["after"]
        clean, = [o for o in base if o["kind"] == old["kind"] and o["metadata"] == old["metadata"]]
        before, pre = predict(binary, dest, cache, tam, replace(base, clean, old))
        after, post = predict(binary, dest, cache, tam, replace(base, clean, new))
        delta = classify(*(read(dest / k / "connections.json") for k in (baseline, before, after)))
        save(dest / (case + "-delta.json"), delta)
        record = dict(patch=digest(new), sourceOam=row["oamSha256"], predictedBefore=pre, predictedAfter=post,
                      permissions={k:len(v) for k,v in delta.items()}, separateKindOam=None)
        if case in others:
            record["separateKindOam"] = link(row, proposal, trials[CASES.index(case)], others[case])
        results[case] = record
    save(dest / "scope.json", dict(runtimeExecuted=False, kindArchiveSha256=SHA, ruleArchiveSha256=DIGEST,
         staticRelations=len(tam["relations"]), baseline=baseline, cases=results))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
