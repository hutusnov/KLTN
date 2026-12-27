"""Cross-check planned mutations, measured policy snapshots and baseline restores."""

import json
import sys
import tarfile
from pathlib import Path

from netpolguard.mutations.corpus import apply_mutation, digest
from scripts.score_single_node import check, read


def index(items):
    result = {}
    for obj in items:
        if obj.get("kind", "NetworkPolicy") != "NetworkPolicy":
            continue
        key = (obj["metadata"]["namespace"], obj["metadata"]["name"])
        check(key not in result, key)
        result[key] = obj["spec"]
    return result


def compare(expected, actual):
    check(expected.keys() == actual.keys(), "Policy set changed")
    omitted = []
    for key, spec in expected.items():
        seen = actual[key]
        if spec == seen:
            continue
        if (
            spec.get("ingress") == []
            and spec.get("policyTypes") == ["Ingress"]
            and "ingress" not in seen
        ):
            check({k: v for k, v in spec.items() if k != "ingress"} == seen, key)
            omitted.append("/".join(key))
        else:
            raise ValueError(f"Unexpected policy difference {key}")
    return omitted


def audit(d):
    root = d / "out"
    config = read(root / "profile.json")
    apps = ["teastore", "online-boutique"]
    with tarfile.open(d / "input.tgz") as tar:
        baseline = {
            a: json.load(tar.extractfile(a + "/baseline.json"))["items"] for a in apps
        }
        controls = {
            a: json.load(tar.extractfile(a + "/control-policies.json"))["items"]
            for a in apps
        }
        cases = {
            a: {c["id"]: c for c in json.load(tar.extractfile(a + "/cases.json"))}
            for a in apps
        }
        plan = [
            r
            for r in json.load(tar.extractfile("schedule.json"))["pairs"]
            if r["round"] == config["round"]
        ]
    original = index([obj for a in apps for obj in baseline[a] + controls[a]])
    check(index(read(root / "before.json")) == original, d)
    observations = []

    def inspect(folder, expected, names):
        for a in names:
            e = read(folder / a / "evidence.json")
            check(e["status"] == "complete", folder)
            omitted = compare(expected, index(e["policySnapshot"]["policies"]))
            observations.append(
                {
                    "path": (folder / a).relative_to(d).as_posix(),
                    "policies": len(expected),
                    "emptyIngressOmitted": omitted,
                }
            )

    for name in ("base", "base1", "base2"):
        inspect(root / name, original, apps)
    paired = 0
    for i in range(config["offset"], config["offset"] + config["count"]):
        folder = root / f"case{i:02}"
        if not (folder / "done").exists():
            continue
        row = plan[i]
        app = row["application"]
        case = cases[app][row["case"]]
        after = apply_mutation(baseline[app], case["mutation"])
        check(digest(after) == case["afterSha256"], folder)
        expected = index(
            [
                obj
                for a in apps
                for obj in (after if a == app else baseline[a]) + controls[a]
            ]
        )
        check(index(read(folder / "after.json")) == expected, folder)
        inspect(folder / "full-matrix", expected, apps)
        inspect(folder / "change-aware", expected, [app])
        inspect(folder / "restored", original, apps)
        paired += 1
    return {
        "directory": d.name,
        "pairs": paired,
        "snapshots": len(observations),
        "omissions": sum(bool(r["emptyIngressOmitted"]) for r in observations),
        "observations": observations,
    }


if __name__ == "__main__":
    rows = [audit(Path(name)) for name in sys.argv[2:]]
    with Path(sys.argv[1]).open("x") as f:
        json.dump(rows, f, indent=2)
    print({k: sum(r[k] for r in rows) for k in ("pairs", "snapshots", "omissions")})
