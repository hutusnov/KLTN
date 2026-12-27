"""Offline NP-Guard cross-check. Never use static predictions as runtime labels."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import platform
import json
from pathlib import Path
import re
import subprocess

import yaml

from scripts.prepare_s2 import check, prepare, ROOT


def permits(conn, port):
    if conn in ("All Connections", "No Connections"):
        return conn == "All Connections"
    permitted = False
    for chunk in re.split(r";|,(?=\s*(?:TCP|UDP|SCTP) )", conn):
        match = re.fullmatch(r"(TCP|UDP|SCTP) ([0-9,-]+)", chunk.strip())
        check(match, f"Unsupported connection: {conn}")
        for part in match[2].split(","):
            bounds = [int(x) for x in part.split("-")]
            check(1 <= len(bounds) <= 2 and 1 <= bounds[0] <= bounds[-1] <= 65535, part)
            permitted |= match[1] == "TCP" and bounds[0] <= port <= bounds[-1]
    return permitted


def project(inputs, connections):
    allowed = {(x["src"], x["dst"]): x["conn"] for x in connections}
    check(len(allowed) == len(connections), "Duplicate workload pair")
    names = set(ident for pair in allowed for ident in pair)
    labels = {}
    for app, data in inputs.items():
        workloads = {x["id"]: f'{x["namespace"]}/{x["name"]}[Deployment]' for x in data["tam"]["workloads"]}
        for r in data["tam"]["relations"]:
            src, dst = workloads[r["source"]], workloads[r["destination"]]
            check(r["protocol"] == "TCP" and src in names and dst in names, (src, dst))
            if src == dst:
                continue
            result = permits(allowed.get((src, dst), "No Connections"), r["port"])
            if result != (r["expected"] == "allow"):
                labels[app + "/" + r["id"]] = "over-permission" if result else "under-permission"
    return labels


def compare_runtime(predicted):
    path = ROOT.parent / "docs/experiments/s2-small-r1/pairs.csv"
    with path.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    return path, compare_rows(predicted, rows)


def medium_rows(plan, roots):
    from scripts.s2_matched_round import slots
    from scripts.summarize_s2 import collect

    blocks = [collect(plan, [root], recovered=[root] if i == 0 else [])
              for i, root in enumerate(roots)]
    pairs = slots([p for block in blocks for p in block["pairs"]])
    return [dict(case=pairs[i]["key"], referenceDrift=json.dumps(pairs[i]["referenceDrift"], sort_keys=True))
            for i in range(18)]


def compare_rows(predicted, rows):
    check(len(rows) == len(predicted) and {r["case"] for r in rows} == predicted.keys(), "Case mismatch")
    results = []
    for row in rows:
        key = row["case"]
        static = predicted[key]
        observed = json.loads(row["referenceDrift"])
        excluded = observed.pop("teastore/r008", None)
        results.append(dict(case=key, static=static, fullMatrix=observed, agrees=static == observed))
        if excluded is not None:
            results[-1]["excludedTeaStoreR008"] = excluded
    return results


def compare_model(plan, predicted, rows, excluded):
    """Use only the comparable scope. Keep excluded model predictions visible."""
    intent = {app + "/" + r["id"]: r["expected"] for app, data in plan["inputs"].items()
              for r in data["tam"]["relations"]}
    indexed = {tuple(key.split("/")[1:]): key for key in predicted}
    check(len(indexed) == len(rows) == len(predicted), "Inconsistent target list")
    results = []
    for row in rows:
        key = indexed.pop((row["target"], row["mutation"]))
        static = predicted[key]
        check(static.keys() <= intent.keys() - set(excluded), "Uncomparable prediction")
        modeled = {rid: "under-permission" if intent[rid] == "allow" else "over-permission"
                   for rid in row["modeledDrift"].split()}
        skipped = {rid: modeled.pop(rid) for rid in excluded if rid in modeled}
        selected = {app + "/" + rid for app, ids in plan["cases"][key]["selected"].items()
                    for rid in ids}
        check(selected == set(row["selected"].split()), "Planner changed")
        results.append(dict(case=key, static=static, model=modeled, excludedModel=skipped,
                            agrees=static == modeled, omittedByS2=sorted(static.keys() - selected)))
    return results


def run(binary, dest, profile="small", medium_blocks=None):
    check((profile == "medium") == bool(medium_blocks), "Medium requires four runtime blocks only for medium")
    plan = prepare(profile)
    dest.mkdir()
    excluded = [app + "/" + r["id"] for app, data in plan["inputs"].items()
                for r in data["tam"]["relations"] if r["source"] == r["destination"]]
    check(excluded == ["teastore/r008"] and sum(len(data["tam"]["relations"])
          for data in plan["inputs"].values()) == 48, "Unexpected TAM coverage")
    meta = dict(profile=profile, started=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
                yaml=yaml.__version__, excluded=excluded, runtimeExecuted=False,
                binarySha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                scriptSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                git=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT.parent, text=True).strip(),
                command="netpolicy list --dirpath <folder> -o json", snapshots={})

    def analyze(name, resources):
        folder = dest / name
        folder.mkdir()
        (folder / "input.yaml").write_text(yaml.safe_dump_all(resources, sort_keys=False), encoding="utf8")
        proc = subprocess.run([binary, "list", "--dirpath", str(folder), "-o", "json"],
                              capture_output=True, timeout=90)
        (folder / "diagnostic.log").write_bytes(proc.stderr)
        (folder / "connections.json").write_bytes(proc.stdout)
        proc.check_returncode()
        check(not proc.stderr.strip(), "Review analyzer diagnostics before comparison")
        meta["snapshots"][name] = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.iterdir()}
        return project(plan["inputs"], json.loads(proc.stdout))

    check(not analyze("baseline", plan["before"]), "Unexpected baseline drift")
    predicted = {key: analyze(key.replace("/", "_"), case["after"]) for key, case in plan["cases"].items()}
    if profile == "small":
        path, results = compare_runtime(predicted)
    elif profile == "medium":
        path = dest / "reference.json"
        rows = medium_rows(plan, medium_blocks)
        path.write_text(json.dumps(rows, indent=2), encoding="utf8")
        results = compare_rows(predicted, rows)
    else:
        path = ROOT.parent / "docs/experiments/rq2-pilot.csv"
        with path.open(encoding="utf8") as stream:
            rows = [r for r in csv.DictReader(stream) if r["profile"] == profile.removeprefix("extended-")]
        results = compare_model(plan, predicted, rows, excluded)
    (dest / "comparison.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    meta.update(finished=datetime.now(timezone.utc).isoformat(),
                referenceSha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (dest / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")
    print(sum(r["agrees"] for r in results), "/", len(results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--profile", choices=["small", "medium", "extended-small", "extended-medium"], default="small")
    parser.add_argument("--medium-blocks", type=Path, nargs=4)
    args = parser.parse_args()
    run(args.binary.resolve(strict=True), args.output, args.profile, args.medium_blocks)
