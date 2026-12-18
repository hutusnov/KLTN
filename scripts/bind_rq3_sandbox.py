"""Recreate one proposal from two independent, replayable sandbox measurements."""
import argparse
from pathlib import Path

from netpolguard.runtime.audit import replay
from scripts.rq3_sandbox import DOCS, check, digest, propose, read, resource_key, save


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
