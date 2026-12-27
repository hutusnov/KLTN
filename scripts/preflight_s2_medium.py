"""Offline preflight for the frozen medium S2 series. Never run a cluster."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from scripts.prepare_s2 import check, read

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"
ORIGINAL = "c46342c4fdfe53c739e46f43726d0e6d3ef698717bbe8760d31a846498c90701"
LOCK = "03feb3b78d9be93ad9813774bfa8901f00ffb23d2dd15900b91975860a79ecd3"
SCHEDULE = "d1d5cf238343eb75f399e63fbbce1a300efa5d2780c27991c9c1b74c2dcf7167"


def manifest():
    data = (DOCS / "s2-source-lock.json").read_bytes().replace(b"\r\n", b"\n")
    check(hashlib.sha256(data).hexdigest() == LOCK, "Source manifest changed")
    return json.loads(data)


def build(archive):
    spec = manifest()
    raw = subprocess.check_output(["git", "archive", "--format=tar", spec["commit"],
                                   "--", *spec["files"]], cwd=DOCS.parents[1])
    with archive.open("xb") as dest, gzip.GzipFile(filename="", fileobj=dest, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=io.BytesIO(raw)) as src, tarfile.open(fileobj=gz, mode="w|") as out:
            for item in src:
                if item.isfile():
                    content = src.extractfile(item).read().replace(b"\r\n", b"\n")
                    info = tarfile.TarInfo(item.name)
                    info.size = len(content)
                    out.addfile(info, io.BytesIO(content))


def frozen(archive):
    expected = manifest()["files"]
    raw = archive.read_bytes()
    original = hashlib.sha256(raw).hexdigest() == ORIGINAL
    with TemporaryDirectory() as tmp, tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as bundle:
        root = Path(tmp)
        for member in bundle:
            if original and (member.isdir() or member.name.endswith("/desktop.ini")):
                continue
            check(member.isfile() and member.name in expected, "Unexpected archive member")
            data = bundle.extractfile(member).read()
            if original:
                data = data.replace(b"\r\n", b"\n")
            check(hashlib.sha256(data).hexdigest() == expected.pop(member.name), "Source changed")
            path = root / member.name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        check(not expected, "Incomplete source archive")
        env = dict(os.environ, PYTHONPATH=str(root / "src"), PYTHONNOUSERSITE="1")
        for command in (["scripts.run_s2_block"], ["netpolguard", "probe"]):
            subprocess.run([sys.executable, "-m", *command, "--help"], cwd=root, env=env,
                           check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, "-m", "scripts.prepare_s2", "medium", "plan"],
                       cwd=root, env=env, check=True)
        data = (root / "plan/schedule.json").read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(data).hexdigest() == SCHEDULE, "Round-one schedule changed")
        return json.loads(data)


def assignments(schedule, batches, limit):
    lookup = {}
    for b in batches:
        n, start, count = b["round"], b["offset"], b["count"]
        check(n in range(2, 6) and 0 <= start < start + count <= 18, "Invalid block")
        check(0 < b["measurementSeconds"] < b["budgetSeconds"] <= limit, "Invalid budget")
        slots = [(n, i) for i in range(start, start + count)]
        first = sum(schedule[k]["order"][0] == "full-matrix" for k in slots)
        check((first, count-first) == (b["fullFirst"], b["s2First"]), "Order changed")
        for slot in slots:
            check(slot not in lookup, "Duplicate slot")
            lookup[slot] = start
    check(lookup.keys() == schedule.keys(), "Missing slot")
    return lookup


def remaining(plan, budget):
    schedule = {(r["round"], r["index"]): r for r in plan["schedule"] if r["round"] > 1}
    check(len(plan["schedule"]) == 90 and len(schedule) == 72, "Unexpected schedule")
    short = assignments(schedule, budget["fourHours"], 14400)
    long = assignments(schedule, budget["eightHours"], 28800)
    for (n, i), row in sorted(schedule.items()):
        case = plan["cases"][row["key"]]
        yield dict(round=n, index=i, case=row["key"], first=row["order"][0], second=row["order"][1],
                   selected=" ".join(case["selected"][case["app"]]),
                   fullAttempts=case["plannedAttempts"]["full-matrix"],
                   s2Attempts=case["plannedAttempts"]["change-aware"],
                   offset4h=short[n, i], offset8h=long[n, i])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--build", action="store_true", help="Rebuild source archive from pinned Git objects")
    args = parser.parse_args()
    if args.build:
        build(args.archive)
    rows = list(remaining(frozen(args.archive), read(DOCS / "s2-medium-schedule.json")))
    with args.output.open("x", encoding="utf8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
