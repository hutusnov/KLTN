"""Group deterministic patch outcomes by the exact same observed TAM alert."""
from collections import defaultdict
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import yaml

from netpolguard.remediation.core import validate_proposal
from scripts.compare_npguard import project
from scripts.prepare_s2 import check, prepare, read, save
from scripts.rq1_effects import DOCS
from scripts.rq3_rule_delta import audit, digest, index


def summarize(path):
    delta = audit(path)
    check(delta == read(DOCS / "rq3-rule-delta.json"), "Different rule archive")
    effects = read(DOCS / "rq1-effects.json")["small"]["cases"]
    plan = prepare("small")
    groups = defaultdict(list)
    with ZipFile(path) as z:
        report = json.loads(z.read("report.json"))
        check(report == read(DOCS / "rq3-rule-replay.json"), "Rule reference mismatch")
        baseline = index(json.loads(z.read("baseline/connections.json")))
        for i, row in enumerate(report["cases"]):
            name, alert = row["case"], row["observed"]
            check(effects[name]["drift"] == alert, name)
            if not alert:
                check(row["status"] == "control", name)
                continue
            (relation, direction), = alert.items()
            item = dict(case=name, status=row["status"])
            groups[(relation, direction)].append(item)
            prefix = f"case{i:02}/"
            before = json.loads(z.read(prefix + "before/connections.json"))
            check(digest(sorted(index(before).items())) == effects[name]["connections"], name)
            if row["status"] != "proposed":
                continue
            proposal = json.loads(z.read(prefix + "proposal.json"))
            app, target = relation.split("/")
            old, new = validate_proposal(proposal, plan["inputs"][app]["tam"])
            check(old in plan["cases"][name]["after"] and proposal["oamSha256"] == row["oamSha256"]
                  and proposal["targetRelationId"] == target and proposal["targetClassification"] == direction,
                  "Patch does not match original alert")
            source = plan["cases"][name]["after"]
            check(source.count(old) == 1 and list(yaml.safe_load_all(z.read(prefix + "after/input.yaml"))) ==
                  [new if x == old else x for x in source], "Unexpected policy or unrelated change")
            after = json.loads(z.read(prefix + "after/connections.json"))
            check(not project(plan["inputs"], after), name)
            item.update(policyDigest=digest(new), connectionDigest=digest(sorted(index(after).items())),
                        sameAsBaseline=index(after) == baseline)
    check({r["case"] for rows in groups.values() for r in rows} ==
          {k for k, v in effects.items() if v["drift"]}, "Case mismatch")
    return dict(runtimePatchVerified=False, modelExecuted=False, archiveSha256=delta["archiveSha256"],
                groups=[dict(relation=k, direction=d, cases=rows) for (k, d), rows in sorted(groups.items())])


if __name__ == "__main__":
    save(Path(sys.argv[2]), summarize(Path(sys.argv[1])))
