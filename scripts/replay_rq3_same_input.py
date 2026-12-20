"""Recompute a rule proposal using the exact archived input to a model proposal."""
import argparse
import json
from pathlib import Path

from netpolguard.remediation.core import digest, propose_rule, validate_proposal
from netpolguard.remediation.screen import declared_grants
from scripts.audit_remediation_history import check, drift, read


def compare_input(tam, oam, model, prior, bindings):
    before, candidate = validate_proposal(model, tam)
    _, previous = validate_proposal(prior, tam)
    target = model["targetRelationId"]
    check(model["method"] == "model-import" and prior["method"] == "rule-based", "Method")
    for key, record in (("model-import", model), ("rule-based", prior)):
        check({k: record[k] for k in bindings[key]} == bindings[key], "Historical binding")
    check(digest(oam) == model["oamSha256"], "Incorrect source OAM")
    check(drift(tam, oam) == {target: model["targetClassification"]}, "Target mismatch")
    rule = propose_rule(tam, oam, before, target)
    _, proposed = validate_proposal(rule, tam)
    keys = ("tamSha256", "oamSha256", "beforeSha256", "targetRelationId", "targetClassification")
    check(all(rule[k] == model[k] for k in keys), "Inputs differ")
    check(all(prior[k] == model[k] for k in keys if k != "oamSha256"), "Historical target")

    def grants(obj):
        return sorted(declared_grants(tam, obj, "allow") | declared_grants(tam, obj, "deny"))

    return dict(input={k: model[k] for k in keys}, sameAsHistoricalRule=proposed == previous,
                samePolicy=proposed == candidate, sameDeclaredGrants=grants(proposed) == grants(candidate),
                rule=dict(afterSha256=digest(proposed), grants=grants(proposed)),
                model=dict(afterSha256=digest(candidate), grants=grants(candidate)))


def run(root):
    history = read(Path(__file__).resolve().parents[1] / "docs/experiments/rq3-history.json")
    cases = {}
    for case in ("blocked", "open"):
        rule, model = (root / method / (case + "-verified") for method in ("rule", "model"))
        bindings = {r["method"]: r["bindings"] for r in history["runs"] if r["case"] == case}
        cases[case] = compare_input(read(model / "tam.json"), read(rule / "before/oam.json"),
                                    read(model / "proposal.json"), read(rule / "proposal.json"), bindings)
    return dict(runtimeExecuted=False, modelExecuted=False, independentEvaluation=False, cases=cases)


def screen_original(root, evidence_root):
    from netpolguard.remediation.snapshot import assess

    result = run(root)
    for case, row in result["cases"].items():
        name = case + "-verified"
        observed = evidence_root / name / "before"
        model = root / "model" / name
        tam = read(model / "tam.json")
        oam, evidence = read(observed / "oam.json"), read(observed / "evidence.json")
        proposal = read(model / "proposal.json")
        rule = propose_rule(tam, oam, proposal["before"], proposal["targetRelationId"])
        for method, candidate in (("model", proposal), ("rule", rule)):
            verdict = assess(tam, oam, evidence, candidate)
            check(verdict["afterSha256"] == row[method]["afterSha256"], "Changed proposal")
            row[method]["screen"] = verdict
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--evidence-root", type=Path)
    args = parser.parse_args()
    result = screen_original(args.data, args.evidence_root) if args.evidence_root else run(args.data)
    with args.output.open("x", encoding="utf8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
