"""Read a Helm render from stdin. No API access or resource creation."""
import sys
import yaml

EXPECTED = {"ipam": "kubernetes", "routing-mode": "tunnel", "tunnel-protocol": "vxlan",
            "kube-proxy-replacement": "false", "enable-hubble": "true"}


def verify(documents):
    items = {}
    for doc in documents:
        if not doc or doc["kind"] not in ("ConfigMap", "Deployment", "DaemonSet"):
            continue
        key = doc["kind"], doc["metadata"]["name"]
        if key in items or doc["metadata"].get("namespace") != "kube-system":
            raise ValueError(key)
        items[key] = doc
    config = items["ConfigMap", "cilium-config"]["data"]
    for name, value in EXPECTED.items():
        if config.get(name) != value:
            raise ValueError(name)
    for kind, names in (("DaemonSet", ["cilium", "cilium-envoy"]),
                        ("Deployment", ["cilium-operator", "hubble-relay"])):
        for name in names:
            spec = items[kind, name]["spec"]
            if kind == "Deployment" and spec.get("replicas") != 1:
                raise ValueError(name)
            if not spec["template"]["spec"]["containers"]:
                raise ValueError(name)
    return {name: config[name] for name in EXPECTED}


if __name__ == "__main__":
    print(verify(yaml.safe_load_all(sys.stdin)))
