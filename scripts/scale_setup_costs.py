"""Separate setup and baseline wall time for blocks with accepted S1 pairs."""
import csv
import json
import math
import sys
import tarfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from scripts.audit_scale_method import verify_block
from scripts.replay_s2_ec2 import APPS, ROOT, match_archive
from scripts.score_single_node import check, read


def positive(value):
    check(type(value) in (int, float) and math.isfinite(value) and value > 0, "Invalid duration")
    return value


def baseline(get, prefix):
    check(get(prefix + "/codes.json") == [0, 0], prefix)
    wall = positive(get(prefix + "/elapsed.json")["wallSeconds"])
    for app in APPS:
        timing = get(f"{prefix}/{app}.time.json")
        check(timing["exit"] == 0 and positive(timing["elapsed"]) <= wall, prefix)
    return wall


def collect(source):
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        blocks = Counter((r["profile"], r["block"]) for r in csv.DictReader(f))
    results = []
    for profile in ("small", "medium"):
        hashes = read(ROOT / (profile + "-archives.json"))["archives"]
        seen = set()
        for (size, block), count in sorted(blocks.items()):
            if size != profile:
                continue
            folder = source / block
            verify_block(folder)
            times = []
            for name in ("baseline0", "baseline12"):
                path = folder / name / "data.tar.xz"
                match_archive(path, hashes[block][name])
                with tarfile.open(path) as archive:
                    def get(key):
                        return json.load(archive.extractfile("out/" + key))

                    if name == "baseline0":
                        check(get("profile.json")["profile"] == size, block)
                        setup = positive(get("setup.json")["seconds"])
                        expected = {(x["metadata"]["namespace"], x["metadata"]["name"]) for app in APPS
                                    for x in get(app + "-app.json")["items"] if x["kind"] == "Deployment"}
                        ids = {(x["metadata"]["namespace"], x["metadata"]["name"]): x["metadata"]["uid"]
                               for x in get("inventory.json")["items"] if x["kind"] == "Deployment"
                               and x["metadata"]["namespace"] in {"kltn-s4-" + a for a in APPS}}
                        check(ids.keys() == expected and len(set(ids.values())) == len(expected) > 0, block)
                        times.append(baseline(get, "base"))
                        start = min(get(f"base/{a}.time.json")["start"] for a in APPS)
                        ages = [start - datetime.fromisoformat(x["metadata"]["creationTimestamp"]
                                .replace("Z", "+00:00")).timestamp()
                                for x in get("inventory.json")["items"] if x["kind"] == "Deployment"
                                and x["metadata"]["uid"] in ids.values()]
                        check(len(ages) == len(ids) and min(ages) >= -1, block)
                    else:
                        times.extend(baseline(get, f"base{i}") for i in (1, 2))
            current = set(ids.values())
            results.append(dict(profile=size, block=block, acceptedPairs=count, deployments=len(ids),
                                previouslySeen=len(current & seen), setupSeconds=setup,
                                ageAtFirstProbeSeconds=[min(ages), max(ages)],
                                baselineSeconds=times, threeBaselineSeconds=sum(times)))
            seen.update(current)
    return results


if __name__ == "__main__":
    rows = collect(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as stream:
        json.dump(rows, stream, indent=2)
        stream.write("\n")
