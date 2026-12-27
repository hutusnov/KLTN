"""Rebuild the reduced study from pinned archives, without a cluster or cloud access."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.large_matched import DOCS, block_plan, check, matched_blocks


def unpack(path, expected, dest):
    check(sha256(path.read_bytes()).hexdigest() == expected, "Archive digest")
    dest.mkdir()
    with ZipFile(path) as package:
        check(package.testzip() is None, "ZIP integrity")
        for script in ("memory.sh", "prepare.sh"):
            if script in package.namelist():
                (dest / script).write_bytes(package.read(script))
        for name in package.namelist():
            if not name.endswith("/data.tar.xz"):
                continue
            raw = package.read(name)
            digest = package.read(name.replace("data.tar.xz", "sha256")).decode().strip()
            check(sha256(raw).hexdigest() == digest, "Block digest")
            if name.split("/")[1] in {"excluded", "excluded2", "interrupted"}:
                continue
            with tarfile.open(fileobj=BytesIO(raw), mode="r:xz") as archive:
                for member in archive:
                    if member.isdir():
                        continue
                    file = dest / member.name
                    check(member.isfile() and file.resolve().is_relative_to(dest.resolve()), "Unsafe path")
                    if member.name != "run.log" and not member.name.startswith(("initial/", "out/")):
                        continue
                    file.parent.mkdir(parents=True, exist_ok=True)
                    with file.open("xb") as stream:
                        stream.write(archive.extractfile(member).read())
    check(json.loads((dest / "initial/passed.json").read_bytes())["verified"] is True, "Open network")
    return dest / "out"


def replay(source, temp):
    manifest = json.loads((DOCS / "large-archives.json").read_bytes())
    blocks = manifest["batches"]
    check([x["batch"] for x in blocks] == list("ABCDEF"), "Batch order")
    roots = [unpack(source / manifest["first"]["archive"], manifest["first"]["sha256"],
                    temp / "large25-r1")]
    for item in blocks:
        roots.append(unpack(source / item["archive"], item["sha256"],
                            temp / ("reduced25-" + item["batch"].lower())))
    data = matched_blocks(block_plan("large"), roots)
    check(data["reducedComplete"] and not data["originalComplete"] and
          data["measured"] == 12 and not data["missing"], "Schedule")
    check(data == json.loads((DOCS / "large-progress.json").read_bytes()), "Published results")
    return data


if __name__ == "__main__":
    with TemporaryDirectory(dir=Path(sys.argv[1]).resolve()) as folder:
        print(replay(Path(sys.argv[1]), Path(folder))["measured"], "pairs verified")
