"""Independently replay full observations, policy snapshots and rollback from each trial."""
from pathlib import Path
import sys

from scripts.run_ticket_rule import CASES, CONFIG, check, inputs, prepare_patch, read, same_inventory, save, steps, yaml
from scripts.audit_s2_pair import measure


def audit(root, case):
    run = read(root / "run.json")
    check(run["case"] == case and run["config"] == CONFIG, case)
    cluster = read(root / "cluster.json")
    version = cluster["server"]["serverVersion"]["gitVersion"]
    image = cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"]
    check(version == "v1.33.0" and len(cluster["nodes"]["items"]) == 1 and ":v1.18.3@" in image, image)
    files = inputs(case)
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    seq = list(steps(files))
    proposal = prepare_patch(files, root, case)
    check(proposal == read(root / "proposal.json"), "Replayed proposal differs")
    check(yaml.safe_load((root / "candidate.yaml").read_text(encoding="utf8")) == proposal["after"], "YAML")
    stages = {}
    last, previous = 0, None
    for stage, i in (("open", 0), ("baseline", 1), ("reference", 2), ("patch", 2), ("rollback", 2), ("restore", 4)):
        folder = root / stage
        step = seq[i]
        snapshot = "patched" if stage == "patch" else step["snapshot"]
        labels, n, inv = measure(folder / "synthetic", files[step["tam"]], step["plan"], files[snapshot]["items"])
        fault = stage in ("reference", "rollback")
        expected = files["static_labels"] if fault else dict.fromkeys(files["static_labels"], "match")
        check(labels == expected and n == len(expected), stage)
        check(inv["controlConfig"] == files["controls"], stage)
        if previous is not None:
            check(same_inventory(previous, inv), "Pod or namespace changed")
        previous = inv
        ev = read(folder / "synthetic/evidence.json")
        check(len(ev["cleanup"]) == ev["safetyBudget"]["probePods"] > 0 and
              all(x["deleted"] for x in ev["cleanup"]), "Probe cleanup")
        log = read(folder / "synthetic.time.json")
        check(last <= log["start"] < log["end"] and log["exit"] == int(fault), stage)
        last = log["end"]
        stages[stage] = dict(attempts=n, exitCode=log["exit"], seconds=log["elapsed"],
                             drift={k: v for k, v in labels.items() if v != "match"})
    return dict(**run, kubernetes=version, cilium=image, stages=stages, method=proposal["method"],
                patchSha256=proposal["afterSha256"], oamSha256=proposal["oamSha256"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--single"]:
        case, folder, output = sys.argv[2:]
        check(case in (*CASES, "price-wide"), case)
        row = audit(Path(folder), case)
        save(Path(output), dict(modelExecuted=False, cases=[row]))
        sys.exit(0)
    *folders, out = map(Path, sys.argv[1:])
    rows = [audit(folder, case) for case, folder in zip(CASES, folders, strict=True)]
    check(len({r["commit"] for r in rows}) == 1, "Mixed commits")
    save(out, dict(modelExecuted=False, cases=rows))
