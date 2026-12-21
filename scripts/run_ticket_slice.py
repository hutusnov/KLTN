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


ADMIN = "ts-admin-basic-info-service"
WEB = {"peer-mismatch": ("r110", "under-permission"), "extra-peer": ("r150", "over-permission"),
       "equivalent-peer": (None, None)}


def web_inputs(case):
    files = inputs("config")
    names = NAMES | {ADMIN, "ts-ui-dashboard"}
    tam = read(SOURCE / "tam.json")
    tam["metadata"] = dict(name="ticket-web", revision="web-1")
    tam["workloads"] = [w for w in tam["workloads"] if w["id"] in names]
    tam["relations"] = [r for r in tam["relations"] if {r["source"], r["destination"]} <= names]
    check(len(tam["relations"]) == 13, "Web scope changed")
    files["tam"] = tam
    files["open_tam"] = deepcopy(tam)
    for r in files["open_tam"]["relations"]:
        r["expected"] = "allow"
    objects = [o for o in read(SOURCE / "app.json")["items"]
               if o["kind"] == "Service" or o["metadata"]["name"] in names]
    check(len(objects) == 77, "Unexpected service inventory")
    for stage in ("opened", "before"):
        items = files[stage]["items"]
        files[stage]["items"] = [items[0], *objects, *(o for o in items if o["kind"] == "NetworkPolicy")]
    extra = [o for o in read(SOURCE / "baseline.json")["items"]
             if o["metadata"]["name"] in {"app-" + ADMIN, "app-ts-ui-dashboard"}]
    check(len(extra) == 2, "Missing policy")
    before = files["before"]["items"]
    before.extend(extra)
    files["after"] = deepcopy(files["before"])
    after = files["after"]["items"]
    change, = [r["mutation"] for r in read(SOURCE / "cases.json") if r["id"] == case]
    policy, = [o for o in after if o["metadata"]["name"] == "app-" + ADMIN]
    rule, = policy["spec"]["ingress"]
    check(change["resource"] == f"NetworkPolicy/{NS}/app-{ADMIN}" and change["action"] == "replace"
          and change["path"] == ["spec", "ingress", 0, "from"] and change["before"] == rule["from"], case)
    rule["from"] = change["after"]
    files["plan"] = plan_relations(tam, before, after, tam)
    expected = {r["id"]: "match" for r in tam["relations"]}
    rid, label = WEB[case]
    if rid:
        expected[rid] = label
    files["static_labels"] = expected
    return files


FARES = {"price-peer": ("ts-price-service", "r003", "under-permission"),
         "train-extra": ("ts-train-service", "r205", "over-permission"),
         "price-equivalent": ("ts-price-service", None, None)}


def fare_inputs(case):
    wide = case == "price-wide"
    target, rid, label = FARES["price-peer" if wide else case]
    apps = {ADMIN, "ts-ui-dashboard", "ts-price-service", "ts-price-mongo", "ts-train-service", "ts-train-mongo"}
    if wide:
        apps.add("ts-basic-service")
    names = apps | (NAMES - APPS)
    tam = read(SOURCE / "tam.json")
    tam["metadata"] = dict(name="ticket-fares", revision="fares-wide-1" if wide else "fares-1")
    tam["workloads"] = [w for w in tam["workloads"] if w["id"] in names]
    tam["relations"] = [r for r in tam["relations"] if {r["source"], r["destination"]} <= names]
    check(len(tam["relations"]) == (17 if wide else 13), "Fare scope changed")
    files = inputs("config")
    files["tam"], files["open_tam"] = tam, deepcopy(tam)
    for r in files["open_tam"]["relations"]:
        r["expected"] = "allow"
    objects = [o for o in read(SOURCE / "app.json")["items"]
               if o["kind"] == "Service" or o["metadata"]["name"] in names]
    policies = [o for o in read(SOURCE / "baseline.json")["items"] if o["metadata"]["name"][4:] in apps]
    check(len(objects) == 71 + len(apps) and len(policies) == len(apps), "Fare resources changed")
    for stage in ("opened", "before"):
        ns = files[stage]["items"][0]
        controls = [o for o in files[stage]["items"] if o["kind"] == "NetworkPolicy"
                    and not o["metadata"]["name"].startswith("app-")]
        files[stage]["items"] = [ns, *objects, *controls]
    before = files["before"]["items"]
    before.extend(policies)
    files["after"] = deepcopy(files["before"])
    after = files["after"]["items"]
    policy, = [x for x in after if x["metadata"]["name"] == "app-" + target]
    rule, = policy["spec"]["ingress"]
    check(rule["from"] == [{"podSelector": {"matchLabels": {"npg-application": "train-ticket"}}}], case)
    if case == "price-peer" or wide:
        rule["from"] = [{"podSelector": {"matchLabels": {"app": "ts-ui-dashboard"}}}]
    elif case == "train-extra":
        rule["from"].append({"podSelector": {"matchLabels": {"npg-helper": "npg-outsider"}}})
    else:
        rule["from"].append({"podSelector": {"matchLabels": {"app": ADMIN, "npg-application": "train-ticket"}}})
    files["plan"] = plan_relations(tam, before, after, tam)
    files["static_labels"] = {r["id"]: label if r["id"] == rid else "match" for r in tam["relations"]}
    if wide:
        files["static_labels"]["r014"] = label
    return files


