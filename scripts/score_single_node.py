"""Reject incomplete paired measurements and keep untested relations separate."""

import hashlib
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check(condition, context):
    if not condition:
        raise ValueError(str(context))


def verify_pairs(tam, evidence, oam):
    expected = Counter(
        (r["id"], src["uid"], dst["uid"], r["port"], r["protocol"])
        for r in tam["relations"]
        for src in evidence["sourceInventory"][r["source"]]
        for dst in evidence["originalInventory"][r["destination"]]
    )
    actual = Counter(
        (
            p["relationId"],
            p["source"]["uid"],
            p["destination"]["uid"],
            p["port"],
            p["protocol"],
        )
        for p in oam["plan"]
    )
    check(
        expected == actual and all(v == 1 for v in expected.values()),
        "Pod pairs differ",
    )
    ids = {p["id"] for p in oam["plan"]}
    check(
        len(ids) == len(actual)
        and Counter(a["probeId"] for a in oam["attempts"]) == Counter(ids),
        "Attempt IDs differ",
    )
    return len(actual)


def measure(folder, fixtures, changed=None, replica_counts=None):
    strategy = "change-aware" if folder.name == "change-aware" else "full-matrix"
    total = {
        "tp": 0,
        "fp": 0,
        "fn": 0,
        "tn": 0,
        "untested": 0,
        "wrongDirection": 0,
        "attempts": 0,
        "over": 0,
        "under": 0,
        "controls": 0,
        "maxProbeWindowSeconds": 0.0,
    }
    wall = read(folder / "elapsed.json")["wallSeconds"]
    check(wall > 0, folder)
    for app, (tam, cases) in fixtures.items():
        root = folder / app
        report = read(root / "report.json")
        oam = read(root / "oam.json")
        evidence = read(root / "evidence.json")
        timing = read(folder / (app + ".time.json"))
        check(tam == read(root / "tam.json") and 0 < timing["elapsed"] <= wall, root)
        check(
            report["strategy"] == oam["strategy"] == strategy
            and report["runId"] == oam["metadata"]["runId"]
            and report["exitCode"] == timing["exit"],
            root,
        )
        expected = {r["id"]: "match" for r in tam["relations"]}
        affected = changed and changed["application"] == app
        if affected:
            expected = cases[changed["case"]]["expected"]["labels"]
        check(set(expected) == {r["id"] for r in tam["relations"]}, root)
        check(
            len({p["id"] for p in oam["plan"]}) == len(oam["plan"])
            and {p["id"] for p in oam["plan"]}
            == {p["probeId"] for p in oam["attempts"]},
            root,
        )
        selected = set(expected) if strategy == "full-matrix" or affected else set()
        check(
            len(report["relations"]) == len(expected)
            and {r["relationId"] for r in report["relations"]} == set(expected),
            root,
        )
        check(
            {r["relationId"] for r in oam["plan"]} == selected
            and len(oam["plan"]) == len(oam["attempts"])
            and len(selected) == report["summary"]["fullyObservedRelations"],
            root,
        )
        check(
            all(
                q[k]["namespace"] == "kltn-s4-" + app
                for q in oam["plan"]
                for k in ("source", "destination")
            ),
            root,
        )
        if selected:
            verify_pairs(tam, evidence, oam)
            check(report["runId"] == "run-" + evidence["runId"], root)
            check(
                oam["config"]["attempts"] == 1
                and oam["config"]["timeoutSeconds"] == 1
                and oam["config"]["retryIntervalSeconds"] == 0.2,
                root,
            )
            check(len(evidence["samples"]) == len(oam["plan"]), root)
            check(
                len(evidence["cleanup"])
                == sum(map(len, evidence["sourceInventory"].values())),
                root,
            )
            if replica_counts is not None:
                sources = {r["source"] for r in tam["relations"]} | {"npg-witness"}
                for w in tam["workloads"]:
                    n = replica_counts[app][w["name"]]
                    check(len(evidence["originalInventory"][w["id"]]) == n, root)
                    check(
                        len(evidence["sourceInventory"][w["id"]])
                        == (n if w["id"] in sources else 0),
                        root,
                    )
            controls = sum(
                len(s["controlEvidence"][k])
                for s in evidence["samples"]
                for k in ("before", "after")
            )
            check(
                controls == 5 * len(oam["attempts"]) and evidence["inventoryStable"],
                root,
            )
            total["controls"] += controls
            total["maxProbeWindowSeconds"] = max(
                total["maxProbeWindowSeconds"], evidence["durationSeconds"]
            )
            check(
                report["runtimeStatus"] == "complete"
                and timing["exit"] in (0, 1)
                and evidence["cleanup"]
                and all(p["deleted"] for p in evidence["cleanup"]),
                root,
            )
        else:
            check(report["runtimeStatus"] == "not-run" and timing["exit"] == 3, root)
        total["attempts"] += len(oam["attempts"])
        for r in report["relations"]:
            key, seen = r["relationId"], r["classification"]
            target = expected[key]
            if key not in selected:
                check(seen == "untested", root)
                total["untested"] += 1
                if target != "match":
                    total["fn"] += 1
                continue
            check(seen in ("match", "over-permission", "under-permission"), root)
            label = ("t" if (target == "match") == (seen == "match") else "f") + (
                "p" if seen != "match" else "n"
            )
            total[label] += 1
            total["over"] += int(seen == "over-permission")
            total["under"] += int(seen == "under-permission")
            total["wrongDirection"] += int(label == "tp" and seen != target)
    if not changed:
        check(total["tn"] == 48, folder)
    return dict(seconds=wall, **total)


