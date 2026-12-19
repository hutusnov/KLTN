"""Single-application kind check of the same-workload TeaStore relation."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.project_probe_identity import CONTROL, DOCS, source
from scripts.prepare_s2 import prepare
from scripts.run_synthetic_lab import Trial, CONFIG, check, read, save, steps, measure, endpoints, differences

NS = "kltn-s4-teastore"


def inputs():
    plan = prepare("extended-small")
    data = plan["inputs"]["teastore"]
    ns = dict(apiVersion="v1", kind="Namespace", metadata=dict(name=NS, labels=dict(zone="tea")))

    def snapshot(items):
        return dict(apiVersion="v1", kind="List", items=[ns] + [
            x for x in items if x["metadata"].get("namespace") == NS])

    before = snapshot(plan["before"])
    after = snapshot(plan["cases"][CONTROL]["after"])
    opened = snapshot([x for x in before["items"] if x["kind"] != "NetworkPolicy"
                       or x["metadata"]["name"] == "npg-sentinel-ingress"])
    tam = data["tam"]
    open_tam = deepcopy(tam)
    for relation in open_tam["relations"]:
        relation["expected"] = "allow"
    predicted = read(DOCS / "npguard-probe-identity.json")["staticOnly"]
    check(predicted["case"] == CONTROL, "Control changed")
    labels = {r["id"]: predicted["predicted"].get("teastore/" + r["id"], "match") for r in tam["relations"]}
    selection = plan_relations(tam, before["items"], after["items"], tam)
    return dict(tam=tam, open_tam=open_tam, before=before, after=after, opened=opened,
                controls=data["controls"], plan=selection, static_labels=labels)


class TeaTrial(Trial):
    def managed_service(self, obj):
        return True

    def preflight(self):
        super().preflight()
        for obj in self.files["opened"]["items"]:
            if obj["kind"] == "Service":
                check(obj["metadata"]["namespace"] == NS, "Service namespace")
                self.kube("create", "-f", "-", body=obj)


def replay(root):
    files = inputs()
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
        source(docs, ev)
        contexts[stage] = (inv, endpoints(ev))
        labels[stage] = observed
        if stage not in ("selected", "reference"):
            check(len(observed) == 21 and set(observed.values()) == {"match"}, stage)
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
    root = Path(sys.argv[1])
    if len(sys.argv) == 3:
        files = inputs()
        root.mkdir()
        for name, value in files.items():
            save(root / (name + ".json"), value)
        sequence = list(steps(files))
        save(root / "sequence.json", sequence)
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
        TeaTrial(root, files, Path(sys.argv[2]).resolve(strict=True)).execute(sequence, selected_first=True)
        save(root / "verified.json", replay(root))
    else:
        check(replay(root) == read(root / "verified.json"), "Replay mismatch")
