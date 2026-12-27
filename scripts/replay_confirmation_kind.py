"""Replay the endpoint confirmation matrix, including offline negative controls."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.audit_cli_confirmation import audit, check, read, same_context, save

RUN = "50677535993"
COMMIT = "fb7c43e191d13497d41c5383029f8195823a31ab"


def controls(first, second):
    check(same_context(first, second), "Unexpected initial context")
    tested = {}
    for group, pod in (("application", next(iter(second["originalInventory"].values()))[0]),
                       ("control", second["controlInventory"][0])):
        copy = deepcopy(second)
        for stage in ("barrierBefore", "barrierAfter"):
            endpoint, = [ep for node in copy[stage] for ep in node["endpoints"]
                         if ep["podUID"] == pod["uid"]]
            endpoint["identity"] += 1
        check(copy["barrierBefore"] == copy["barrierAfter"], "Unstable fixture")
        tested[group] = same_context(first, copy)
        check(not tested[group], "Changed identity accepted")
    return tested


def replay(folder):
    cases = {}
    for scenario in ("cli", "unreported"):
        for layout in ("single", "split"):
            key = scenario + "-" + layout
            archive = folder / f"NetPolGuard-confirmation-{key}-{RUN}-1.zip"
            with TemporaryDirectory() as tmp, ZipFile(archive) as z:
                z.extractall(tmp)
                root = Path(tmp) / "trial"
                result = audit(root, layout == "split", scenario == "unreported")
                check(result["commit"] == COMMIT and result == read(root.parent / "checked.json"), key)
                a, b = [read(root / "confirmation" / x / "evidence.json") for x in ("selected", "full")]
                cluster = read(root / "cluster.json")
                cases[key] = dict(sha256=sha256(archive.read_bytes()).hexdigest(),
                                  kubernetes=cluster["server"]["serverVersion"]["gitVersion"],
                                  cilium=cluster["cilium"]["spec"]["template"]["spec"]["containers"][0]["image"],
                                  nodes=len(cluster["nodes"]["items"]), measured=result,
                                  offlineSameContextAfterIdentityChange=controls(a, b))
    return dict(run=RUN, cases=cases)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
