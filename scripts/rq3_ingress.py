"""Compare the two historical development patches in a restricted ingress fragment."""
import json
from pathlib import Path
import sys

from scripts.replay_rq3_same_input import run, read, check, validate_proposal


def grants(policy):
    """For validated policies only. Preserve destination even for empty ingress."""
    def app(selector):
        check(set(selector) == {"matchLabels"} and set(selector["matchLabels"]) == {"app"},
              "Only exact app labels supported")
        return selector["matchLabels"]["app"]

    spec = policy["spec"]
    check(set(spec) == {"policyTypes", "podSelector", "ingress"} and
          spec["policyTypes"] == ["Ingress"], "Unsupported directions")
    pairs = set()
    for rule in spec["ingress"]:
        check(set(rule) == {"from", "ports"} and rule["from"] and rule["ports"], "Unbounded rule")
        for peer in rule["from"]:
            check(set(peer) == {"podSelector"}, "Only local peers supported")
            for port in rule["ports"]:
                check(set(port) == {"port", "protocol"} and port["protocol"] == "TCP" and
                      type(port["port"]) is int, "Only numbered TCP ports supported")
                pairs.add((app(peer["podSelector"]), port["port"]))
    return dict(namespace=policy["metadata"]["namespace"], destinationApp=app(spec["podSelector"]),
                sourceAppTcpPort=[list(pair) for pair in sorted(pairs)])


def audit(data):
    history = run(data)["cases"]
    rows = {}
    for case, record in history.items():
        check(record["sameAsHistoricalRule"], "Rule changed during replay")
        policies = {}
        for method in ("model", "rule"):
            path = data / method / (case + "-verified")
            before, after = validate_proposal(read(path / "proposal.json"), read(path / "tam.json"))
            policies[method] = grants(after)
        rows[case] = dict(before=grants(before), after=policies,
                          identicalPolicy=record["samePolicy"],
                          equalIngress=policies["model"] == policies["rule"])
    return dict(runtimeExecuted=False, modelExecuted=False, cases=rows)


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
