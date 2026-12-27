"""Rebuild the 180 paired measurements offline without modifying the source snapshot."""
import argparse
import json
from pathlib import Path

from scripts import audit_scale_inventory, audit_scale_oam, audit_scale_policies
from scripts import report_scale_costs, report_scale_order, report_scale_rounds
from scripts.audit_scale_retry import audit_retry
from scripts.scale_checkpoint import checkpoint, sha
from scripts.score_single_node import read, check
from scripts.summarize_scaled_pairs import summarize


def reproduce(source, output):
    check(output.parent.resolve() == source.parent.resolve(), "Use a sibling folder")
    blocks = [source.parent / b["directory"] for b in read(source / "summary.json")["blocks"]]
    check(not output.exists() and len(set(blocks)) == len(blocks) == 24, "Check output and blocks")
    summary = summarize(blocks, output)
    rows = read(output / "pairs.json")
    check(len(rows) == 180 and read(source / "pairs.json") == rows, "Pairs differ")
    check(summary == read(source / "summary.json"), "Summary differs")
    check((source / "pairs.csv").read_bytes() == (output / "pairs.csv").read_bytes(), "CSV differs")

    def compare(name, result):
        check(result == read(source / name), name)
        with (output / name).open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2)
        print("OK", name, flush=True)

    for profile in ("small", "medium"):
        group = [b for b in blocks if read(b / "out/profile.json")["profile"] == profile]
        index = checkpoint(group)
        check(index["verifiedPairs"] == 90 and not index["pendingLocalVerification"], profile)
        index["pairsSha256"] = sha(output / "pairs.json")
        compare(profile + "-archives.json", index)
    compare("inventory-audit.json", audit_scale_inventory.audit(output))
    compare("oam-audit.json", audit_scale_oam.audit(output))
    compare("policies.json", [audit_scale_policies.audit(b) for b in blocks])
    compare("retry.json", audit_retry(output, source.parent / "rq-scale-medium-20261212-18",
                                     source.parent / "rq-scale-medium-20261212-19"))
    for name, render in [("report.md", report_scale_rounds.report),
                         ("matched-costs.md", report_scale_costs.render),
                         ("order.md", report_scale_order.render)]:
        text = render(rows)
        check(text == (source / name).read_text(encoding="utf8"), name)
        with (output / name).open("x", encoding="utf8") as f:
            f.write(text)
        print("OK", name, flush=True)
    print("Verified 180 pairs and 12 outputs", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reproduce(args.source, args.output)
