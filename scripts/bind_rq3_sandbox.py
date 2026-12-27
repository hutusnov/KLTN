"""Recreate one proposal from two independent, replayable sandbox measurements."""
import argparse
from pathlib import Path

from netpolguard.runtime.audit import replay
from scripts.audit_scale_policies import compare, index
from scripts.rq3_sandbox import DOCS, check, digest, propose, read, resource_key, save


def check_snapshots(row, base, controls, policy, good, bad):
    ns = row["namespace"]
    check(digest(base) == row["base"] and digest(controls) == row["controls"]
          and digest(policy) == row["fault"], "Sandbox input digest mismatch")
    key = resource_key(policy)
    changed = [policy if resource_key(x) == key else x for x in base]
    check(index(changed) != index(base), "Fault must change one baseline policy")
    for expected, evidence in ((base, good), (changed, bad)):
        snapshot = evidence["policySnapshot"]
        check(snapshot["namespaceLabels"][ns].get("netpolguard.io/purpose") == "remediation-sandbox"
              and evidence["controlConfig"] == controls, "Sandbox purpose or controls differ")
        compare(index(expected), index(snapshot["policies"]))
    for field in ("originalInventory", "controlInventory"):
        check(good[field] and good[field] == bad[field], "Workload or sentinel changed")
    check(good["effectiveConfig"] == bad["effectiveConfig"], "Probe settings changed")


def bind(folder, baseline, fault, output):
    manifest = read(DOCS / "rq3-sandbox.json")
    row, = [item for item in manifest["cases"] if item["folder"] == folder.name]
    tam = read(folder / "tam.json")
    policy = read(folder / "fault.json")
    check(digest(tam) == row["tam"] and digest(policy) == row["fault"]
          and policy["metadata"]["namespace"] == row["namespace"],
          "Wrong sandbox")
    good, bad = replay(tam, baseline), replay(tam, fault)
    app = row["case"].split("/")[0]
    check(good["runId"] != bad["runId"] and good["exitCode"] == 0 and not good["drift"]
          and bad["exitCode"] == 1 and {app + "/" + k: v for k, v in bad["drift"].items()} == row["observed"],
          "Baseline or fault not reproduced")
    check_snapshots(row, read(folder / "base.json")["items"], read(folder / "controls.json"), policy,
                    read(baseline / "evidence.json"), read(fault / "evidence.json"))
    oam = read(fault / "oam.json")
    check(digest(oam) != row["sourceOam"] and oam["config"]["attempts"] == 3
          and read(baseline / "oam.json")["config"]["attempts"] == 3, "Wrong observation protocol")
    status, proposal = propose(tam, oam, [policy], resource_key(policy), bad["drift"])
    check(status == "proposed" and proposal["afterSha256"] == row["candidate"], "Candidate changed")
    save(output, proposal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "baseline", "fault", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    bind(args.folder, args.baseline, args.fault, args.output)
