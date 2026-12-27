"""Replay the layout study from the original GitHub Actions artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.prepare_s2 import read, check
from scripts.replay_synthetic_lab import replay, generate


def collect(directory, manifest):
    expected = {(layout, name) for layout in ("single", "split")
                for name, _ in generate(layout == "split")}
    keys = [(entry["layout"], entry["case"]) for entry in manifest]
    check(len(set(keys)) == len(keys), "Duplicate scenario")
    results = []
    for entry in manifest:
        layout, case = entry["layout"], entry["case"]
        check((layout, case) in expected, "Duplicate or unknown scenario")
        expected.remove((layout, case))
        archive = directory / entry["archive"]
        check(archive.resolve().parent == directory.resolve(), "Unexpected archive path")
        check(hashlib.sha256(archive.read_bytes()).hexdigest() == entry["sha256"], "Archive digest")
        with TemporaryDirectory() as scratch, ZipFile(archive) as z:
            root = Path(scratch) / "trial"
            names = [name for name in z.namelist() if name.startswith("trial/")]
            check(len(names) == len(set(names)) and all(
                (Path(scratch) / name).resolve().is_relative_to(root.resolve()) for name in names
            ), "Invalid evidence paths")
            z.extractall(scratch, names)
            run = read(root / "run.json")
            cluster = read(root / "cluster.json")
            check(run["commit"] == entry["commit"], "Commit mismatch")
            check(cluster["server"]["serverVersion"]["gitVersion"] == "v1.33.0"
                  and len(cluster["nodes"]["items"]) == 1
                  and ":v1.18.3@" in cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"],
                  "Unexpected cluster")
            result = replay(root, layout, case)
            report = read(root / "selected/synthetic/report.json")
            results.append(dict(layout=layout, case=case, comparison=result,
                                fallback=read(root / "plan.json")["fallbackReason"],
                                status=report["runtimeStatus"], exitCode=report["exitCode"],
                                seconds={s: read(root / s / "synthetic.time.json")["elapsed"]
                                         for s in ("open", "baseline", "reference", "selected", "restore")}))
    check(not expected, "Missing scenarios")
    return sorted(results, key=lambda r: (r["case"], r["layout"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = collect(args.directory, read(args.manifest))
    with args.output.open("x", encoding="utf8") as stream:
        stream.write(json.dumps(rows, indent=2) + "\n")
