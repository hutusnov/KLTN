"""Separate lab intent: config and station must not call each other."""
from copy import deepcopy

from scripts.run_ticket_slice import inputs, plan_relations

CASES = {
    "isolate-config": ("lab-config", "ts-station-service", "ts-config-service", 15679),
    "isolate-station": ("lab-station", "ts-config-service", "ts-station-service", 12345),
}


def isolation(case):
    files = inputs("config")
    tam = files["tam"]
    tam["metadata"] = dict(name="ticket-isolation", revision="lab-1")
    before = files["before"]["items"]
    for rid, src, dst, port in CASES.values():
        tam["relations"].append(dict(id=rid, source=src, destination=dst, port=port,
                                     protocol="TCP", expected="deny"))

        policy, = [p for p in before if p["metadata"]["name"] == "app-" + dst]
        rule, = policy["spec"]["ingress"]
        rule["from"] = [{"podSelector": {"matchLabels": {"app": name}}}
                        for name in ("ts-config-mongo", "ts-station-mongo", dst)]
    files["static_labels"] = {r["id"]: "match" for r in tam["relations"]}
    files["open_tam"] = deepcopy(tam)
    for r in files["open_tam"]["relations"]:
        r["expected"] = "allow"
    rid, src, dst, _ = CASES[case]
    files["after"] = deepcopy(files["before"])
    after = files["after"]["items"]
    policy, = [p for p in after if p["metadata"]["name"] == "app-" + dst]
    policy["spec"]["ingress"][0]["from"].append({"podSelector": {"matchLabels": {"app": src}}})
    files["static_labels"][rid] = "over-permission"
    files["plan"] = plan_relations(tam, before, after, tam)
    return files
