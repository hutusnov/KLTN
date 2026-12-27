from pathlib import Path
import hashlib
import sys
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

from scripts.package_thesis_demo import package, ROOT


def build(reference, model, wheels, folder):
    paths = sorted(wheels.glob("*.whl"))
    locks = (ROOT / "requirements.lock").read_text().splitlines()
    pins = {s.lower().replace("-", "_") for s in locks}
    hashes = {}
    for wheel in paths:
        name, version, *_ = wheel.name.split("-")
        key = name.lower() + "==" + version
        if key not in pins or key in hashes:
            raise ValueError(wheel.name)
        hashes[key] = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if set(hashes) != pins:
        raise ValueError("Missing wheels")
    package(reference, model, folder, None, None, None)
    (folder / "wheels").mkdir()
    for wheel in paths:
        shutil.copyfile(wheel, folder / "wheels" / wheel.name)
    (folder / "requirements.lock").write_text("".join(
        f"{k} --hash=sha256:{v}\n" for k, v in hashes.items()), encoding="ascii")
    shutil.copyfile(ROOT / "scripts/Install-Demo.cmd", folder / "Install-Demo.cmd")
    shutil.copyfile(ROOT / "docs/demo-thesis.md", folder / "README.md")
    with ZipFile(folder.with_suffix(".zip"), "x", ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(folder))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
