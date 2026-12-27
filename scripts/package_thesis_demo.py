"""Package an offline replay from two local evidence directories. No raw data in Git."""
import argparse
import shutil
from pathlib import Path

from scripts.demo_thesis import ROOT, CASES, measured


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def package_ec2(source, out):
    import json
    from scripts.demo_thesis import demo_pair, ec2_case
    from scripts.replay_s2_ec2 import ROOT as evidence, records, replay, APPS, read

    row = demo_pair()
    hashes = {"small": read(evidence / "small-archives.json")["archives"]}
    result = replay(row, source, hashes)
    archive = result["archive"]
    raw = records(source / row["block"] / archive / "data.tar.xz", f"out/{archive}/")
    data = {"replay": result, "apps": {}}
    for app in APPS:
        data["apps"][app] = {name: raw[f"full-matrix/{app}/{name}.json"] for name in ("tam", "oam")}
    path = out / "data" / "ec2.json"
    with path.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False)
    ec2_case(path)


def verify_followup(folders):
    import tempfile
    from scripts.demo_thesis import DOCS
    from scripts.publish_s2_r23 import publish
    from scripts.summarize_s2 import collect, prepare, check, read

    result = collect(prepare("small"), folders, interrupted=[folders[1]])
    saved = DOCS / "s2-small-r23"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "published"
        publish(result, folder)
        check(read(folder / "summary.json") == read(saved / "summary.json"), "S2 follow-up summary")
        for n in (2, 3):
            name = f"pairs-r{n}.csv"
            check((folder / name).read_text() == (saved / name).read_text(), name)


def package_s2(source, out):
    import json
    from scripts.demo_thesis import s2_case, DOCS
    from scripts.summarize_s2 import collect, prepare, read, verify_round, FULL, S2

    result = collect(prepare("small"), [source])
    rows = verify_round(result, DOCS / "s2-small-r1")
    data = {"rows": rows}
    for strategy in (FULL, S2):
        data[strategy] = {app: {k: read(source / "case00" / strategy / app / (k + ".json"))
                                for k in ("tam", "oam")} for app in ("teastore", "online-boutique")}
    path = out / "data/s2.json"
    path.write_text(json.dumps(data), encoding="utf8")
    s2_case(path)


def package_protocol(s2, replay, out):
    import json
    from scripts.demo_thesis import protocol_example
    dest = out / "data/protocol"
    dest.mkdir(parents=True)
    for key in ("tam", "oam"):
        copy(s2 / f"case03/full-matrix/teastore/{key}.json", dest / f"{key}.json")
    docs = json.loads((s2 / "case03/after.json").read_bytes())
    policy, = [p for p in docs if p["kind"] == "NetworkPolicy"
               and p["metadata"]["name"] == "app-teastore-auth"
               and p["metadata"]["namespace"] == "kltn-s4-teastore"]
    (dest / "policy.json").write_text(json.dumps(policy, indent=2), encoding="utf8")
    snapshots = {}
    for stage in ("baseline", "before", "after"):
        path = replay / stage if stage == "baseline" else replay / "case03" / stage
        rows = json.loads((path / "connections.json").read_bytes())
        snapshots[stage], = [r for r in rows if r["src"] == "kltn-s4-teastore/teastore-webui[Deployment]"
                             and r["dst"] == "kltn-s4-teastore/teastore-auth[Deployment]"]
    (dest / "connections.json").write_text(json.dumps(snapshots, indent=2), encoding="utf8")
    copy(ROOT / "docs/experiments/rq3-rule-replay.json", out / "docs/experiments/rq3-rule-replay.json")
    protocol_example(dest)


