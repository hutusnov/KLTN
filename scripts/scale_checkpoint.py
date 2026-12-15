"""Derive a resume position only from verified local archives and restored pairs."""

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

from scripts.audit_scale_baseline import audit
from scripts.score_single_node import check, read, score
from scripts.summarize_scaled_pairs import aggregate


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_archive(directory, name):
    archive = directory / name / "data.tar.xz"
    digest = sha(archive)
    check(
        digest == (archive.parent / "sha.txt").read_text(encoding="utf-8-sig").strip(),
        archive,
    )
    files = set()
    with tarfile.open(archive) as tar:
        for member in tar:
            if member.isdir():
                continue
            target = (directory / member.name).resolve()
            check(
                member.isfile()
                and target.is_relative_to(directory.resolve())
                and member.name not in files,
                member.name,
            )
            check(target.read_bytes() == tar.extractfile(member).read(), target)
            files.add(member.name)
    return digest, files


def checkpoint(directories):
    entries = []
    archive_index = {}
    sources = set()
    profiles = set()
    for d in directories:
        meta = read(d / "run.json")
        check(sha(d / "run.sh") == meta["scriptSha256"], d)
        content = (d / "run.sh").read_text()
        check(
            content == meta["command"]
            and (d / "block.py").read_text().strip()
            == content.split("<<'EOS'\n", 1)[1].split("\nEOS\n", 1)[0].strip(),
            d,
        )
        config = read(d / "out/profile.json")
        profile = config["profile"]
        profiles.add(profile)
        check(
            profile == meta["profile"] and meta["host"] == read(d / "ssm.json")["host"],
            d,
        )
        sources.add((meta["inputSha256"], sha(d / "block.py")))
        check(audit(d)["baselineMeasurementsComplete"], d)
        rows = score(d, partial=True)
        files = set()
        index = {}
        for name in ["baseline0", "baseline12"] + [
            f"case{i:02}" for i in range(config["offset"], config["offset"] + len(rows))
        ]:
            digest, paths = verify_archive(d, name)
            check(not files.intersection(paths), name)
            files.update(paths)
            index[name] = digest
        for name in ["base", "base1", "base2"] + [
            f"case{i:02}" for i in range(config["offset"], config["offset"] + len(rows))
        ]:
            folder = d / "out" / name
            for f in folder.rglob("*"):
                if f.is_file():
                    check(f.relative_to(d).as_posix() in files, f)
        check(
            {"out/profile.json", "out/schedule.json", "block.py", "out/inventory.json"}
            <= files,
            d,
        )
        archive_index[d.name] = index
        for i, row in enumerate(rows, config["offset"]):
            entries.append({**row, "profile": profile, "index": i})
    check(len(sources) == len(profiles) == 1, "Incompatible inputs")
    aggregate(entries)
    cells = {(x["round"], x["index"]) for x in entries}
    pending = [(r, i) for r in range(1, 6) for i in range(18) if (r, i) not in cells]
    next_block = None
    if pending:
        rep, start = pending[0]
        stop = next((i for i in range(start, 18) if (rep, i) in cells), 18)
        next_block = {"round": rep, "offset": start, "count": stop - start}
    return {
        "profile": profile,
        "verifiedPairs": len(cells),
        "scheduledPairs": 90,
        "pendingLocalVerification": pending,
        "nextUnverifiedBlock": next_block,
        "requiresRemoteStateCheck": True,
        "archives": archive_index,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("directories", nargs="+", type=Path)
    args = parser.parse_args()
    result = checkpoint(args.directories)
    with args.output.open("x") as f:
        json.dump(result, f, indent=2)
    print(result["verifiedPairs"], result["nextUnverifiedBlock"])
