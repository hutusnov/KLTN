"""Recompute one extracted synthetic trial without contacting Kubernetes."""
import argparse
import json
from pathlib import Path

from scripts.run_synthetic_lab import generate, steps, measure, differences, endpoints
from scripts.prepare_s2 import read, check


def replay(root, layout, case):
    if case.startswith("ticket-"):
        from scripts.run_ticket_slice import inputs
        check(layout == "single", "Train Ticket uses a single namespace")
        files = inputs(case.removeprefix("ticket-"))
    elif case == "injected-label":
        from scripts.run_label_trial import inputs
        files = inputs(layout == "split")
    elif case in ("target-only", "target-retained", "peer"):
        from scripts.run_selector_trial import inputs
        check(layout == "single", "Expected a single namespace")
        files = inputs(case)
    else:
        files = dict(generate(layout == "split"))[case]
    return replay_files(root, files, case)


def replay_files(root, files, case):
    for k, v in files.items():
        check(read(root / (k + ".json")) == v, k)
    seq = list(steps(files))
    check(json.loads(json.dumps(seq)) == read(root / "sequence.json"), "sequence")
    obs = {}
    for step in seq:
        name = step["stage"]
        path = root / name / "synthetic"
        labels, count, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        if inv:
            inv["endpointIdentities"] = endpoints(read(path / "evidence.json"))
            check(inv["controlConfig"] == files["controls"], name)
            for obj in files[step["snapshot"]]["items"]:
                if obj["kind"] == "Namespace":
                    meta = obj["metadata"]
                    check(inv["policySnapshot"]["namespaceLabels"][meta["name"]]["zone"]
                          == meta["labels"]["zone"], name)
        if name in ("open", "baseline", "restore"):
            check(len(labels) == len(files["tam"]["relations"]) and set(labels.values()) == {"match"}, name)
        obs[name] = labels, count, inv
    full, n, a = obs["reference"]
    selected, m, b = obs["selected"]
    check(a == b if selected else b is None, "inventory")
    predicted = files["static_labels"]
    check(full.keys() == predicted.keys(), "scope")
    mismatch = {rid: dict(predicted=v, observed=full[rid]) for rid, v in predicted.items() if full[rid] != v}
    result = dict(fullAttempts=n, selectedAttempts=m, staticVsFull=mismatch, **differences(full, selected))
    check(result == read(root / "comparison.json"), "comparison")
    if case == "injected-label":
        from scripts.audit_s2_pair import replay_guard
        uid = read(root / "beta.json")["metadata"]["uid"]
        for stage in ("open", "baseline", "reference", "restore"):
            beta, = obs[stage][2]["originalInventory"]["beta"]
            check(beta["uid"] == uid and beta["labels"].get("injected") ==
                  (None if stage == "open" else "yes"), stage)
        guarded = read(root / "guard/evidence.json")
        report = read(root / "guard/report.json")
        check(guarded["emptyScopeInventory"] == a["originalInventory"], "Changed Pods")
        check(not guarded.get("samples") and not report["runtimeExecuted"] and
              report["orchestration"]["exitCode"] == 3, "Expected no probe")
        mode, missing = replay_guard(files["tam"], files["before"]["items"],
                                     files["after"]["items"], set(), guarded)
        check(mode == "emptyScopeChecked" and missing == sorted(
            r["id"] for r in files["tam"]["relations"] if r["destination"] == "beta"), mode)
        result.update(guardScope=missing, betaUid=uid, commit=read(root / "run.json")["commit"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layout", choices=["single", "split"])
    parser.add_argument("case")
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.root, args.layout, args.case), indent=2))
