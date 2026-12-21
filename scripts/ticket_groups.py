"""Build and independently check Train Ticket group inputs before runtime."""
from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path
import sys

from scripts.ticket_pending import DOCS, SOURCE, SUPPORT, check, plan, read
from scripts.ticket_projection import check_subset, predict
from scripts.run_ticket_slice import inputs, plan_relations, save, steps


def supported(number):
    check(number in (1, 2, 3, 4, 5, 6, 7, 9), "Unknown supported group")
    files, _, drift = build(number)
    objects = read(SOURCE / "app.json")["items"]
    base = read(SOURCE / "baseline.json")["items"]
    deployed = {x["metadata"]["name"] for x in files["opened"]["items"] if x["kind"] == "Deployment"}
    candidates = {name[:-8] + "-mongo" for name in deployed if name.endswith("-service")} - deployed
    extra = [x for x in objects if x["kind"] == "Deployment" and x["metadata"]["name"] in candidates]
    names = {x["metadata"]["name"] for x in extra}
    policies = [p for p in base if p["metadata"]["name"] in {"app-" + n for n in names}]
    check(names and len(names) == len(policies), "Missing database policies")
    for stage in ("opened", "before", "after"):
        items = deepcopy(files[stage]["items"])
        files[stage]["items"] = items
        items.extend(deepcopy(extra))
        if stage != "opened":
            items.extend(deepcopy(policies))
        for obj in items:
            if obj["kind"] != "Deployment" or obj["metadata"]["name"] in SUPPORT:
                continue
            container, = obj["spec"]["template"]["spec"]["containers"]
            req = container["resources"]["requests"]
            req["cpu"] = {"100m": "35m", "50m": "25m"}[req["cpu"]]
    tam = files["tam"]
    updated = plan_relations(tam, files["before"]["items"], files["after"]["items"], tam)
    check(updated["selected"] == files["plan"]["selected"] and drift.keys() <= set(updated["selected"]),
          "Plan changed with database support")
    files["plan"] = updated
    return files


def build(number):
    full = read(SOURCE / "tam.json")
    rows = [r for r in plan(full, read(DOCS / "ticket-coverage.json")) if r[0] == number]
    check(rows, "Unknown batch")
    names = SUPPORT | {name for r in rows for name in r[2:4]}
    tam = deepcopy(full)
    tam["metadata"] = dict(name=f"ticket-group-{number}", revision="group-1")
    tam["workloads"] = [w for w in full["workloads"] if w["id"] in names]
    tam["relations"] = [r for r in full["relations"] if {r["source"], r["destination"]} <= names]
    check_subset(full, tam)
    files = inputs("config")
    ns = files["opened"]["items"][0]
    objects = [x for x in read(SOURCE / "app.json")["items"] if x["metadata"]["name"] in names
               or (x["kind"] == "Service" and "ts-ui-dashboard" in names)]
    controls = read(SOURCE / "control-policies.json")["items"]
    sentinel, = [x for x in controls if x["metadata"]["name"] == "npg-sentinel-ingress"]
    policies = [p for p in read(SOURCE / "baseline.json")["items"]
                if p["metadata"]["name"] in {"app-" + n for n in names - SUPPORT}]
    check(len(policies) == len(names - SUPPORT), "Missing policy")
    before = [ns, *objects, *controls, *policies]
    after = deepcopy(before)
    mode = "allow" if number % 2 else "deny"
    counts = Counter(r[3] for r in rows if r[-2:] == (mode, "pending"))
    dst = min(counts, key=lambda d: (-counts[d], d))
    policy, = [p for p in after if p["kind"] == "NetworkPolicy" and p["metadata"]["name"] == "app-" + dst]
    if mode == "allow":
        policy["spec"]["ingress"] = []
    else:
        rule, = policy["spec"]["ingress"]
        rule["from"].append({"podSelector": {"matchLabels": {"npg-helper": "npg-outsider"}}})
    drift = {r["id"]: "under-permission" if mode == "allow" else "over-permission"
             for r in full["relations"] if r["destination"] == dst and r["expected"] == mode}
    opened = deepcopy(tam)
    for r in opened["relations"]:
        r["expected"] = "allow"
    files.update(tam=tam, open_tam=opened, plan=plan_relations(tam, before, after, tam),
                 static_labels={r["id"]: drift.get(r["id"], "match") for r in tam["relations"]})
    for k, items in (("opened", [ns, *objects, sentinel]), ("before", before), ("after", after)):
        files[k] = dict(apiVersion="v1", kind="List", items=items)
    return files, policy, drift


def verify(binary, root):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(DOCS / "npguard-ticket.json")["binarySha256"], "Binary mismatch")
    root.mkdir()
    full = read(SOURCE / "tam.json")
    common = read(SOURCE / "app.json")["items"] + read(SOURCE / "control-policies.json")["items"]
    base = read(SOURCE / "baseline.json")["items"]
    cache = {}
    baseline, initial = predict(binary, root, cache, full, common + base)
    check(not initial, "Full baseline")
    summary = []
    for number in range(1, 11):
        files, policy, drift = build(number)
        folder = root / str(number)
        folder.mkdir()
        for key, data in files.items():
            save(folder / (key + ".json"), data)
        save(folder / "sequence.json", list(steps(files)))
        changed = [policy if p["metadata"]["name"] == policy["metadata"]["name"] else p for p in base]
        complete, expected = predict(binary, root, cache, full, common + changed)
        tam = files["tam"]
        keys = {}
        for stage, matrix, wanted in (("opened", files["open_tam"], {}), ("before", tam, {}), ("after", tam, drift)):
            keys[stage], actual = predict(binary, root, cache, matrix, files[stage]["items"])
            check(actual == wanted, (number, stage, actual, wanted))
        check(expected == drift, (number, expected, drift))
        selected = files["plan"]["selected"]
        summary.append(dict(batch=number, policy=policy["metadata"]["name"], fullSnapshot=complete,
                            snapshots=keys, relations=len(tam["relations"]), predicted=drift,
                            selected=selected, omitted=sorted(drift.keys() - set(selected))))
    save(root / "summary.json", dict(binarySha256=sha, baseline=baseline, runtime=False, groups=summary))


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
