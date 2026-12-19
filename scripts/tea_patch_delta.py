"""Compare the bounded grants with the original policy for all TeaStore deployments."""
from pathlib import Path
import hashlib
import sys

from scripts.project_probe_identity import analyze, source, permits, DOCS, check, read, save


def grants(rows, docs):
    dst = "kltn-s4-teastore/teastore-recommender[Deployment]"
    sources = {o["metadata"]["name"] for o in docs if o["kind"] == "Deployment"}
    result = set()
    for name in sources:
        src = ("kltn-s4-teastore/check-source[Pod]" if name == "teastore-recommender"
               else "kltn-s4-teastore/" + name + "[Deployment]")
        check(any(r["src"] == src for r in rows), "Missing source")
        connections = [r["conn"] for r in rows if r["src"] == src and r["dst"] == dst]
        check(len(connections) <= 1, "Duplicate pair")
        if connections and permits(connections[0], 8080):
            result.add(name)
    return result


def run(binary, root, patches, dest):
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    check(sha == read(DOCS / "npguard-ticket.json")["binarySha256"], "Binary changed")
    check(read(patches / "screens.json") == read(DOCS / "tea-patch-screens.json"), "Different inputs")
    evidence = read(root / "reference/synthetic/evidence.json")
    before = read(root / "before.json")["items"]
    fault = read(root / "after.json")["items"]
    pod = source(fault, evidence)
    dest.mkdir()

    def project(name, docs):
        return grants(analyze(binary, dest / name, [*docs, pod]), docs)

    base = project("baseline", before)
    rows = {}
    from netpolguard.remediation.snapshot import assess
    from netpolguard.diff import compare
    tam = read(root / "tam.json")
    oam = read(root / "reference/synthetic/oam.json")
    measured = compare(tam, oam)["relations"]
    scope = {r["source"]: r for r in measured if r["destination"] == "teastore-recommender"
             and r["port"] == 8080 and r["protocol"] == "TCP"}
    check(len(scope) == 3, "Unexpected scope")
    for key in ("r008", "r013", "both"):
        p = read(patches / (key + ".json"))
        verdict = assess(tam, oam, evidence, p)
        check(verdict == read(patches / "screens.json")[key], "Screen mismatch")
        check(fault.count(p["before"]) == 1, "Unexpected mutation")
        active = project(key, [p["after"] if o == p["before"] else o for o in fault])
        drift = sorted(r["relationId"] for name, r in scope.items()
                       if (name in active) != (r["expected"] == "allow"))
        check(drift == sorted(verdict["remainingAlerts"] + verdict["newAlerts"]), "Disagreement")
        rows[key] = dict(drift=drift, lostOutsideTam=sorted(base - active - scope.keys()),
                         addedOutsideTam=sorted(active - base - scope.keys()))
    save(dest / "delta.json", dict(runtimeExecuted=False, binarySha256=sha,
                                   baselineSources=sorted(base), comparisons=rows))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
