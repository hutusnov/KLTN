"""Replay two archived price-wide trials, verifying both inputs and observed drift."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

from scripts.ticket_order import audit, check, compare, read, save
from scripts.run_ticket_slice import inputs

COMMIT = "9a278afa575ce8e0895d0aefabac309e6aa3ca3d"
HASHES = {"reference": "b374c26287bc07a1e78991da184787c192f7baae8c1900e44b8e71545ff9b7c3",
          "selected": "c085822d1e92f43e27fd56e9386d93094023aa370f27a06a0e2bd834c8dc6feb"}


def replay(parent, archive):
    rows = []
    for order, digest in HASHES.items():
        name = f"ticket-price-wide-{order}-50645625007-1"
        path = archive / f"NetPolGuard-TrainTicket-verified-{name}.zip"
        check(sha256(path.read_bytes()).hexdigest() == digest, name)
        root = parent / name / "trial"
        with ZipFile(path) as bundle:
            archived = {k for k in bundle.namelist() if k.startswith("trial/") and not k.endswith("/")}
            actual = {f.relative_to(root.parent).as_posix() for f in root.rglob("*") if f.is_file()}
            check(archived == actual and all(bundle.read(k) == (root.parent / k).read_bytes()
                                             for k in archived), "Extraction mismatch")
        for key, obj in inputs("price-wide").items():
            check(read(root / (key + ".json")) == obj, key)
        row = audit(root, "price-wide")
        check(row["commit"] == COMMIT and row["first"] == order, order)
        rows.append(row)
    return dict(run=50645625007, sha256=HASHES, comparison=compare(*rows), trials=rows)


if __name__ == "__main__":
    parent, archive, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Choose a new output")
    save(output, replay(parent, archive))
