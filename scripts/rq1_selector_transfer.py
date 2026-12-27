"""Offline selector transfer from two pinned Zenodo examples. Never deploy the archive."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import yaml

from scripts.prepare_e4_candidates import ROOT, apply_mutation, check, digest, evaluate, read

SHA256 = "29f857b9d0d019ca1567546d5ca48c679dd085a7054e982f8954b41286428122"
EXAMPLES = (
    (213, "isolation/ensure_network_policy_configured_in_labels", "target-mismatch", "M01"),
    (270, "operating/dangling-networkpolicypeer-podselector", "peer-mismatch", "M08"),
)


def transfer(folder, case_id, operator, selector):
    tam = read(folder / "tam.json")
    base = read(folder / "baseline.json")["items"]
    common = [{"kind": "Pod", "metadata": {**d["metadata"],
               "labels": d["spec"]["template"]["metadata"]["labels"]}}
              for d in read(folder / "app.json")["items"] if d["kind"] == "Deployment"]
    common += read(folder / "control-policies.json")["items"]
    expected = {r["id"]: r["expected"] for r in tam["relations"]}
    check(evaluate(common + base, tam) == expected, "Baseline mismatch")
    case, = [c for c in read(folder / "cases.json") if c["id"] == case_id]
    mutation = case["mutation"]
    path = ["spec", "podSelector"] if operator == "M01" else ["spec", "ingress", 0, "from"]
    check(case["operator"] == operator and mutation["path"] == path, "Operator mismatch")
    replacement = selector if operator == "M01" else [{"podSelector": selector}]
    changed = apply_mutation(base, dict(mutation, after=replacement))
    check(digest(changed) != case["afterSha256"], "Expected distinct policy")
    observed = evaluate(common + changed, tam)
    labels = {rid: "under-permission" if intent == "allow" else "over-permission"
              for rid, intent in expected.items() if observed[rid] != intent}
    original = evaluate(common + apply_mutation(base, mutation), tam)
    return dict(application=folder.name, analogousCase=case_id, resource=mutation["resource"],
                afterSha256=digest(changed), modeledDrift=labels, sameModeledAccess=original == observed)


def audit(path):
    check(hashlib.sha256(path.read_bytes()).hexdigest() == SHA256, "Unexpected archive")
    examples = []
    with ZipFile(path) as archive:
        rows = list(csv.DictReader(io.StringIO(archive.read("ISSTA_total.csv").decode("utf-8-sig"))))
        for line, directory, case_id, operator in EXAMPLES:
            check(rows[line - 2]["Case Name"] == directory.split("/")[-1], "CSV mismatch")
            member = "misconfiguration_yaml_file/manifest/" + directory + "/output_1.yaml"
            raw = archive.read(member)
            obj, = [d for d in yaml.safe_load_all(raw) if d and d["kind"] == "NetworkPolicy"]
            spec = obj["spec"]
            selector = (spec["podSelector"] if operator == "M01" else
                        spec["ingress"][0]["from"][0]["podSelector"])
            results = [transfer(ROOT / "extended-candidates-v2" / app, case_id, operator, selector)
                       for app in ("teastore", "online-boutique")]
            examples.append(dict(csvRowIncludingHeader=line, member=member, operator=operator,
                                 memberSha256=hashlib.sha256(raw).hexdigest(), selector=selector, results=results))
    return dict(doi="10.5281/zenodo.21288745", sha256=SHA256, runtimeExecuted=False,
                independentLabels=False, examples=examples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = audit(args.archive)
    with args.output.open("x", encoding="utf8", newline="\n") as out:
        json.dump(data, out, indent=2)
        out.write("\n")
