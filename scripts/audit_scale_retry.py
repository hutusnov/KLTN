"""Track an interrupted pair and its replacement without changing raw evidence."""

import argparse
import json
from pathlib import Path

from scripts.audit_scale_method import verify_block
from scripts.scale_checkpoint import verify_archive
from scripts.score_single_node import check, read
from scripts.summarize_scaled_pairs import aggregate


def replacement(rows, profile, index, expected, new_block):
    matching = [
        r
        for r in rows
        if (r["profile"], r["round"], r["application"], r["case"])
        == (profile, expected["round"], expected["application"], expected["case"])
    ]
    check(len(matching) <= 1, "Duplicate replacement")
    if not matching:
        return "pending"
    r = matching[0]
    check(
        r["block"] == new_block
        and r["index"] == index
        and r["order"] == expected["order"],
        "Unconfirmed replacement or changed order",
    )
    return "verified"


def audit_retry(snapshot, old, new):
    for d in (old, new):
        verify_block(d)
    config, next_config = [read(d / "out/profile.json") for d in (old, new)]
    before, after = [read(d / "out/schedule.json") for d in (old, new)]
    idx = next_config["offset"]
    pos = idx - config["offset"]
    check(
        0 <= pos < len(before)
        and before[pos:] == after
        and len(after) == next_config["count"],
        "Schedule discontinuity",
    )
    check(
        all(config[k] == next_config[k] for k in ("round", "profile")), "Cohort changed"
    )
    key = f"case{idx:02}"
    f = old / "out" / key
    digest, files = verify_archive(old, f"failed{idx:02}")
    check(not (f / "done").exists(), "Interrupted run marked complete")
    expected = after[0]
    evidence_path = f / "change-aware" / expected["application"] / "evidence.json"
    for p in (
        evidence_path,
        f / "restored/codes.json",
        f / "change-aware/codes.json",
        f / "full-matrix/codes.json",
    ):
        check(p.relative_to(old).as_posix() in files, p)
    check(read(evidence_path)["inventoryStable"] is False, "Unexpected failure type")
    check(read(f / "restored/codes.json") == [0, 0], "Restoration not confirmed")
    rows = read(snapshot / "pairs.json")
    check(
        aggregate(rows) == read(snapshot / "summary.json")["profiles"],
        "Invalid summary",
    )
    state = replacement(rows, config["profile"], idx, expected, new.name)
    if state == "verified":
        check((new / "out" / key / "done").is_file(), "Missing completion marker")
        _, paths = verify_archive(new, key)
        for strategy in ("full-matrix", "change-aware", "restored"):
            check(
                f"out/{key}/{strategy}/codes.json" in paths, "Missing strategy evidence"
            )
    return {
        "excludedBlock": old.name,
        "excludedArchiveSha256": digest,
        "reason": "inventoryStable=false",
        "excludedCodes": {
            s: read(f / s / "codes.json")
            for s in ("full-matrix", "change-aware", "restored")
        },
        "index": idx,
        "expected": expected,
        "replacementBlock": new.name,
        "replacementStatus": state,
        "verifiedPairs": len(rows),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "old", "new"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    report = audit_retry(args.snapshot, args.old, args.new)
    with (args.snapshot / "retry.json").open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    print(report["replacementStatus"], report["verifiedPairs"])
