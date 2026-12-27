"""Build the standalone replay without including raw archives in Git."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PIN = "2601346ea98e9d0719b70a4248edc6f3646d37ddeb39558af01d5eff2ebeccc7"


def package(archive, out):
    if sha256(archive.read_bytes()).hexdigest() != PIN:
        raise ValueError("Unexpected E3 archive")
    out.mkdir(parents=True)
    heading = "## Trình diễn cổng kiểm thử trong một phút"
    text = (ROOT / "docs/demo-thesis.md").read_text(encoding="utf8").split(heading, 1)[1]
    (out / "README.md").write_text(heading + text.split("\n## ", 1)[0], encoding="utf8")
    paths = ["requirements.lock", "examples/runtime/tam.yaml", "docs/experiments/e3-series.json",
             "scripts/demo_e3.py", "scripts/pr_gate.py", "scripts/render_ci_summary.py",
             "scripts/run_s2_lab.py"]
    for name in paths:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, out / name)
    for path in (ROOT / "src/netpolguard").rglob("*"):
        if path.suffix in (".py", ".json") and path.is_file():
            dest = out / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
    (out / "scripts/__init__.py").touch()
    shutil.copyfile(ROOT / "scripts/Demo-E3.cmd", out / "Demo-E3.cmd")
    data = json.loads((out / "docs/experiments/e3-series.json").read_bytes())
    (out / "data").mkdir()
    with ZipFile(archive) as z:
        for i in data["trials"]:
            z.extract(f"NetPolGuard-regression-{i}-{data['run']}-1.zip", out / "data")


if __name__ == "__main__":
    package(Path(sys.argv[1]), Path(sys.argv[2]))
