"""Replay the five Relay stages before creating remediation inputs."""
from pathlib import Path
import sys

from scripts.audit_s2_pair import differences
from scripts.relay_holdout import generate, freeze
from scripts.replay_ledger import (ROOT, CONFIG, check, read, save, steps, measure, endpoints,
                                   digest, changed_policy, model_request)

COMMIT = "fcc72bd005f35e9f676a3ab0aea0e3bae8623f64"


def replay(root, case):
    files = dict(generate())[case]
    check(freeze() == read(ROOT / "research-design/relay-holdout.json"), "Frozen inputs")
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    order = ["open", "baseline", "reference", "selected", "restore"]
    if case == "lost-port":
        order[2:4] = reversed(order[2:4])
    run = read(root / "run.json")
    check(run["commit"] == COMMIT and run["case"] == case and run["config"] == CONFIG
          and run["selectedFirst"] is (order[2] == "selected"), "Run identity")
    seq = list(steps(files))
    check(read(root / "sequence.json") == seq, "Plan mismatch")
    records, inventory, labels, ids = {}, [], {}, set()
    end = run["started"]
    for name in order:
        step, = [s for s in seq if s["stage"] == name]
        folder = root / name / "synthetic"
        evidence = read(folder / "evidence.json")
        time = read(folder.parent / "synthetic.time.json")
        check(end <= time["start"] < time["end"] and 0 < time["elapsed"] <= time["end"] - time["start"] + 1,
              "Timing or order")
        end = time["end"]
        observed, count, inv = measure(folder, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        check(inv["controlConfig"] == files["controls"], "Controls changed")
        inventory.append((inv["originalInventory"], inv["controlInventory"], endpoints(evidence),
                          inv["policySnapshot"]["namespaceLabels"]))
        ids.add(evidence["runId"])
        labels[name] = observed
        if name not in ("reference", "selected"):
            check(observed == dict.fromkeys(files["static_labels"], "match"), name)
        records[name] = dict(seconds=time["elapsed"], attempts=count, runId=evidence["runId"])
    check(len(ids) == 5 and all(i == inventory[0] for i in inventory), "Run reuse or unstable inventory")
    full = labels["reference"]
    check(full == files["static_labels"], "Inspect full observation before remediation")
    result = dict(fullAttempts=records["reference"]["attempts"], selectedAttempts=records["selected"]["attempts"],
                  staticVsFull={}, **differences(full, labels["selected"]))
    check(read(root / "comparison.json") == result, "Comparison")
    rid, = result["referenceDrift"]
    tam = files["tam"]
    policy = changed_policy(tam, rid, files["before"]["items"], files["after"]["items"])
    oam = read(root / "reference/synthetic/oam.json")
    inputs = dict(tam=tam, oam=oam, policy=policy, request=model_request(tam, oam, policy, rid))
    return inputs, dict(case=case, commit=COMMIT, order=order, records=records, comparison=result,
                        sha256={k: digest(v) for k, v in inputs.items()})


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[1:])
    rows = {case: replay(source / case, case) for case, _ in generate()}
    check(len({r["runId"] for _, row in rows.values() for r in row["records"].values()}) == 10, "Repeated run")
    destination.mkdir()
    for case, (inputs, row) in rows.items():
        (destination / case).mkdir()
        for name, value in inputs.items():
            save(destination / case / (name + ".json"), value)
    save(destination / "summary.json", {case: row for case, (_, row) in rows.items()})
