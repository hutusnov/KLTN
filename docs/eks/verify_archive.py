"""Verify the private copy of a completed lab run and print non-sensitive counts."""
import hashlib
import json
import sys
import tarfile
from pathlib import Path


def verify(archive):
    job = archive.stem
    expected = archive.with_suffix(".sha256").read_text().strip().lower()
    if hashlib.file_digest(archive.open("rb"), "sha256").hexdigest() != expected:
        raise ValueError("Archive digest mismatch")
    with tarfile.open(archive) as tar:
        files = [member.name for member in tar if member.isfile()]
        if len(files) != len(set(files)):
            raise ValueError("Duplicate paths")
        manifest = json.load(tar.extractfile(job + "/artifact-hashes.json"))
        paths = {job + "/" + key for key in manifest}
        if set(files) != paths | {job + "/artifact-hashes.json", job + ".log"}:
            raise ValueError("Unexpected file list")
        for key, digest in manifest.items():
            with tar.extractfile(job + "/" + key) as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError(key)
        summary = json.load(tar.extractfile(job + "/summary/summary.json"))
        print(job, len(manifest), "verified", summary["status"], summary["cleanup"])
        for case in summary["cases"]:
            print(case["id"], case["passed"], case.get("mutation", {}).get("classifications"))
    return summary


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