def block_args(command):
    (line,) = [
        line
        for line in command.splitlines()
        if line.startswith(".venv/bin/python run.py ")
    ]
    rep, offset, count = map(int, line.split()[2:5])
    check(
        1 <= rep <= 5 and 0 <= offset < 18 and 1 <= count <= 3 and offset + count <= 18,
        "Invalid block",
    )
    return rep, offset, count


def score(directory, partial=False):
    root = directory / "out"
    meta = read(directory / "run.json")
    check(
        hashlib.sha256((directory / "input.tgz").read_bytes()).hexdigest()
        == meta["inputSha256"],
        "Input archive changed",
    )
    with tarfile.open(directory / "input.tgz") as archive:

        def load(path):
            return json.load(archive.extractfile(path))

        fixtures = {
            a: (load(a + "/tam.json"), {c["id"]: c for c in load(a + "/cases.json")})
            for a in ("teastore", "online-boutique")
        }
        plan = load("schedule.json")["pairs"]
    schedule = read(root / "schedule.json")
    counts = None
    if (root / "profile.json").exists():
        from scripts.single_node_scale import load as scaled_load

        config = read(root / "profile.json")
        rep, offset, count = config["round"], config["offset"], config["count"]
        check(1 <= rep <= 5 and 0 <= offset < 18 and 1 <= count <= 18 - offset, config)
        counts = {}
        for app, n in zip(
            ("teastore", "online-boutique"),
            {"small": (2, 1), "medium": (6, 3)}[config["profile"]],
            strict=True,
        ):
            manifest, tam, _ = scaled_load(app, n)
            check(
                read(root / (app + "-app.json")) == manifest
                and tam == fixtures[app][0],
                app,
            )
            counts[app] = {
                o["metadata"]["name"]: o["spec"].get("replicas", 1)
                for o in manifest["items"]
                if o["kind"] == "Deployment"
            }
        for name in ("base1", "base2"):
            measure(root / name, fixtures, replica_counts=counts)
    else:
        rep, offset, count = block_args(meta["command"])
    check(
        schedule == [r for r in plan if r["round"] == rep][offset : offset + count]
        and len(schedule) == count
        and (
            partial
            or ((root / "job.json").exists() and not (root / "paused.json").exists())
        ),
        root,
    )
    measure(root / "base", fixtures, replica_counts=counts)
    rows = []
    for i, row in enumerate(schedule, offset):
        folder = root / f"case{i:02}"
        if partial and not (folder / "done").exists():
            check(
                not any(
                    (root / f"case{j:02}" / "done").exists()
                    for j in range(i + 1, offset + count)
                ),
                folder,
            )
            break
        check((folder / "done").exists(), folder)
        first, second = row["order"]
        end = max(
            read(folder / first / (app + ".time.json"))["end"] for app in fixtures
        )
        start = min(
            read(folder / second / (app + ".time.json"))["start"] for app in fixtures
        )
        check(end <= start, "Unexpected strategy order")
        measure(folder / "restored", fixtures, replica_counts=counts)
        full, change = (
            measure(folder / s, fixtures, row, counts)
            for s in ("full-matrix", "change-aware")
        )
        rows.append(
            dict(
                **row,
                full=full,
                change=change,
                probeReductionPct=100 * (1 - change["attempts"] / full["attempts"]),
                reductionPct=100 * (1 - change["seconds"] / full["seconds"]),
            )
        )
    return rows


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    rows = score(directory)
    with (directory / "scores.json").open("x") as f:
        json.dump(rows, f, indent=2)
    print(json.dumps(rows, indent=2))
