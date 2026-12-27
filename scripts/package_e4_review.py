"""Export unlabeled E4 materials. Never copy model predictions into a review form."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.prepare_e4_candidates import APPS, ROOT, digest, generate
from scripts.score_single_node import check, read

FROZEN = ROOT.parent / "research-design/e4-candidates.json"


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(out):
    cohort = read(FROZEN)
    check(cohort == generate(), "E4 input drift")
    out.mkdir()
    mapping = {}
    for app, group in zip(APPS, cohort["applications"], strict=True):
        check(group["application"] == app, app)
        folder = ROOT / ("applications/train-ticket/generated" if app == "train-ticket"
                         else "extended-candidates-v2/" + app)
        inputs = out / "inputs" / app
        hashes = {}
        for name in ("baseline", "tam", "control-policies"):
            hashes[name + ".json"] = write(inputs / (name + ".json"), read(folder / (name + ".json")))
        labels = [{"name": obj["metadata"]["name"], "namespace": obj["metadata"]["namespace"],
                   "labels": obj["spec"]["template"]["metadata"]["labels"]}
                  for obj in read(folder / "app.json")["items"] if obj["kind"] == "Deployment"]
        hashes["labels.json"] = write(inputs / "labels.json", labels)
        relations = [r["id"] for r in read(folder / "tam.json")["relations"]]
        cases = []
        for pos, record in enumerate(sorted(group["cases"], key=lambda x: digest(x["mutation"])), 1):
            key = f"E4-{pos:02}"
            mapping[app + "/" + key] = record["id"]
            hashes[key + ".json"] = write(inputs / (key + ".json"), record["mutation"])
            cases.append(dict(caseId=key, category="", apiValid=None, reasoning="", uncertainties="",
                              independentLabels=dict.fromkeys(relations)))
        manifest = write(inputs / "input-hashes.json", hashes)
        form = dict(application=app, inputManifestSha256=manifest, reviewer="", reviewedAt="",
                    priorExposureToCandidateLabels=None, baselineMatchesIntent=None,
                    baselineReasoning="", evaluationEligible=False, cases=cases)
        for slot in ("slot-1", "slot-2"):
            write(out / "forms" / slot / (app + ".json"), form)
    write(out / "coordinator-map.json", mapping)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
