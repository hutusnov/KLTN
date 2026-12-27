"""Offline, cross-tool comparison of the frozen grouped RQ3 candidates."""
from hashlib import sha256
from pathlib import Path
import sys

from scripts.compare_npguard_ticket import analyzer
from scripts.rq1_witness_sensitivity import classify
from scripts.rq3_group_scope import DOCS, check, digest, load_frozen, read, save
from scripts.tea_patch_trial import prepare


def split(tam):
    rows = tam["relations"]
    skipped = [r["id"] for r in rows if r["source"] == r["destination"]]
    check(len({r["id"] for r in rows}) == len(rows), "Duplicate relation")
    return dict(comparable=len(rows) - len(skipped), excludedSelf=skipped)


def replace(items, proposal):
    old, new = proposal["before"], proposal["after"]
    check(items.count(old) == 1 and old["kind"] == new["kind"] == "NetworkPolicy"
          and old["metadata"] == new["metadata"], "Policy mismatch")
    return [new if x == old else x for x in items]


def run(binary, archive, dest):
    fingerprint = sha256(binary.read_bytes()).hexdigest()
    check(fingerprint == read(DOCS / "npguard-ticket.json")["binarySha256"], "Unexpected analyzer")
    dest.mkdir()
    cases = {}
    for key in ("tea", "catalog"):
        files, _ = prepare(key == "catalog")
        scopes = {k: files[k] for k in ("tam", "extra")}
        coverage = {k: split(tam) for k, tam in scopes.items()}
        analyze = analyzer(binary, dest, key, [], scopes)
        configs = dict(baseline=files["before"]["items"], fault=files["after"]["items"])
        for method in ("model", "rule"):
            configs[method] = replace(configs["fault"], load_frozen(archive, key, method))
        rows = {}
        for name, items in configs.items():
            external = analyze(key + "-" + name, items)
            results = {}
            for scope, tam in scopes.items():
                predicted = classify(items, tam)
                excluded = coverage[scope]["excludedSelf"]
                checked = {key + "/" + k: v for k, v in predicted.items() if k not in excluded}
                results[scope] = dict(local=predicted, npguard=external[scope],
                                      agreeOnComparable=external[scope] == checked)
            rows[name] = dict(snapshotSha256=digest(items), scopes=results)
        cases[key] = dict(coverage=coverage, configurations=rows)
    return dict(runtimeExecuted=False, kubernetesAcceptance=None, binarySha256=fingerprint, cases=cases)


if __name__ == "__main__":
    binary, archive, dest = map(Path, sys.argv[1:])
    save(dest / "summary.json", run(binary.resolve(), archive, dest))
