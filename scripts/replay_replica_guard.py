"""Compare two pinned one-source trials without pooling their observations."""
import hashlib
from pathlib import Path
import sys
import tempfile
import zipfile

from scripts.replay_multinode_archives import DOCS, audit, check, inspect, read, save

OLD = "NetPolGuard-Multinode-placement-50638240547-1.zip"
NEW = "NetPolGuard-Multinode-placement-50649908936-1.zip"


def replay(folder):
    records = {OLD: read(DOCS / "multinode-archives.json")[OLD],
               NEW: dict(commit="c8af5cb7d024c8846686154cc1bd934a18e33446",
                         sha256="5d7ca9d21d19dc29787e694bbf8ed71b3d3e4e0f78348ec34688f44ef55cba25")}
    seen, results = set(), []
    for name, record in records.items():
        path = folder / name
        check(hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"], name)
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as archive:
            archive.extractall(tmp)
            root = Path(tmp)
            trial = root / "trial"
            check(read(trial / "run.json")["commit"] == record["commit"], "Wrong commit")
            replayed = audit(trial / "inputs", trial)
            check(replayed["allMatched"] and replayed == read(root / "replay.json")
                  == read(trial / "summary.json"), "Replay mismatch")
            inputs = {k: hashlib.sha256(archive.read(k)).hexdigest() for k in archive.namelist()
                      if k.startswith("trial/inputs/")}
            rows = {}
            pods = 0
            for stage, row in replayed["stages"]["one-source"].items():
                for key, data in [(stage, row), (stage + "-guard", row.get("s2"))]:
                    if data is None:
                        continue
                    pods += sum(inspect(trial / "one-source" / key, seen).values())
                    rows[key] = {k: v for k, v in data.items() if k not in ("run", "startedAt", "s2")}
            check(len(rows) == 7 and pods == 28, "Unexpected trial size")
            results.append(dict(inputs=inputs, stages=rows, probePods=pods))
    check(len(seen) == 14 and results[0] == results[1], "Outcomes or inputs differ")
    return dict(archives=records, perTrial=results[0])


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