def package(reference, model, out, ec2=None, s2=None, shared=None):
    if s2 and not ec2:
        raise ValueError("--s2 requires --ec2")
    out.mkdir()
    for name, src, method in (("rule", reference, "rule-based"), ("model", model, "model-import")):
        for case in CASES:
            folder = case + "-verified"
            measured(src / folder, case, method)
            for f in ("tam.json", "proposal.json", "before/oam.json", "after/oam.json"):
                copy(src / folder / f, out / "data" / name / folder / f)
    if shared:
        from scripts.demo_thesis import rollback_case
        for app in ("teastore", "online-boutique"):
            dest = out / "data/rollback" / app
            for f in ("tam.json", "proposal.json", "before/oam.json", "after/oam.json", "restored/oam.json"):
                copy(shared / app / "verified" / f, dest / f)
            rollback_case(dest, app)
        copy(ROOT / "scripts/Demo-RQ3.cmd", out / "Demo-RQ3.cmd")
    if ec2 is not None:
        from scripts.demo_rq1 import package as package_rq1
        package_rq1(ec2, out / "data/rq1.json")
        copy(ROOT / 'scripts/Demo-RQ1.cmd', out / 'Demo-RQ1.cmd')
        for script in ("demo_rq1.py", "replay_rq1_ec2.py"):
            copy(ROOT / "scripts" / script, out / "scripts" / script)
        package_ec2(ec2, out)
        copy(ROOT / 'scripts/Demo-RQ2.cmd', out / 'Demo-RQ2.cmd')
    if s2:
        package_s2(s2, out)
    from scripts.recalculate_thesis import FILES
    for name in FILES:
        copy(ROOT / "docs/experiments" / name, out / "docs/experiments" / name)
    copy(ROOT / "scripts/rq3_stage_audit.py", out / "scripts/rq3_stage_audit.py")
    for name in ("coder-transfer", "gemini-pins", "gemini-verified", "ledger-outcomes",
                 "ledger-retrieval", "ledger-retrieval-wsl", "ledger-rule-51629531285",
                 "ledger-rule-static", "relay-local", "relay-verified", "large-progress"):
        relative = Path("docs/experiments") / (name + ".json")
        copy(ROOT / relative, out / relative)
    copy(ROOT / "scripts/recalculate_thesis.py", out / "scripts/recalculate_thesis.py")
    for f in ("docs/experiments/npguard-comparison.json",
              "docs/experiments/s2-medium-fragments.json", "docs/experiments/s2-medium-06-09.json",
              "docs/experiments/s2-direction-counts.json", "docs/experiments/s2-medium-stages.csv",
              "docs/experiments/s2-medium-10-13.json", "docs/experiments/s2-medium-14-17.json",
              "docs/experiments/s2-small-r45/pairs-r4.csv", "docs/experiments/s2-small-r45/pairs-r5.csv",
              "docs/experiments/s2-small-r45/summary-r4.json", "docs/experiments/s2-small-r45/summary-r5.json",
              "docs/experiments/s2-coverage.json", "docs/experiments/s2-labels.json",
              "docs/experiments/s2-small-r23/pairs-r2.csv", "docs/experiments/s2-small-r23/pairs-r3.csv",
              "docs/experiments/s2-small-r1/pairs.csv", "scripts/demo_thesis.py", "scripts/rq2_synthetic.py", "scripts/score_single_node.py",
              "docs/experiments/ec2-180/pairs.csv", "docs/experiments/rq3-history.json",
              "docs/demo-thesis.md", "scripts/Demo.cmd"):
        copy(ROOT / f, out / ("Demo.cmd" if f.endswith(".cmd") else f))
    for module in ("tam", "oam", "diff", "change_analyzer", "probe_planner", "mutations", "remediation"):
        for f in (ROOT / "src/netpolguard" / module).glob("*"):
            if f.name != "__main__.py" and f.suffix in (".py", ".json"):
                copy(f, out / f.relative_to(ROOT))
    for name in ("__init__.py", "documents.py"):
        copy(ROOT / "src/netpolguard" / name, out / "src/netpolguard" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference", "model", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--ec2", type=Path)
    parser.add_argument("--s2", type=Path)
    parser.add_argument("--verify-s2-followup", nargs=3, type=Path, metavar=("R2", "R3A", "R3B"))
    parser.add_argument("--shared", type=Path)
    parser.add_argument("--rule-replay", type=Path)
    args = parser.parse_args()
    if args.rule_replay and not (args.s2 and args.shared):
        parser.error("--rule-replay requires --s2 and --shared")
    if args.verify_s2_followup:
        verify_followup(args.verify_s2_followup)
    package(args.reference, args.model, args.output, args.ec2, args.s2, args.shared)
    if args.rule_replay:
        package_protocol(args.s2, args.rule_replay, args.output)
