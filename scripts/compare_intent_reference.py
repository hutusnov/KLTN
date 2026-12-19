"""Compare three reference choices on identical observed connections, without new probes."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import hashlib
import json
import yaml

from scripts.compare_npguard import permits
from scripts.prepare_s2 import check, prepare, read, save
from scripts.audit_s2_pair import measure, build_plan

ARCHIVES = {
    "small": ("NetPolGuard-NPGuard-static-1712.zip", "9450517de6cffebf914c587c78b536c76ed9b986b3b0ccff46bf53466fe18f9c"),
    "medium": ("NetPolGuard-NPGuard-medium-R1-1812.zip", "4e40365c160e8e7fa7bcc4512a7c568ec1ba0837e2caf8969d99309c9168a8ad"),
}


def prediction(z, name, docs, scope):
    folder = name.replace("/", "_") + "/"
    check(list(yaml.safe_load_all(z.read(folder + "input.yaml"))) == docs, "Manifest mismatch")
    check(not z.read(folder + "diagnostic.log").strip(), "Unexpected diagnostic")
    rows = json.loads(z.read(folder + "connections.json"))
    values = {(r["src"], r["dst"]): r["conn"] for r in rows}
    check(len(values) == len(rows), "Duplicate connection")
    names = {v for pair in values for v in pair}
    result = {}
    for key, (src, dst, port) in scope.items():
        check(src != dst and src in names and dst in names, key)
        result[key] = "allow" if permits(values.get((src, dst), "No Connections"), port) else "deny"
    return result


def alerts(observed, expected):
    check(observed.keys() == expected.keys() and set(observed.values()) | set(expected.values())
          <= {"allow", "deny"}, "Incomplete observation")
    return {k: "over-permission" if v == "allow" else "under-permission"
            for k, v in observed.items() if v != expected[k]}


def study(scale, directory, blocks):
    plan = prepare(scale)
    scope, tam = {}, {}
    for app, data in plan["inputs"].items():
        names = {w["id"]: f'{w["namespace"]}/{w["name"]}[Deployment]' for w in data["tam"]["workloads"]}
        for r in data["tam"]["relations"]:
            key = app + "/" + r["id"]
            if key == "teastore/r008":
                continue
            check(r["protocol"] == "TCP", key)
            scope[key] = names[r["source"]], names[r["destination"]], r["port"]
            tam[key] = r["expected"]
    check(len(scope) == 47, "Unexpected scope")
    name, sha = ARCHIVES[scale]
    archive = directory / name
    check(hashlib.sha256(archive.read_bytes()).hexdigest() == sha, name)
    cases, runs = [], set()
    with ZipFile(archive) as z:
        base = prediction(z, "baseline", plan["before"], scope)
        for row, block in zip(plan["schedule"][:18], blocks, strict=True):
            case = block / ("case%02d" % row["index"])
            docs = plan["cases"][row["key"]]["after"]
            check(read(case / "order.json") == row and read(case / "after.json") == docs, "Slot mismatch")
            current = prediction(z, row["key"], docs, scope)
            obs, run_ids = {}, {}
            for app, data in plan["inputs"].items():
                root = case / "full-matrix" / app
                measure(root, data["tam"], build_plan(data["tam"]), docs)
                report = read(root / "report.json")
                check(report["runId"] not in runs, "Repeated observation")
                runs.add(report["runId"])
                run_ids[app] = report["runId"]
                for r in report["relations"]:
                    key = app + "/" + r["relationId"]
                    if key in scope:
                        values = {p["observed"] for p in r["probes"]}
                        check(len(values) == 1 and key not in obs, key)
                        obs[key] = values.pop()
            cases.append(dict(case=row["key"], runIds=run_ids, tam=alerts(obs, tam), baseline=alerts(obs, base),
                              changed=alerts(obs, current), policyVsIntent=alerts(current, tam)))
    return dict(scope=len(scope), baselineVsIntent=alerts(base, tam), archiveSha256=sha, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("roots", nargs=5, type=Path)
    args = parser.parse_args()
    a, b, c, d, e = args.roots
    save(args.output, dict(runtimeExecuted=False, small=study("small", args.directory, [a]*18),
                          medium=study("medium", args.directory, [b]*6 + [c]*4 + [d]*4 + [e]*4)))
