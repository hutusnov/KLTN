"""Build two unlabeled RQ1 review packets from the pinned application inputs."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from scripts.prepare_s2 import ROOT, SIZES, apply_mutation, digest, read, check


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").replace("\n", "\r\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    return hashlib.sha256(raw).hexdigest()


def package(dest):
    dest.mkdir()
    slots = ("slot-1", "slot-2")
    for app in SIZES["small"]:
        src = ROOT / "extended-candidates-v2" / app
        out = dest / "inputs" / app
        files = {k + ".json": read(src / (k + ".json")) for k in
                 ("app", "baseline", "control-policies", "controls", "tam")}
        cases = []
        for i, spec in enumerate(read(src / "cases.json"), 1):
            key = f"case-{i:02}"
            items = apply_mutation(files["baseline.json"]["items"], spec["mutation"])
            check(digest(items) == spec["afterSha256"], key)
            files[key + "/after.json"] = dict(apiVersion="v1", kind="List", items=items)
            cases.append(dict(caseId=key, apiValid=None, category=None,
                              independentLabels={r["id"]: None for r in files["tam.json"]["relations"]},
                              reasoning=None, uncertainties=None))
        check(len(cases) == 9, app)
        manifest = {name: write(out / name, files[name]) for name in sorted(files)}
        sha = write(out / "input-hashes.json", manifest)
        for slot in slots:
            write(dest / "forms" / slot / (app + ".json"), dict(application=app, reviewer=None,
                  reviewedAt=None, priorExposureToCandidateLabels=None, inputManifestSha256=sha,
                  baselineMatchesIntent=None, baselineReasoning=None, cases=cases,
                  decision="pending", evaluationEligible=False))
    for slot in slots:
        with ZipFile(dest / (slot + ".zip"), "x", compression=ZIP_DEFLATED) as archive:
            for folder in (dest / "inputs", dest / "forms" / slot):
                for path in sorted(folder.rglob("*.json")):
                    archive.write(path, path.relative_to(dest))
            page = Path(__file__).with_name("rq1_review.html").read_text(encoding="utf8")
            for app in SIZES["small"]:
                folder = dest / "inputs" / app
                template = read(dest / "forms" / slot / (app + ".json"))
                files = {k: read(folder / k) for k in read(folder / "input-hashes.json")}
                payload = json.dumps(dict(slot=slot, template=template, files=files)).replace("<", r"\u003c")
                archive.writestr(app + ".html", page.replace("__PAYLOAD__", payload))
            archive.write(ROOT.parent / "research-design/rq1-review.md", "README.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    package(parser.parse_args().destination)
