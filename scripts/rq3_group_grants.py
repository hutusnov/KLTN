"""Compare frozen ingress tuples without assigning a runtime verdict."""
from pathlib import Path
import sys

from netpolguard.remediation.screen import baseline_review
from scripts.rq3_group_scope import check, digest, load_frozen, save


def compare(model, rule):
    before = model["before"]
    check(before == rule["before"], "Different starting policies")
    check(before["spec"].get("ingress", []) == [], "Expected a missing ingress rule")
    rows = {}
    for name, proposal in (("model", model), ("rule", rule)):
        after = proposal["after"]
        delta = baseline_review(before, before, after)
        rows[name] = dict(policySha256=digest(after), rules=len(after["spec"]["ingress"]),
                          grants=delta["addedOutsideBaseline"])
    return dict(policy=before["metadata"], destination=before["spec"]["podSelector"],
                sameTuples=rows["model"]["grants"] == rows["rule"]["grants"],
                sameDocument=model["after"] == rule["after"], methods=rows)


def audit(archive):
    return dict(runtimeVerified=False, cases={
        key: compare(load_frozen(archive, key, "model"), load_frozen(archive, key, "rule"))
        for key in ("tea", "catalog")})


if __name__ == "__main__":
    archive, output = map(Path, sys.argv[1:])
    save(output, audit(archive))
