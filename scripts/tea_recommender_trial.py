"""Single-application kind check of a pinned extended-small mutation."""
from copy import deepcopy
from pathlib import Path
import subprocess
import time

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.project_probe_identity import CONTROL, DOCS, source
from scripts.prepare_s2 import prepare
from scripts.run_synthetic_lab import Trial, CONFIG, check, read, save, steps, measure, endpoints, differences

NS = "kltn-s4-teastore"


def inputs(catalog=False, *, case=None, prepared=None):
    plan = prepare("extended-small") if prepared is None else prepared
    if case is not None:
        check(not catalog and case in plan["cases"], "Unknown or ambiguous case")
        catalog = case.startswith("online-boutique/")
    app = "online-boutique" if catalog else "teastore"
    ns_name = "kltn-s4-" + app
    key = "online-boutique/app-productcatalogservice/missing-rule" if catalog else CONTROL
    key = case or key
    data = plan["inputs"][app]
    ns = dict(apiVersion="v1", kind="Namespace", metadata=dict(name=ns_name, labels=dict(zone="shop" if catalog else "tea")))

    accounts = [x for x in plan["before"] if x["kind"] == "ServiceAccount"
                and x["metadata"].get("namespace") == ns_name]

    def snapshot(items):
        result = dict(apiVersion="v1", kind="List", items=[ns] + [
            x for x in items if x["metadata"].get("namespace") == ns_name and x["kind"] != "ServiceAccount"])

        if catalog:
            result = deepcopy(result)
            for item in result["items"]:
                if item["kind"] == "Deployment":
                    for container in item["spec"]["template"]["spec"]["containers"]:
                        requests = container["resources"]["requests"]
                        cpu = requests["cpu"]
                        check(cpu.endswith("m") and cpu[:-1].isdigit(), cpu)
                        requests["cpu"] = str(min(50, int(cpu[:-1]))) + "m"
        return result

    before = snapshot(plan["before"])
    after = snapshot(plan["cases"][key]["after"])
    opened = snapshot([x for x in before["items"] if x["kind"] != "NetworkPolicy"
                       or x["metadata"]["name"] == "npg-sentinel-ingress"])
    tam = data["tam"]
    open_tam = deepcopy(tam)
    for relation in open_tam["relations"]:
        relation["expected"] = "allow"
    if catalog or case is not None:
        import csv
        with (DOCS / "rq2-pilot.csv").open(encoding="utf8") as stream:
            row, = [r for r in csv.DictReader(stream) if r["profile"] == "small"
                    and "/".join((app, r["target"], r["mutation"])) == key]
        alerts = set(row["modeledDrift"].split())
        direction = {"allow": "under-permission", "deny": "over-permission"}
        labels = {r["id"]: direction[r["expected"]] if app + "/" + r["id"] in alerts else "match"
                  for r in tam["relations"]}
    else:
        predicted = read(DOCS / "npguard-probe-identity.json")["staticOnly"]
        check(predicted["case"] == CONTROL, "Control changed")
        labels = {r["id"]: predicted["predicted"].get("teastore/" + r["id"], "match") for r in tam["relations"]}
    selection = plan_relations(tam, before["items"], after["items"], tam)
    if case is not None:
        check({app + "/" + rid for rid in selection["selected"]} == set(row["selected"].split()),
              "Selection differs from pilot")
    files = dict(tam=tam, open_tam=open_tam, before=before, after=after, opened=opened,
                controls=data["controls"], plan=selection, static_labels=labels)
    if catalog:
        files["accounts"] = accounts
    return files


class TeaTrial(Trial):
    def managed_service(self, obj):
        return True

    def preflight(self):
        super().preflight()
        for account in self.files.get("accounts", []):
            check(account["kind"] == "ServiceAccount" and account["metadata"]["namespace"] in self.spaces,
                  "ServiceAccount scope")
            self.kube("create", "-f", "-", body=account)
        for obj in self.files["opened"]["items"]:
            if obj["kind"] == "Service":
                check(obj["metadata"]["namespace"] in self.spaces, "Service namespace")
                self.kube("create", "-f", "-", body=obj)


def replay(root, catalog=False, *, case=None):
    files = inputs(catalog, case=case)
    for key, value in files.items():
        check(value == read(root / (key + ".json")), key)
    sequence = list(steps(files))
    check(sequence == read(root / "sequence.json"), "Sequence")
    rows, contexts, labels, runs = {}, {}, {}, set()
    for step in sequence:
        stage = step["stage"]
        folder = root / stage / "synthetic"
        docs = files[step["snapshot"]]["items"]
        observed, count, inv = measure(folder, files[step["tam"]], step["plan"], docs)
        ev = read(folder / "evidence.json")
        check(ev["runId"] not in runs and inv["controlConfig"] == files["controls"], stage)
        runs.add(ev["runId"])
        if "accounts" not in files and "r008" in observed:
            source(docs, ev)
        contexts[stage] = (inv, endpoints(ev))
        labels[stage] = observed
        if stage not in ("selected", "reference"):
            check(len(observed) == len(files["tam"]["relations"]) and set(observed.values()) == {"match"}, stage)
        rows[stage] = dict(relations=len(observed), attempts=count, runId=ev["runId"],
                           exitCode=read(folder / "report.json")["exitCode"],
                           seconds=read(root / stage / "elapsed.json")["wallSeconds"])
    check(contexts["reference"] == contexts["selected"], "Context mismatch")
    comparison = differences(labels["reference"], labels["selected"])
    stored = read(root / "comparison.json")
    check(all(stored[k] == v for k, v in comparison.items()), "Comparison mismatch")
    return dict(run=read(root / "run.json"), stages=rows, comparison=comparison,
                predictionMatches=labels["reference"] == files["static_labels"])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("config", nargs="?", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--catalog", action="store_true")
    mode.add_argument("--case", help="Exact application/policy/mutation key from extended-small")
    args = parser.parse_args()
    root = args.root
    if args.config:
        files = inputs(args.catalog, case=args.case)
        root.mkdir()
        for name, value in files.items():
            save(root / (name + ".json"), value)
        sequence = list(steps(files))
        save(root / "sequence.json", sequence)
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
        TeaTrial(root, files, args.config.resolve(strict=True)).execute(sequence, selected_first=True)
        save(root / "verified.json", replay(root, args.catalog, case=args.case))
    else:
        check(replay(root, args.catalog, case=args.case) == read(root / "verified.json"), "Replay mismatch")
