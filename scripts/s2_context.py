"""Export fixed S2 inputs once preflight has finished. Run from the block directory."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile


def capture(root, dest):
    if root.name != "out" or not (root / "baseline0").is_dir():
        raise ValueError("Wait for baseline0 after preflight")
    fixed = ["before", "block", "cilium", "nodes", "schedule", "version"]
    inputs = ["app", "baseline", "control-policies", "controls", "tam"]
    paths = [root / (key + ".json") for key in fixed]
    for app in ("teastore", "online-boutique"):
        paths.append(root / (app + "-deployments.json"))
        paths.extend(root / "inputs" / app / (k + ".json") for k in inputs)
    for path in paths:
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise ValueError("Unexpected path")
        json.loads(path.read_bytes())
    with tarfile.open(dest, "x:xz") as stream:
        for path in paths:
            stream.add(path, arcname=path.relative_to(root.parent).as_posix(), recursive=False)
    return hashlib.sha256(dest.read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(capture(Path("out"), args.output))
