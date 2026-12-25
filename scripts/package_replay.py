"""Build an offline replay archive from the checked-out evidence."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from scripts.recalculate_thesis import FILES, calculate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/experiments"


def build(destination):
    calculate(DATA)
    with ZipFile(destination, "x", compression=ZIP_DEFLATED) as archive:
        archive.write(ROOT / "scripts/recalculate_thesis.py", "recalculate_thesis.py")
        archive.write(DATA / "recalculate-thesis.md", "README.md")
        manifest = {}
        for name in FILES:
            content = (DATA / name).read_bytes()
            manifest[name] = hashlib.sha256(content).hexdigest()
            archive.writestr("data/" + name, content)
        archive.writestr("data/sha256.json", json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    build(sys.argv[1])
