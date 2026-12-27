"""Transfer only pinned selector values into the disposable synthetic application."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import time

from netpolguard.probe_planner.relation_pilot import plan_relations
from scripts.run_synthetic_lab import Trial, steps, CONFIG, read, save, check
from scripts.synthetic_lab import generate, verify, helper

CASES = ("target-only", "target-retained", "peer")


def inputs(case):
    check(case in CASES, case)
    files = dict(generate(False))["unchanged"]
    origin = read(Path(__file__).resolve().parents[1] / "docs/experiments/rq1-selector-transfer.json")
    operator = "M08" if case == "peer" else "M01"
    example, = [x for x in origin["examples"] if x["operator"] == operator]
    selector = example["selector"]
    check(selector == {"matchLabels": {"app": "my-test1" if case == "peer" else "nontest"}}, operator)
    files["source"] = {k: v for k, v in example.items() if k != "results"}
    tam = files["tam"]
    before = files["before"]["items"]
    alpha = next(x for x in before if x["kind"] == "NetworkPolicy" and x["metadata"]["name"].endswith("-one"))
    if case == "target-retained":
        retained = deepcopy(alpha)
        retained["metadata"]["name"] = "retain-witness"
        retained["spec"]["ingress"] = retained["spec"]["ingress"][1:]
        before.append(retained)
    files["after"] = deepcopy(files["before"])
    after = files["after"]["items"]
    spec = after[before.index(alpha)]["spec"]
    if case == "peer":
        spec["ingress"][0]["from"][0]["podSelector"] = selector
    else:
        spec["podSelector"] = selector
    files["plan"] = plan_relations(tam, before, after, tam)
    expected = {r["id"]: r["expected"] for r in tam["relations"]}
    sentinel = helper("sentinel", files["controls"]["sentinel"]["namespace"])
    verify(before, tam, sentinel, expected)
    prediction = {r["id"]: ("allow" if case == "target-only" else "deny")
                  if r["destination"] == "alpha" else r["expected"] for r in tam["relations"]}
    verify(after, tam, sentinel, prediction)
    files["static_labels"] = {k: "match" if v == expected[k] else
                              "over-permission" if v == "allow" else "under-permission"
                              for k, v in prediction.items()}
    return files


if __name__ == "__main__":
    case, output, config = sys.argv[1:]
    root = Path(output)
    files = inputs(case)
    sequence = list(steps(files))
    root.mkdir()
    for name, obj in files.items():
        save(root / (name + ".json"), obj)
    save(root / "sequence.json", sequence)
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    save(root / "run.json", dict(commit=sha, started=time.time(), config=CONFIG))
    Trial(root, files, Path(config).resolve(strict=True)).execute(sequence)
