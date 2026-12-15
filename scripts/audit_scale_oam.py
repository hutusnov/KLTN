"""Recompute observed drift from the pinned TCP experiment's individual attempts."""
import argparse
import json
import tarfile
from collections import defaultdict
from pathlib import Path

from scripts.audit_scale_method import verify_block
from scripts.score_single_node import check, read

CHECKS = {"workloadsReady", "policySettled", "controlsHealthy", "listenerVerified"}


def derive(tam, oam, selected):
    rel = {r["id"]: r for r in tam["relations"]}
    plan = {p["id"]: p for p in oam["plan"]}
    attempts = {a["probeId"]: a for a in oam["attempts"]}
    check(len(rel) == len(tam["relations"]), "Duplicate relation")
    check(len(plan) == len(oam["plan"]) == len(oam["attempts"])
          and plan.keys() == attempts.keys(), "Probe ID mismatch")
    outcomes = defaultdict(list)
    for pid, p in plan.items():
        r, a = rel[p["relationId"]], attempts[pid]
        check(p["port"] == r["port"] and p["protocol"] == r["protocol"] == "TCP", pid)
        check(a["number"] == 1 and all(a["checks"].get(k) is True for k in CHECKS), pid)
        check(a["outcome"] in ("connected", "timeout") and a["reason"] == a["outcome"], pid)
        outcomes[r["id"]].append(a["outcome"])
    check(set(outcomes) == (set(rel) if selected else set()), "Selection mismatch")
    for rid, r in rel.items():
        observed = outcomes[rid]
        check(len(set(observed)) <= 1, f"Mixed replica results {rid}")
        check(r["expected"] in ("allow", "deny"), rid)
        label = "untested"
        if observed:
            allowed = observed[0] == "connected"
            if allowed == (r["expected"] == "allow"):
                label = "match"
            else:
                label = "over-permission" if allowed else "under-permission"
        yield rid, label, len(observed)


def audit(folder):
    counts = defaultdict(int)
    last = None
    for row in read(folder / "pairs.json"):
        block = folder.parent / row["block"]
        if last != block:
            verify_block(block)
            with tarfile.open(block / "input.tgz") as t:
                apps = ("teastore", "online-boutique")
                tams = {a: json.load(t.extractfile(a+"/tam.json")) for a in apps}
                labels = {(a, c["id"]): c["expected"]["labels"] for a in apps
                          for c in json.load(t.extractfile(a+"/cases.json"))}
            last = block
        for strategy, method in [("full-matrix", "full"), ("change-aware", "change"), ("restored", None)]:
            totals = defaultdict(int)
            for app in apps:
                d = block / "out" / f"case{row['index']:02}" / strategy / app
                tam = tams[app]
                check(tam == read(d / "tam.json"), d)
                report = read(d / "report.json")["relations"]
                reported = {r["relationId"]: r["classification"] for r in report}
                check(len(reported) == len(report) == len(tam["relations"]), d)
                affected = row["application"] == app
                oam = read(d / "oam.json")
                check(oam["strategy"] == ("full-matrix" if not method else strategy), d)
                for rid, seen, n in derive(tam, oam, method != "change" or affected):
                    check(reported[rid] == seen, (d, rid, seen))
                    target = labels[app, row["case"]][rid] if affected and method else "match"
                    counts[strategy + "/" + seen] += 1
                    totals["attempts"] += n
                    if seen == "untested":
                        totals["untested"] += 1
                        totals["fn"] += int(target != "match")
                    elif seen == "match":
                        totals["tn" if target == "match" else "fn"] += 1
                    else:
                        totals["fp" if target == "match" else "tp"] += 1
                        totals["wrongDirection"] += int(target not in ("match", seen))
            if method:
                for k in ("attempts", "tp", "fp", "tn", "fn", "wrongDirection", "untested"):
                    check(totals[k] == row[method][k], (d, k))
            else:
                check(totals["tn"] == 48, d)
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    folder = parser.parse_args().snapshot
    counts = audit(folder)
    with (folder/"oam-audit.json").open("x") as f:
        json.dump(counts, f, indent=2)
    print(counts)
