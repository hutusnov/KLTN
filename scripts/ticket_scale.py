"""Scale the stateless dashboard while keeping its intended calls fixed."""
from copy import deepcopy

from scripts.run_ticket_slice import check, inputs, plan_relations

DASHBOARD = "ts-ui-dashboard"
SIZES = {"scale-10": 10, "scale-25": 25, "scale-50": 50}


def scaled(case):
    files = inputs("peer-mismatch")
    for stage in ("opened", "before", "after"):
        items = deepcopy(files[stage]["items"])
        files[stage]["items"] = items
        deploy, = [d for d in items if d["kind"] == "Deployment" and d["metadata"]["name"] == DASHBOARD]
        deploy["spec"]["replicas"] = SIZES[case] - 5
        container, = deploy["spec"]["template"]["spec"]["containers"]
        container["resources"]["requests"] = dict(cpu="5m", memory="32Mi")
    tam = files["tam"]
    files["plan"] = plan_relations(tam, files["before"]["items"], files["after"]["items"], tam)
    check(files["plan"]["selected"] == ["r110", "r150"], "Unexpected scope")
    return files
