"""Verify downloaded Web UI runs and export a summary without infrastructure identifiers."""

from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

from netpolguard.oam import validate_oam
from netpolguard.diff import compare


def inspect(folder):
    def load(name):
        return json.loads((folder / name).read_text(encoding="utf8"))

    report, plan, tam, evidence, oam = map(
        load,
        ("report.json", "logical-plan.json", "tam.json", "evidence.json", "oam.json"),
    )
    summary = report["summary"]
    if plan["tamSha256"] != report["tamSha256"]:
        raise ValueError(f"Mismatched plan in {folder.name}")
    if report["runtimeExecuted"]:
        if validate_oam(oam, tam) or compare(tam, oam)["summary"] != summary:
            raise ValueError(f"Replay mismatch in {folder.name}")
    elif report["exitCode"] == 0:
        raise ValueError("Missing runtime evidence for pass")
    cleanup = evidence["cleanup"]
    removed = {(i["namespace"], i["name"]) for i in cleanup if i["deleted"]}
    created = {(i["namespace"], i["probeName"]) for i in evidence["sourceMapping"]}
    if removed != created or len(cleanup) != len(created):
        raise ValueError(f"Review cleanup in {folder.name}")
    return dict(
        run=folder.name[:8],
        utc=evidence["runStartedAt"],
        strategy=plan["strategy"],
        rule=plan.get("selectionRule"),
        fallback=plan.get("fallbackReason"),
        selected=len(plan["selectedRelations"]),
        **summary,
        removed=len(removed),
        code=report["exitCode"],
        digest=sha256((folder / "report.json").read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    rows = sorted(
        (
            inspect(p)
            for p in args.raw.iterdir()
            if p.is_dir() and re.fullmatch("[0-9a-f]{32}", p.name)
        ),
        key=lambda r: r["utc"],
    )
    if not rows:
        parser.error("No downloaded runs")
    with args.csv.open("x", encoding="utf8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "runs,", sum(x["removed"] for x in rows), "probe Pods removed")
