from scripts.single_node_scale import load, ROOT
from scripts.run_ticket_slice import plan_relations, read, deepcopy, check
from scripts.prepare_s2 import apply_mutation, digest, tam_digest


def other(app, hosts, cross, *, mutation="peer-mismatch"):
    check(mutation in ("peer-mismatch", "extra-peer", "equivalent-peer"), mutation)
    check(len(hosts) == 3 and len(set(hosts)) == 3, "Distinct workers")
    check(app in ("teastore", "online-boutique"), app)
    m, t, c = load(app, 1)
    folder = ROOT / "extended-candidates-v2" / app
    base = read(folder / "baseline.json")["items"]
    helpers = read(folder / "control-policies.json")["items"]
    (sentinel,) = [i for i in helpers if i["metadata"]["name"] == "npg-sentinel-ingress"]
    (case,) = [i for i in read(folder / "cases.json") if i["id"] == mutation]
    check(digest(base) == case["baselineSha256"] and tam_digest(t) == case["tamSha256"], "baseline")
    changed = apply_mutation(deepcopy(base), case["mutation"])
    check(digest(changed) == case["afterSha256"], "mutation")
    rid = "r010" if app == "teastore" else "r008"
    if mutation != "peer-mismatch":
        rid = "r015" if app == "teastore" else "r017"
    labels = case["expected"]["labels"]
    check(set(labels) == {r["id"] for r in t["relations"]}, "Incomplete labels")
    (target,) = [r for r in t["relations"] if r["id"] == rid]
    ns = sentinel["metadata"]["namespace"]
    namespace = dict(
        apiVersion="v1",
        kind="Namespace",
        metadata=dict(name=ns, labels={"zone": ns, "netpolguard-lab": "rq-single"}),
    )
    idx = 0
    for i in m["items"]:
        check(i["metadata"]["namespace"] == ns, "namespace")
        if i["kind"] != "Deployment":
            continue
        name = i["metadata"]["name"]
        check(i["spec"]["replicas"] == 1, "replicas")
        pos = idx % 3
        idx += 1
        if name == target["source"]:
            pos = 0
        if name == target["destination"]:
            pos = int(cross)
        i["spec"]["template"]["spec"]["nodeSelector"] = {"kubernetes.io/hostname": hosts[pos]}

    def bundle(p):
        return dict(apiVersion="v1", kind="List", items=[namespace, *m["items"], *p])

    before, after = bundle(helpers + base), bundle(helpers + changed)
    opent = deepcopy(t)
    for r in opent["relations"]:
        r["expected"] = "allow"
    plan = plan_relations(t, before["items"], after["items"], t)
    return dict(
        tam=t,
        open_tam=opent,
        controls=c,
        plan=plan,
        static_labels=deepcopy(labels),
        opened=bundle([sentinel]),
        before=before,
        after=after,
    )
