"""Offline replay of classification and rule remediation after consistent input changes."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
from zipfile import ZipFile

from netpolguard.diff import compare
from netpolguard.oam import tam_digest, validate_oam
from netpolguard.remediation.core import digest, propose_rule
from scripts.rq3_stage_audit import TARGETS, read, require, summarize
from scripts.s2_rename import alias, labels, remap, rename_tam, shift_port


def policy_copy(original, names, ports):
    result = remap(original) if names else deepcopy(original)
    if names:
        meta = result["metadata"]
        meta.update(namespace=alias("ns", meta["namespace"]), name=alias("obj", meta["name"]))
    if ports:
        for rule in result["spec"]["ingress"]:
            for item in rule["ports"]:
                item["port"] = shift_port(item["port"])
    return result


def replay(tam, oam, before, target, direction, pin, names, ports):
    require(not validate_oam(oam, tam), "Invalid source")
    original = propose_rule(tam, oam, before, target)
    require(digest(original["after"]) == pin, "Original rule patch differs")
    mapped = rename_tam(tam) if names else deepcopy(tam)
    if ports:
        for relation in mapped["relations"]:
            relation["port"] = shift_port(relation["port"])
    obs = deepcopy(oam)
    obs["metadata"]["tamSha256"] = tam_digest(mapped)
    obs["metadata"]["runId"] = "offline-remap"
    for probe in obs["plan"]:
        if names:
            probe["relationId"] = alias("edge", probe["relationId"])
            for endpoint in (probe["source"], probe["destination"]):
                endpoint.update(namespace=alias("ns", endpoint["namespace"]),
                                labels=labels(endpoint["labels"]), pod=alias("pod", endpoint["pod"]))
        if ports:
            probe["port"] = shift_port(probe["port"])
    require(not validate_oam(obs, mapped), "Mapped observation invalid")
    key = alias("edge", target) if names else target
    actual = {r["relationId"]: r["classification"] for r in compare(mapped, obs)["relations"]}
    expected = {r["id"]: direction if r["id"] == key else "match" for r in mapped["relations"]}
    require(key in expected and actual == expected, "Classification changed")
    patch = propose_rule(mapped, obs, policy_copy(before, names, ports), key)
    require(patch["after"] == policy_copy(original["after"], names, ports), "Rule changed")
    return dict(names=names, ports=ports, relations=len(expected), target=key,
                direction=direction, patch=digest(patch["after"]))


def audit(archive):
    pins = read("gemini-pins")
    rules = summarize()["rule"]["patchByCase"]
    results = {}
    for case, (target, direction, count) in TARGETS.items():
        def load(path):
            suffix = "/" + case + "-" + pins[case]["patch"] + "/" + path + ".json"
            name, = [n for n in archive.namelist() if n.endswith(suffix)]
            return json.loads(archive.read(name))
        tam = load("tam")
        obs = load("reference/synthetic/oam")
        policy = load("proposal")["before"]
        require(len(tam["relations"]) == count, "Scope")
        results[case] = [replay(tam, obs, policy, target, direction, rules[case], names, ports)
                         for names, ports in [(True, False), (False, True), (True, True)]]
    return results


if __name__ == "__main__":
    path = Path(sys.argv[1])
    require(sha256(path.read_bytes()).hexdigest() ==
            '3f70932754055f715d55c48838a0ba3727d981de05e240a4d9be2e6fc2a62838', 'Input archive')
    with ZipFile(path) as package:
        print(json.dumps(audit(package), indent=2))
