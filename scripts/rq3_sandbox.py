"""Prepare isolated RQ3 fixtures and bind proposals only to new sandbox observations."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from netpolguard.remediation.core import digest, validate_proposal
from netpolguard.tam import validate_tam
from scripts.rq1_effects import DOCS
from scripts.rq3_rule_replay import analyze, check, prepare, propose, read, resource_key, save


def relocate(doc, old, ns):
    result = deepcopy(doc)
    check(result["metadata"]["namespace"] == old and "namespaceSelector" not in json.dumps(doc),
          "Unsupported namespace dependency")
    result["metadata"]["namespace"] = ns
    check(old not in json.dumps(result), "Embedded namespace")
    return result


def build(archive, binary, dest):
    plan = prepare("small")
    report = read(DOCS / "rq3-rule-replay.json")
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    check(sha == read(DOCS / "rq3-rule-delta.json")["archiveSha256"], "Unknown patch archive")
    check(hashlib.sha256(binary.read_bytes()).hexdigest() == report["binarySha256"], "Analyzer changed")
    dest.mkdir()
    rows = []
    with ZipFile(archive) as z:
        for i, row in enumerate(report["cases"]):
            if row["status"] != "proposed":
                continue
            name = f"case{i:02}"
            case = plan["cases"][row["case"]]
            app = case["app"]
            src = plan["inputs"][app]
            proposal = json.loads(z.read(name + "/proposal.json"))
            before, after = validate_proposal(proposal, src["tam"])
            check(before in case["after"] and digest(after) == row["afterSha256"]
                  and proposal["oamSha256"] == row["oamSha256"], name)
            ns = "npg-remediation-" + name
            old = before["metadata"]["namespace"]
            tam, controls = deepcopy(src["tam"]), deepcopy(src["controls"])
            check({w["namespace"] for w in tam["workloads"]} == {old}
                  and controls["sentinel"]["namespace"] == old, name)
            for w in tam["workloads"]:
                w["namespace"] = ns
            controls["sentinel"]["namespace"] = ns
            check(not validate_tam(tam), name)
            folder = dest / name
            folder.mkdir()
            save(folder / "namespace.json", dict(apiVersion="v1", kind="Namespace",
                 metadata=dict(name=ns, labels={"netpolguard.io/purpose": "remediation-sandbox"})))
            save(folder / "tam.json", tam)
            save(folder / "controls.json", controls)
            base = [relocate(x, old, ns) for x in plan["before"] if x["metadata"]["namespace"] == old]
            key = resource_key(before)
            original, = [x for x in plan["before"] if resource_key(x) == key]
            faulty, fixed = (relocate(x, old, ns) for x in (before, after))
            save(folder / "fault.json", faulty)
            save(folder / "candidate-reference.json", fixed)
            save(folder / "restore.json", relocate(original, old, ns))
            save(folder / "base.json", dict(apiVersion="v1", kind="List", items=base))
            for stage, replacement in (("baseline", None), ("fault", faulty), ("candidate", fixed)):
                docs = [replacement if replacement and resource_key(x) == resource_key(faulty)
                        else x for x in base]
                predicted = analyze(binary, folder / stage, docs, {app: {"tam": tam}})
                check(predicted == (row["observed"] if stage == "fault" else {}), (name, stage))
            rows.append(dict(case=row["case"], folder=name, namespace=ns, observed=row["observed"],
                             sourceOam=row["oamSha256"], tam=digest(tam), fault=digest(faulty), candidate=digest(fixed),
                             base=digest(base), controls=digest(controls),
                             relations=len(tam["relations"]), staticStages=3))
    check(len(rows) == 10, "Incomplete")
    save(dest / "manifest.json", dict(archiveSha256=sha, binarySha256=report["binarySha256"],
                                     runtimeExecuted=False, cases=rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "binary", "dest"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.archive, args.binary, args.dest)