PLACEMENT = ("config-same", "config-cross")
WORKER = "npg-synthetic-worker"


KIND_WORKERS = (WORKER, WORKER + "2", WORKER + "3")


def placement(case, *, hostnames=KIND_WORKERS):
    """Use ordered kubernetes.io/hostname values for source, remote DB and station."""
    check(isinstance(hostnames, (list, tuple)) and len(hostnames) == 3
          and all(isinstance(h, str) and h and h.strip() == h for h in hostnames)
          and len(set(hostnames)) == 3, "Expected three distinct worker hostnames")
    local, remote, station = hostnames
    check(case in PLACEMENT, case)
    files = inputs("config")
    for stage in ("opened", "before", "after"):
        files[stage] = deepcopy(files[stage])
        for item in files[stage]["items"]:
            if item["kind"] != "Deployment":
                continue
            name = item["metadata"]["name"]
            node = local
            if name.startswith("ts-station-"):
                node = station
            elif name == "ts-config-mongo" and case == "config-cross":
                node = remote
            item["spec"]["template"]["spec"]["nodeSelector"] = {"kubernetes.io/hostname": node}
    files["plan"] = plan_relations(files["tam"], files["before"]["items"], files["after"]["items"], files["tam"])
    return files


def inputs(case):
    if case in PLACEMENT:
        return placement(case)
    if case in ("scale-10", "scale-25", "scale-50"):
        from scripts.ticket_scale import scaled
        return scaled(case)
    if case in ("isolate-config", "isolate-station"):
        from scripts.ticket_isolation import isolation
        return isolation(case)
    if case in {f"dbgroup-{i}" for i in (1, 2, 3, 4, 5, 6, 7, 9)}:
        from scripts.ticket_groups import supported
        return supported(int(case[8:]))
    if case in {f"group-{i}" for i in range(1, 11)}:
        from scripts.ticket_groups import build
        return build(int(case[6:]))[0]
    if case in FARES or case == "price-wide":
        return fare_inputs(case)
    if case in WEB:
        return web_inputs(case)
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
            services = [obj for obj in self.files["opened"]["items"] if obj["kind"] == "Service"]
            for obj in services:
                check(obj["metadata"]["namespace"] == NS and obj["spec"]["type"] == "ClusterIP", NS)
                self.kube("create", "-f", "-", body=obj)
        super().transition(step)


class PlacementTrial(TicketTrial):
    expected_nodes = Trial.expected_nodes + KIND_WORKERS


if __name__ == "__main__":
    case, output, config, *args = sys.argv[1:]
    check(args in ([], ["selected"], ["reference"]), "Unexpected strategy order")
    first = args[0] if args else "reference"
    files = inputs(case)
    root = Path(output)
    root.mkdir()
    for key, value in files.items():
        save(root / (key + ".json"), value)
    seq = list(steps(files))
    save(root / "sequence.json", seq)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), case=case, first=first, started=time.time(), config=CONFIG))
    trial = PlacementTrial if case in PLACEMENT else TicketTrial
    trial(root, files, Path(config).resolve(strict=True)).execute(seq, selected_first=first == "selected")
    result = read(root / "comparison.json")
    check(not result["staticVsFull"] and not result["omittedDrift"] and
          result["referenceDrift"] == result["selectedDrift"], "Unexpected outcome")
