"""Prepare Train Ticket development requests without exposing reference repairs."""
import argparse
from tempfile import TemporaryDirectory
from pathlib import Path

from netpolguard.remediation.core import digest, model_request
from netpolguard.remediation.local import generate, exchange, endpoint_url
from scripts.audit_remediation_history import drift
from scripts.rq3_ticket_rules import DOCS, FIRST, DIGEST, check, initial, read, resource_key, save, target, unpack

FROZEN = DOCS / "rq3-ticket-inputs.json"
MODEL = "qwen3:4b"
MODEL_DIGEST = "359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7"


def prepare(archives, dest):
    reference = read(DOCS / "rq3-ticket-rules.json")
    check(reference["archiveSha256"] == DIGEST and reference["archive"] == FIRST, "Archive")
    seen, rows = set(), []
    dest.mkdir()
    with TemporaryDirectory() as tmp:
        unpack(archives / FIRST, Path(tmp), DIGEST)
        for (_, case, order, folder), ref in zip(initial.trials(), reference["trials"], strict=True):
            check((case, order, folder) == (ref["case"], ref["first"], ref["run"]), "Trial order")
            if case in seen:
                continue
            seen.add(case)
            src = Path(tmp) / folder / "trial"
            tam = read(src / "tam.json")
            oam = read(src / "reference/synthetic/oam.json")
            before, after = [read(src / (name + ".json"))["items"] for name in ("before", "after")]
            key = target(before, after)
            current, = [p for p in after if resource_key(p) == key]
            alerts = drift(tam, oam)
            check(key == ref["policy"] and alerts == ref["observed"] and digest(tam) == ref["tamSha256"]
                  and digest(oam) == ref["oamSha256"], "Rule inputs")
            row = dict(case=case, run=folder, tamSha256=digest(tam), oamSha256=digest(oam),
                       policySha256=digest(current), alerts=alerts)
            rows.append(row)
            if not alerts:
                row["skip"] = "control"
                continue
            rid = min(alerts)
            try:
                request = model_request(tam, oam, current, rid, group_missing=len(alerts) > 1)
            except ValueError as exc:
                if str(exc) != "Grouped repair requires 2..16 alerts and an empty ingress policy":
                    raise
                row["skip"] = "unsupported-nonempty-group"
                continue
            row.update(target=rid, requestSha256=digest(request))
            (dest / case).mkdir()
            for name, data in (("tam", tam), ("oam", oam), ("policy", current), ("request", request)):
                save(dest / case / (name + ".json"), data)
    save(dest / "manifest.json", dict(archiveSha256=DIGEST, model=MODEL, contextTokens=8192,
                                     evaluationEligible=False, cases=rows))


def verify(packet):
    frozen = read(FROZEN)
    check(read(packet / "manifest.json") == frozen, "Packet differs")
    jobs = []
    for row in frozen["cases"]:
        if "skip" in row:
            continue
        values = []
        for name in ("tam", "oam", "policy", "request"):
            data = read(packet / row["case"] / (name + ".json"))
            check(digest(data) == row[name + "Sha256"], "Changed " + name)
            values.append(data)
        tam, oam, policy, request = values
        args = (tam, oam, policy, row["target"])
        check(model_request(*args, group_missing=len(row["alerts"]) > 1) == request, "Prompt changed")
        jobs.append((row, args))
    return jobs


def infer(packet, out, endpoint):
    jobs = verify(packet)
    url = endpoint_url(endpoint)
    installed, = [m for m in exchange(url, "/api/tags")["models"] if m["name"] == MODEL]
    check(installed["digest"] == MODEL_DIGEST, "Unexpected Qwen3 version")
    out.mkdir()
    save(out / "model.json", installed)
    for row, args in jobs:
        result = generate(*args, MODEL, url, out / row["case"], context_tokens=8192, expected_digest=MODEL_DIGEST,
                          group_missing=len(row["alerts"]) > 1)
        check(result.get("modelDigest") == installed["digest"], "Model changed or unavailable")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--infer-local", action="store_true")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11439")
    args = parser.parse_args()
    if args.infer_local:
        infer(args.source, args.output, args.endpoint)
    else:
        prepare(args.source, args.output)
