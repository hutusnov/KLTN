"""Read a declared pair of complete snapshots from local Git, without checkout."""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from netpolguard.change_analyzer import load_snapshot
from netpolguard.documents import MAX_INPUT_BYTES
from netpolguard.probe_planner import build_plan
from netpolguard.tam import load_tam


def plan(repo, base, head, tam, bundle, rule="namespace-endpoints-v1"):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "--literal-pathspecs", *args], cwd=repo,
            stderr=subprocess.PIPE, timeout=15)

    def snapshot(commit, folder):
        if not re.fullmatch("[0-9a-f]{40}", commit) or git("cat-file", "-t", commit).strip() != b"commit":
            raise ValueError("Expected a full commit SHA.")
        blobs = {}
        files = []
        for i, path in enumerate((tam, bundle)):
            if not re.fullmatch(r"[\w./-]+\.(json|ya?ml)", path) or any(
                    x in ("", ".", "..") for x in path.split("/")):
                raise ValueError("Use repository-relative JSON/YAML paths.")
            entry = git("ls-tree", "-z", commit, "--", path)
            meta, _, name = entry.partition(b"\t")
            if name != path.encode() + b"\0" or not meta.startswith((b"100644 blob ", b"100755 blob ")):
                raise ValueError("Missing or non-regular input.")
            blob = blobs[path] = meta.split()[2].decode()
            if int(git("cat-file", "-s", blob)) > MAX_INPUT_BYTES:
                raise ValueError("Oversized input.")
            target = Path(folder) / (str(i) + Path(path).suffix)
            target.write_bytes(git("cat-file", "blob", blob))
            files.append(str(target))
        return load_tam(files[0]), load_snapshot(files[1:]), blobs

    with tempfile.TemporaryDirectory() as folder:
        old, before, first = snapshot(base, folder)
        new, after, last = snapshot(head, folder)
    report = build_plan(new, "change-aware", before, after, old, selection_rule=rule)
    return {"base": base, "head": head, "baseBlobs": first, "headBlobs": last,
            "mode": "offline-plan-only", "plan": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "head", "tam", "bundle"):
        parser.add_argument("--" + key, required=True)
    parser.add_argument("--repo", default=".")
    parser.add_argument("--rule", choices=["namespace-endpoints-v1", "relation-endpoints-v1"],
                        default="namespace-endpoints-v1")
    try:
        print(json.dumps(plan(**vars(parser.parse_args())), indent=2, sort_keys=True))
    except (ValueError, OSError, subprocess.SubprocessError):
        parser.error("Check local commits, input paths and snapshot formats.")
