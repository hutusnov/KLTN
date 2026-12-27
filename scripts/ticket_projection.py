"""Compare measured Train Ticket slices with static projections of the full deployment."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

from scripts.audit_ticket_slice import audit
from scripts.compare_npguard_ticket import analyzer, digest
from scripts.rq3_rule_delta import classify
from scripts.replay_rq1_ec2 import score, metrics
from scripts.run_ticket_slice import SOURCE, WEB, FARES, inputs, read, check, save

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def project_labels(tam, drift):
    ids = {r["id"] for r in tam["relations"]}
    check(len(ids) == len(tam["relations"]) and drift.keys() <= ids, "Invalid relation IDs")
    return {k: drift.get(k, "match") for k in sorted(ids)}


def predict(binary, out, cache, tam, objects):
    check(all(r["source"] != r["destination"] for r in tam["relations"]), "Self route")
    key = digest([objects, tam])
    if key not in cache:
        data = analyzer(binary, out, "ticket", [], {"tam": tam})(key, objects)["tam"]
        cache[key] = {k.split("/", 1)[1]: v for k, v in data.items()}
    return key, cache[key]


def permission_delta(tam, baseline, changed, predicted):
    names = {w["id"]: f'{w["namespace"]}/{w["name"]}[Deployment]' for w in tam["workloads"]}
    declared = {(names[r["source"]], names[r["destination"]], r["protocol"], r["port"]): r["id"]
                for r in tam["relations"]}
    check(len(declared) == len(tam["relations"]), "Duplicate declared relation")
    delta = classify(baseline, changed, changed)
    actual, summary = {}, {}
    for key, direction in (("remainingMissing", "under-permission"), ("remainingExtra", "over-permission")):
        grants = delta[key]
        covered = [declared[g] for g in grants if g in declared]
        actual.update(dict.fromkeys(covered, direction))
        summary[direction] = dict(changed=len(grants), declared=sorted(covered),
                                  undeclared=len(grants)-len(covered))
    check(actual == predicted, "Different projected grants")
    return summary


def check_subset(full, tam):
    names = {w["id"] for w in tam["workloads"]}
    for field, subset in (
        ("workloads", [w for w in full["workloads"] if w["id"] in names]),
        ("relations", [r for r in full["relations"] if {r["source"], r["destination"]} <= names]),
    ):
        check(sorted(tam[field], key=lambda x: x["id"]) == sorted(subset, key=lambda x: x["id"]),
              "TAM projection " + field)


def run(binary, out, roots):
    sha = sha256(binary.read_bytes()).hexdigest()
    check(sha == read(DOCS / "npguard-ticket.json")["binarySha256"], "Binary mismatch")
    out.mkdir()
    full = read(SOURCE / "tam.json")
    common = read(SOURCE / "app.json")["items"] + read(SOURCE / "control-policies.json")["items"]
    base = read(SOURCE / "baseline.json")["items"]
    cache = {}
    baseline, drift = predict(binary, out, cache, full, common + base)
    check(not drift and len(full["relations"]) == 216, "Full baseline")
    rows = []
    groups = {"database": ["config", "station"], "webReferenceFirst": WEB, "webSelectedFirst": WEB}
    if len(roots) == 14:
        groups.update(fareReferenceFirst=FARES, fareSelectedFirst=FARES)
    cases = [case for group in groups.values() for case in group]
    for case, folder in zip(cases, roots, strict=True):
        evidence = audit(folder, case)
        files = inputs(case)
        for key in ("before", "after", "tam"):
            check(read(folder / (key + ".json")) == files[key], "Archived input mismatch: " + key)
        tam = files["tam"]
        check_subset(full, tam)
        before = files["before"]["items"]
        after = files["after"]["items"]
        (old, new), = [(a, b) for a, b in zip(before, after, strict=True) if a != b]
        check(old in base and old["metadata"] == new["metadata"], "Changed identity")
        changed = [new if x == old else x for x in base]
        full_key, complete = predict(binary, out, cache, full, common + changed)
        before_key, initial = predict(binary, out, cache, tam, before)
        check(not initial, "Slice baseline")
        after_key, predicted = predict(binary, out, cache, tam, after)
        ids = {r["id"] for r in tam["relations"]}
        check(predicted == {k: v for k, v in complete.items() if k in ids}, "Projection differs")
        observed = evidence["comparison"]["referenceDrift"]
        counts = score(project_labels(tam, predicted), project_labels(tam, observed))
        grants = permission_delta(full, read(out / baseline / "connections.json"),
                                  read(out / full_key / "connections.json"), complete)
        rows.append(dict(case=case, fullPolicyDelta=grants, first=evidence.get("first", "reference"), commit=evidence["commit"],
                         relations=len(ids), sliceBefore=before_key, sliceAfter=after_key, fullAfter=full_key,
                         predicted=predicted, observed=observed, counts=counts,
                         outsideSlice={k: v for k, v in complete.items() if k not in ids}))
    totals = {}
    offset = 0
    for name, cohort in groups.items():
        group = rows[offset:offset + len(cohort)]
        offset += len(cohort)
        check(all(r["first"] == ("selected" if name.endswith("SelectedFirst") else "reference")
                  for r in group), "Wrong run order")
        counts = Counter()
        for row in group:
            counts.update(row["counts"])
        totals[name] = metrics(counts)
    save(out / "scores.json", dict(reference="NP-Guard", independentReview=False,
         fullRuntimeExecuted=False, fullBaseline=baseline, binarySha256=sha, totals=totals, cases=rows))


if __name__ == "__main__":
    binary, output, *roots = map(Path, sys.argv[1:])
    run(binary.resolve(), output, roots)
