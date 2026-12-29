"""Build the Windows offline kit from a tracked revision and version-locked wheels."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED


def locked(wheels, requirements):
    expected = {v.lower().replace("-", "_") for v in requirements.splitlines() if v.strip()}
    expected.add("netpolguard==0.1.0")
    lines = []
    for p in sorted(wheels.glob("*.whl")):
        name, version, _ = p.name.split("-", 2)
        key = name.lower() + "==" + version
        if key not in expected:
            raise ValueError("Unexpected or duplicate wheel: " + p.name)
        expected.remove(key)
        lines.append(f"{key} --hash=sha256:{sha256(p.read_bytes()).hexdigest()}")
    if expected:
        raise ValueError(f"Missing wheels: {sorted(expected)}")
    return "\n".join(lines) + "\n"


def build(dest, revision, cache):
    if sys.version_info[:2] != (3, 12) or sysconfig.get_platform() != "win-amd64":
        raise ValueError("Use CPython 3.12 Windows x64")
    commit = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options",
                                      revision+"^{commit}"], text=True).strip()
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        src = base / "source"
        wheels = base / "wheels"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(base/"snapshot.zip"), commit,
                        "src", "pyproject.toml", "requirements.lock", "LICENSE", "scripts/Install-Offline.cmd",
                        "docs/install-cli.md", "examples/tam/minimal.yaml", "examples/oam/match.json",
                        "examples/planner", "examples/changes", "examples/workspace",
                        "examples/runtime/app.yaml", "examples/runtime/controls-app.yaml",
                        "examples/runtime/controls.json", "examples/runtime/tam.yaml",
                        "examples/runtime/baseline.yaml", "infra/eks-vpc",
                        "docs/experiments/cli-parity.md", "docs/experiments/eks-vpc-cli.md"], check=True)
        with ZipFile(base/"snapshot.zip") as z:
            z.extractall(src)
        extra = ["--no-index", "--find-links", str(cache.resolve())] if cache else []
        subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "wheel", "--disable-pip-version-check",
                        "--wheel-dir", str(wheels), "--only-binary=:all:", *extra,
                        "-r", "requirements.lock", "."], cwd=src, check=True)
        pins = (src/"requirements.lock").read_text(encoding="utf8")
        lock = locked(wheels, pins)
        with ZipFile(dest, "x", compression=ZIP_DEFLATED) as z:
            for p in sorted(wheels.glob("*.whl")):
                z.write(p, "wheels/"+p.name)
            for p in sorted((src/"examples").rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(src).as_posix())
            for name in ("scripts/Install-Offline.cmd", "docs/install-cli.md", "LICENSE"):
                z.write(src/name, Path(name).name)
            for name in ("infra/eks-vpc/README.md", "infra/eks-vpc/events.yaml",
                         "docs/experiments/cli-parity.md", "docs/experiments/eks-vpc-cli.md"):
                z.write(src/name, name)
            z.writestr("netpolguard.yaml", "tam: examples/tam/minimal.yaml\n"
                       "strategy: full-matrix\noutput: reports\noam: examples/oam/match.json\n")
            z.writestr("commit.txt", commit+"\n")
            z.writestr("requirements.lock", lock)
            z.writestr("source-requirements.lock", pins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    build(args.dest, args.revision, args.cache)
