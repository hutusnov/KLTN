"""Verify and extract one archived S2 block for offline recomputation."""
import argparse
import hashlib
import io
from pathlib import Path
import tarfile
import zipfile


def extract(source, manifest, dest):
    files = {name: sha for sha, name in (line.split("  ", 1) for line in manifest.read_text().splitlines())}
    with zipfile.ZipFile(source) as z:
        if len(z.namelist()) != len(files) + 1 or set(z.namelist()) != set(files) | {"SHA256SUMS"}:
            raise ValueError("Unexpected members")
        dest.mkdir()
        for name, sha in files.items():
            raw = z.read(name)
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError(name)
            if not name.startswith("archives/"):
                continue
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as t:
                for entry in t:
                    if entry.isdir():
                        continue
                    path = dest / entry.name
                    if not entry.isfile() or not path.resolve().is_relative_to(dest.resolve()):
                        raise ValueError(entry.name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as f:
                        f.write(t.extractfile(entry).read())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "manifest", "dest"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    extract(args.source, args.manifest, args.dest)
