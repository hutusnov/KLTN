"""Replay Ledger evidence and prepare identical inputs without generating a patch."""
from pathlib import Path
import sys

from netpolguard.remediation.core import model_request
from scripts.audit_s2_pair import index, measure
from scripts.ledger_holdout import digest
from scripts.run_ledger import ROOT, CONFIG, check, freeze, generate, steps, read, save
from scripts.s2_endpoint_identity import endpoints


def changed_policy(tam, rid, before, after):
    """Ledger has one edited policy per trial. This is not general fault attribution."""
    old, new = index(before), index(after)
    check(old.keys() == new.keys(), "Added or deleted policy")
    changed = [key for key in new if old[key] != new[key]]
    check(len(changed) == 1, "Expected one edited policy")
    ns, name = changed[0]
    relation, = [r for r in tam["relations"] if r["id"] == rid]
    target, = [w for w in tam["workloads"] if w["id"] == relation["destination"]]
    check(target["namespace"] == ns and new[ns, name]["podSelector"] == {"matchLabels": target["matchLabels"]},
          "Edited policy does not select the exact destination")
    policy, = [p for p in after if p["kind"] == "NetworkPolicy"
               and (p["metadata"]["namespace"], p["metadata"]["name"]) == (ns, name)]
    return policy


def replay(root, case, commit):
    files = dict(generate())[case]
    check(freeze() == read(ROOT / "research-design/ledger-holdout.json"), "Frozen input mismatch")
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    run = read(root / "run.json")
    check(run["commit"] == commit and run["case"] == case and run["config"] == CONFIG, "Run mismatch")
    sequence = [s for s in steps(files) if s["stage"] != "selected"]
    check(read(root / "sequence.json") == sequence, "Plan mismatch")
    records, ids, inventory = {}, set(), []
    for step in sequence:
        stage = step["stage"]
        folder = root / stage / "synthetic"
        evidence = read(folder / "evidence.json")
        labels, count, inv = measure(folder, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        ids.add(evidence["runId"])
        check(inv["controlConfig"] == files["controls"], "Controls changed")
        inventory.append((inv["originalInventory"], inv["controlInventory"], endpoints(evidence),
                          inv["policySnapshot"]["namespaceLabels"]))
        expected = files["static_labels"]
        check(labels == (expected if stage == "reference" else dict.fromkeys(expected, "match")), stage)
        records[stage] = dict(labels=labels, attempts=count)
    check(len(ids) == 4 and all(i == inventory[0] for i in inventory), "Repeated run or unstable inventory")
    check(read(root / "observations.json") == dict(stages=records, stableInventory=True, agreesWithStatic=True),
          "Observation mismatch")
    rid, = [k for k, v in records["reference"]["labels"].items() if v != "match"]
    tam = files["tam"]
    oam = read(root / "reference/synthetic/oam.json")
    policy = changed_policy(tam, rid, files["before"]["items"], files["after"]["items"])
    request = model_request(tam, oam, policy, rid)
    objects = dict(tam=tam, oam=oam, policy=policy, request=request)
    return objects, dict(commit=commit, target=rid, classification=records["reference"]["labels"][rid],
                         runIds=sorted(ids), sha256={k: digest(v) for k, v in objects.items()},
                         attempts={k: v["attempts"] for k, v in records.items()})


if __name__ == "__main__":
    source, case, sha, destination = sys.argv[1:]
    objects, summary = replay(Path(source), case, sha)
    root = Path(destination)
    root.mkdir()
    for key, obj in objects.items():
        save(root / (key + ".json"), obj)
    save(root / "summary.json", summary)
