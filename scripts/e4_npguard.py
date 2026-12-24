"""Static cross-check of frozen E4 inputs. No proposal generation or runtime."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from scripts.compare_npguard_ticket import analyzer
from scripts.e4_input_check import FROZEN, ROOT, apply_mutation, check, digest, generate, read


def compare(app, tam, case, predictions):
    excluded = sorted(r["id"] for r in tam["relations"] if r["source"] == r["destination"])
    ids = {r["id"] for r in tam["relations"]} - set(excluded)
    expected = case["preliminaryDrift"]
    check(set(predictions) <= {app + "/" + k for k in ids}, "Unexpected prediction")
    observed = {k.split("/", 1)[1]: v for k, v in predictions.items()}
    differences = {k: [expected.get(k, "match"), observed.get(k, "match")]
                   for k in sorted(ids) if expected.get(k) != observed.get(k)}
    return dict(case=case["id"], compared=len(ids), excluded=excluded,
                uncoveredDrift=sorted(set(expected) - ids), predictedDrift=observed,
                differences=differences, afterSha256=case["afterSha256"])


def extra_source(binary, dest, evidence, common, base, tam, group):
    from scripts.project_probe_identity import WORKLOAD, analyze, compare as project, source
    r, = [r for r in tam["relations"] if r["id"] == "r008"]
    check(r["source"] == r["destination"] == WORKLOAD and r["port"] == 8080 and
          r["protocol"] == "TCP" and r["expected"] == "allow", "Unexpected relation")
    ev = read(evidence)
    check(ev["status"] == "complete", "Source record incomplete")
    observations = {}
    for case in [None, *group["cases"]]:
        key = case["afterSha256"] if case else "teastore-base"
        policies = apply_mutation(base, case["mutation"]) if case else base
        docs = common + policies
        pod = source(docs, ev)
        original = read(dest / key / "connections.json")
        expanded = analyze(binary.resolve(), dest / ("probe-" + key), [*docs, pod])
        observations[case["id"] if case else "baseline"] = project(original, expanded, pod)
    return dict(sourceSha256=sha256(evidence.read_bytes()).hexdigest(), labels=observations)


def run(binary, dest, evidence):
    start = datetime.now(timezone.utc).isoformat()
    binary_hash = sha256(binary.read_bytes()).hexdigest()
    check(binary_hash == read(ROOT.parent / "docs/experiments/npguard-ticket.json")["binarySha256"], "Binary")
    frozen = read(FROZEN)
    check(frozen == generate(), "Candidate set changed")
    dest.mkdir()
    results = []
    for group in frozen["applications"]:
        app = group["application"]
        folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                         else "extended-candidates-v2/" + app)
        tam = read(folder / "tam.json")
        common = read(folder / "app.json")["items"] + read(folder / "control-policies.json")["items"]
        base = read(folder / "baseline.json")["items"]
        analyze = analyzer(binary.resolve(), dest, app, common, {"static": tam})
        check(not analyze(app + "-base", base)["static"], "Baseline mismatch")
        for case in group["cases"]:
            changed = apply_mutation(base, case["mutation"])
            check(digest(changed) == case["afterSha256"], "Mutation mismatch")
            predictions = analyze(case["afterSha256"], changed)["static"]
            results.append(compare(app, tam, case, predictions))
        if app == "teastore":
            supplementary = extra_source(binary, dest, evidence, common, base, tam, group)
    check(len(results) == len({r["case"] for r in results}) == 30, "Coverage")
    report = dict(start=start, finish=datetime.now(timezone.utc).isoformat(),
                  commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                  scriptSha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  binarySha256=binary_hash, frozenSha256=sha256(FROZEN.read_bytes()).hexdigest(),
                  runtimeExecuted=False, evaluationEligible=False, cases=results, simulatedR008=supplementary)
    (dest / "summary.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf8")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
