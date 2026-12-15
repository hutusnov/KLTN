"""Retrieve completed experiment logs over an intermittent kubectl exec connection."""
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path
from target import verified_client
from verify_archive import verify

root, job = Path(sys.argv[1]), sys.argv[2]
if not re.fullmatch(r"(teastore|online-boutique)-[0-9]+", job):
    raise ValueError("Unexpected job")
client = verified_client(root)
archive = job + ".tgz"

def remote(*args):
    return subprocess.check_output(client.prefix + ["exec", "-n", "measure-"+root.name,
        "runner", "--", *args], timeout=50)

remote("sh", "-ec", f"test -f {job}/artifact-hashes.json; test -f {archive} || (tar czf {archive}.tmp {job} {job}.log && mv {archive}.tmp {archive})")
digest = remote("sha256sum", archive).decode().split()[0]
size = int(remote("stat", "-c", "%s", archive))
parts = root / (job+"-parts-"+digest)
parts.mkdir(exist_ok=True)
size_per_part = 524288
chunks = []
for i, start in enumerate(range(0, size, size_per_part)):
    path = parts / str(i)
    if not path.exists():
        data = remote("dd", "if="+archive, "bs="+str(size_per_part), "skip="+str(i), "count=1")
        if len(data) != min(size-start, size_per_part):
            raise ValueError("Incomplete segment")
        with path.open("xb") as f:
            f.write(data)
    chunks.append(path.read_bytes())
data = b"".join(chunks)
if hashlib.sha256(data).hexdigest() != digest:
    raise ValueError("Transfer mismatch")
with (root/archive).open("xb") as f:
    f.write(data)
with (root/(job+".sha256")).open("x") as f:
    f.write(digest)
verify(root/archive)
