"""Replay the four paired placement experiments from the original ZIP files."""
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.paired_witness import (CASES, CONFIG, DOCS, check, paired, read,
                                    save, schedule, verify)

RUN = "50671377643"
SHA = "5712139b819bcef0355d7a61b3f76a6c67c2116d"


def replay(folder):
    pins = read(DOCS / "paired-witness-downloads.json")
    rows = {}
    for case in sorted(CASES):
        name = f"NetPolGuard-paired-witness-{case}-{RUN}-1.zip"
        archive = folder / name
        check(hashlib.sha256(archive.read_bytes()).hexdigest() == pins[name], name)
        with TemporaryDirectory() as tmp, ZipFile(archive) as data:
            data.extractall(tmp)
            root = Path(tmp) / "trial"
            run = read(root / "run.json")
            check((run["case"], run["commit"], run["config"]) == (case, SHA, CONFIG), case)
            files = paired(case)
            first = case in ("tea-target-mismatch", "shop-missing-app-policy")
            result = verify(root, files, list(schedule(files, first)))
            check(result == read(root / "verified.json"), "Replay mismatch")
            cluster = read(root / "cluster.json")
            nodes = cluster["nodes"]["items"]
            check(len(nodes) == 1, "Topology")
            ev = read(root / "open/synthetic/evidence.json")
            rows[case] = dict(run=run, attachedFirst=first,
                              kubernetes=cluster["server"]["serverVersion"]["gitVersion"],
                              cilium=cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"],
                              pods={k: len(v) for k, v in ev["originalInventory"].items()},
                              controlPods=len(ev["controlInventory"]), **result)
    return dict(actionsRun=RUN, cases=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
