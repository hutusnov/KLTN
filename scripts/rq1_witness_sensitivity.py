"""Offline sensitivity of EC2 labels to the witness ingress policy."""
from hashlib import sha256
from pathlib import Path
import sys

from scripts.compare_npguard import compare_runtime
from scripts.compare_npguard_ticket import analyzer
from scripts.prepare_s2 import check, prepare, read, save
from scripts.s2_rename import model, projection

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def omit(items, namespace):
    filtered = [o for o in items if not (
        o["kind"] == "NetworkPolicy" and o["metadata"].get("namespace") == namespace
        and o["metadata"]["name"] == "npg-witness-access")]
    check(len(filtered) == len(items) - 1, "Expected one witness policy")
    return filtered


def classify(items, tam):
    actual = model(projection(items, False), tam)
    return {r["id"]: ("over-permission" if actual[r["id"]] == "allow" else "under-permission")
            for r in tam["relations"] if actual[r["id"]] != r["expected"]}


def run(binary, out):
    fingerprint = sha256(binary.read_bytes()).hexdigest()
    check(fingerprint == read(DOCS / "npguard-ticket.json")["binarySha256"], "Analyzer mismatch")
    out.mkdir()
    plan = prepare("small")
    cases, observed = {}, {}
    for app, data in plan["inputs"].items():
        tam = data["tam"]
        ns, = {w["namespace"] for w in tam["workloads"]}
        analyze = analyzer(binary, out, app, [], {"tam": tam})
        def evaluate(name, items):
            result = classify(items, tam)
            other = analyze(app + "-" + name, items)["tam"]
            comparable = {app + "/" + r["id"]: result[r["id"]] for r in tam["relations"]
                          if r["source"] != r["destination"] and r["id"] in result}
            check(comparable == other, "Analyzer disagreement: " + name)
            return result
        check(not evaluate("baseline", plan["before"]) and
              not evaluate("baseline-omit", omit(plan["before"], ns)), "Baseline changed")
        for key, case in plan["cases"].items():
            if case["app"] != app:
                continue
            name = key.split("/")[1]
            original = evaluate(name, case["after"])
            reduced = evaluate(name + "-omit", omit(case["after"], ns))
            observed[key] = {app + "/" + k: v for k, v in original.items()}
            cases[key] = dict(withWitness=original, withoutWitness=reduced)
    _, rows = compare_runtime(observed)
    check(len(rows) == 18 and all(r["agrees"] and "excludedTeaStoreR008" not in r for r in rows),
          "Observed outcomes disagree")
    return dict(runtimeExecuted=False, profile="small", binarySha256=fingerprint,
                excludedFromNPGuard=["teastore/r008"], cases=cases)


if __name__ == "__main__":
    binary, dest = map(Path, sys.argv[1:])
    save(dest / "result.json", run(binary.resolve(), dest))
