"""Recompute the four scoped-witness results from pinned Actions downloads."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile

from scripts.witness_trial import CASES, CONFIG, DOCS, audit, check, read, save, setup, steps

COMMIT = "be168626162f3b05d98fb955f0ffb618cebba82c"
RUN = "50667082945"


def verify(root, case):
    run = read(root / "run.json")
    check((run["case"], run["commit"], run["config"]) == (case, COMMIT, CONFIG), "Run identity")
    files = setup(case)
    check(read(root / "sequence.json") == json.loads(json.dumps(list(steps(files)))), "Sequence")
    result = audit(root, case, files)
    check(result == read(root / "verified.json"), "Replay differs")
    cluster = read(root / "cluster.json")
    ev = read(root / "baseline/synthetic/evidence.json")
    pods = {name: len(group) for name, group in ev["originalInventory"].items()}
    policy = read(DOCS / "rq1-witness-sensitivity.json")["cases"]["/".join(CASES[case])]
    result.update(nodes=len(cluster["nodes"]["items"]),
                  kubernetes=cluster["server"]["serverVersion"]["gitVersion"],
                  cilium=cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"],
                  baselinePods=pods, controlPods=len(ev["controlInventory"]),
                  standalonePrediction=policy["withWitness"],
                  relations=len(files["tam"]["relations"]), selected=files["plan"]["selected"])
    return result


def replay(folder):
    output = {"run": RUN, "completed": {}, "interrupted": {}}
    pins = read(DOCS / "rq1-witness-downloads.json")
    for name, digest in pins.items():
        path = folder / name
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, name)
        with tempfile.TemporaryDirectory() as temp:
            with zipfile.ZipFile(path) as archive:
                archive.extractall(temp)
            root = Path(temp) / "trial"
            run = read(root / "run.json")
            case = run["case"]
            check(case in CASES and run["commit"] == COMMIT and
                  name.startswith(f"NetPolGuard-witness-{case}-{RUN}-"), "Wrong archive")
            if not (root / "verified.json").exists():
                base = root / "open/synthetic"
                ev = read(base / "evidence.json")
                report = read(base / "report.json")
                check(report["status"] == "inconclusive" and report["summary"]["attemptCount"] == 0
                      and ev["status"] == "failed", "Inspect interruption")
                output["interrupted"][name] = dict(error=ev["error"], summary=report["summary"])
                continue
            check(case not in output["completed"], "Duplicate case")
            output["completed"][case] = dict(archive=name, **verify(root, case))
    check(set(output["completed"]) == set(CASES), "Missing cases")
    return output


if __name__ == "__main__":
    destination = Path(sys.argv[2])
    check(not destination.exists(), "Use a fresh output path")
    save(destination, replay(Path(sys.argv[1])))
