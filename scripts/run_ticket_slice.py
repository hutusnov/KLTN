"""Run a six-relation slice of the pinned Train Ticket bundle on disposable kind."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.prepare_s2 import ROOT
from scripts.run_synthetic_lab import CONFIG, Trial, check, read, save, steps

SOURCE = ROOT / "applications/train-ticket/generated"
NS = "kltn-s4-train-ticket"
APPS = {"ts-config-service", "ts-config-mongo", "ts-station-service", "ts-station-mongo"}
NAMES = APPS | {"npg-sentinel", "npg-witness", "npg-outsider"}


def inputs(case):
    check(case in ("config", "station"), case)
    tam = read(SOURCE / "tam.json")
    tam["metadata"] = dict(name="ticket-slice", revision="slice-1")
    tam["workloads"] = [w for w in tam["workloads"] if w["id"] in NAMES]
    tam["relations"] = [r for r in tam["relations"] if {r["source"], r["destination"]} <= NAMES]
    ids = {r["id"] for r in tam["relations"]}
    check(ids == {"r023", "r089", "r162", "r163", "r199", "r200"}, "TAM changed")
    opened = deepcopy(tam)
    for r in opened["relations"]:
        r["expected"] = "allow"
    ns = dict(apiVersion="v1", kind="Namespace", metadata=dict(name=NS, labels={"zone": NS,
              "netpolguard-lab": "rq-single"}))
    objects = [x for x in read(SOURCE / "app.json")["items"] if x["metadata"]["name"] in NAMES]
    controls = read(SOURCE / "control-policies.json")["items"]
    sentinel, = [x for x in controls if x["metadata"]["name"] == "npg-sentinel-ingress"]
    base = [x for x in read(SOURCE / "baseline.json")["items"] if x["metadata"]["name"][4:] in APPS]
    check(len(objects) == 11 and len(base) == 4, "Unexpected slice")
    before = [ns, *objects, *controls, *base]
    after = deepcopy(before)
    policy, = [x for x in after if x["metadata"]["name"] == f"app-ts-{case}-mongo"]
    rule, = policy["spec"]["ingress"]
    expected = dict.fromkeys(sorted(ids), "match")
    if case == "config":
        rule["from"] = [{"podSelector": {"matchLabels": {"app": "ts-station-service"}}}]
        expected["r023"] = "under-permission"
    else:
        rule["from"].append({"podSelector": {"matchLabels": {"npg-helper": "npg-outsider"}}})
        expected["r199"] = "over-permission"
    plan = plan_relations(tam, before, after, tam)
    def bundle(items):
        return dict(apiVersion="v1", kind="List", items=items)
    return dict(tam=tam, open_tam=opened, controls=read(SOURCE / "controls.json"), plan=plan,
                static_labels=expected, opened=bundle([ns, *objects, sentinel]),
                before=bundle(before), after=bundle(after))


class TicketTrial(Trial):
    def managed_service(self, obj):
        return obj in self.files["opened"]["items"] and obj["metadata"]["namespace"] == NS

    def transition(self, step):
        if step["stage"] == "open":
            check(self.kube("get", "namespace", NS)["metadata"]["uid"] == self.owned[NS], NS)
            for obj in self.files["opened"]["items"]:
                if obj["kind"] == "Service":
                    check(obj["metadata"]["namespace"] == NS and obj["spec"]["type"] == "ClusterIP", NS)
                    self.kube("create", "-f", "-", body=obj)
        super().transition(step)


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    files = inputs(case)
    root = Path(output)
    root.mkdir()
    for key, value in files.items():
        save(root / (key + ".json"), value)
    seq = list(steps(files))
    save(root / "sequence.json", seq)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), case=case, started=time.time(), config=CONFIG))
    TicketTrial(root, files, Path(config).resolve(strict=True)).execute(seq)
    result = read(root / "comparison.json")
    check(not result["staticVsFull"] and not result["omittedDrift"] and
          result["referenceDrift"] == result["selectedDrift"], "Unexpected outcome")
