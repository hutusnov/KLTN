"""EKS-only entry point for the frozen single-ingress bundles on Cilium 1.20.5."""
import json
import runpy
from pathlib import Path
from netpolguard.runtime import dedicated
from netpolguard.runtime.core import require


def expected_rule(policy):
    meta, spec = policy["metadata"], policy["spec"]
    require(spec.get("policyTypes") == ["Ingress"] and len(spec.get("ingress", [])) == 1,
            "Expected one ingress rule only")
    translated = dedicated.translate(policy)
    entries = translated["ingress"]
    peers = []
    for entry in entries:
        peer = entry["fromEndpoints"][0]
        if peer:
            peer["matchLabels"]["k8s:io.cilium.k8s.policy.cluster"] = "default"
        peers.append(peer)
    labels = {"derived-from": "NetworkPolicy", "name": meta["name"],
              "namespace": meta["namespace"], "uid": meta["uid"]}
    return {
        "Tier": 200, "Priority": 0, "Authentication": None, "Log": {},
        "Subject": translated["endpointSelector"], "L3": peers,
        "L4": entries[0].get("toPorts"),
        "Labels": [{"key": "io.cilium.k8s.policy." + k, "value": v, "source": "k8s"}
                   for k, v in labels.items()],
        "DefaultDeny": True, "Verdict": 0, "Ingress": True, "Node": False,
    }


def imported_matches(repository, policies):
    # Cilium 1.20 emits one rule per ingress peer, including duplicates.
    expected = []
    for policy in policies:
        rule = expected_rule(policy)
        expected.extend(dict(rule, L3=[peer]) for peer in rule["L3"])
    actual = json.loads(repository["policy"])
    def encode(rules):
        return json.dumps(dedicated.canonical(rules), sort_keys=True)
    require(encode(actual) == encode(expected), "Cilium 1.20 rules differ from Kubernetes snapshot")


def attach_names(endpoints, resources, pods):
    from copy import deepcopy
    result = deepcopy(endpoints)
    for pod in pods:
        ns, name = pod["namespace"], pod["name"]
        rows = [r for r in resources if r["metadata"]["namespace"] == ns
                and r["metadata"]["name"] == name]
        require(len(rows) == 1, "Missing or ambiguous CEP")
        meta = rows[0]["metadata"]
        refs = [ref for ref in meta.get("ownerReferences", []) if ref.get("kind") == "Pod"]
        require(not meta.get("deletionTimestamp") and len(refs) == 1 and
                refs[0]["uid"] == pod["uid"] and refs[0]["name"] == name, "CEP owner mismatch")
        cep = rows[0]["status"]
        matches = [e for e in result if e["id"] == cep["id"]]
        require(len(matches) == 1, "CEP endpoint ID mismatch")
        status = matches[0]["status"]
        require(cep["state"] == "ready" and cep["identity"]["id"] == status["identity"]["id"],
                "CEP identity or state mismatch")
        for snapshot in (status, cep):
            require(any(a.get("ipv4") == pod["ip"] for a in snapshot["networking"]["addressing"]),
                    "CEP IP mismatch")
        ext = status["external-identifiers"]
        full = ns + "/" + name
        require(ext.get("pod-name", full) == full, "Conflicting endpoint name")
        ext["pod-name"] = full
    return result


original_barrier = dedicated.barrier


def barrier(client, frozen, pods):
    require(len({p["node"] for p in pods}) == 1, "Single node EKS only")

    class View:
        def run(self, args):
            data = client.run(args)
            if args[-4:] == ["endpoint", "list", "-o", "json"]:
                resources = client.run(["get", "ciliumendpoints", "-A", "-o", "json"])["items"]
                return attach_names(data, resources, pods)
            return data
    return original_barrier(View(), frozen, pods)



if __name__ == "__main__":
    import sys
    from target import verified_client
    output = Path(sys.argv[sys.argv.index("--output")+1])
    client = verified_client(output.parent)
    require(sys.argv[sys.argv.index("--context")+1] == client.prefix[2] and
            Path(sys.argv[sys.argv.index("--kubeconfig")+1]) == Path(client.prefix[4]), "Wrong target")
    dedicated.barrier = barrier
    dedicated.imported_matches = imported_matches
    runpy.run_path("scripts/run_s4_experiment.py", run_name="__main__")
