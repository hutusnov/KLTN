"""One local inference per eligible archived small case, never apply a patch."""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from netpolguard.remediation.core import digest, model_request
from netpolguard.remediation.local import generate, endpoint_url
from scripts.audit_remediation_history import drift
from scripts.prepare_s2 import ROOT, check, prepare, read, resource_key, save


def inputs(root):
    plan = prepare("small")
    rows = read(ROOT.parent / "docs/experiments/rq3-rule-replay.json")["cases"]
    check(len(rows) == 18, "Missing reference")
    for i, row in enumerate(rows):
        folder = root / f"case{i:02d}"
        order = read(folder / "order.json")
        check(order == plan["schedule"][i] and order["key"] == row["case"], "Changed schedule")
        case = plan["cases"][row["case"]]
        docs = read(folder / "after.json")
        check(docs == case["after"], "Changed policy set")
        app = case["app"]
        data = folder / "full-matrix" / app
        tam, oam = read(data / "tam.json"), read(data / "oam.json")
        check(tam == plan["inputs"][app]["tam"] and digest(oam) == row["oamSha256"], "Changed input")
        alerts = drift(tam, oam)
        check({app + "/" + k: v for k, v in alerts.items()} == row["observed"], "Changed drift")
        current = [x for x in docs if resource_key(x) == case["resource"]]
        check(len(current) <= 1 and len(alerts) <= 1, "Ambiguous input")
        yield folder.name, row, tam, oam, current, alerts


def prepare_requests(trials, dest):
    dest.mkdir()
    rows = []
    for name, row, tam, oam, current, alerts in trials:
        item = dict(folder=name, case=row["case"], rule=row["status"], tamSha256=digest(tam),
                    oamSha256=digest(oam))
        if not alerts or not current:
            item["skip"] = "control" if not alerts else "absent-policy"
        else:
            item["beforeSha256"] = digest(current[0])
            target, = alerts
            try:
                request = model_request(tam, oam, current[0], target)
            except ValueError as exc:
                if str(exc) != "Broad or unsupported rule":
                    raise
                item["skip"] = "unsupported-rule"
            else:
                item.update(target=target, requestSha256=digest(request))
                folder = dest / name
                folder.mkdir()
                for filename, value in (("tam", tam), ("oam", oam), ("policy", current[0]), ("request", request)):
                    save(folder / (filename + ".json"), value)
        rows.append(item)
    save(dest / "manifest.json", dict(modelExecuted=False, runtimeExecuted=False, cases=rows))
    return rows


def verified_packet(root):
    docs = ROOT.parent / "docs/experiments"
    manifest = read(docs / "rq3-local-inputs.json")
    check(read(root / "manifest.json") == manifest, "Packet manifest changed")
    reference = read(docs / "rq3-rule-replay.json")["cases"]
    jobs = []
    for item, ref in zip(manifest["cases"], reference, strict=True):
        check((item["case"], item["rule"], item["oamSha256"]) ==
              (ref["case"], ref["status"], ref["oamSha256"]), "Rule reference mismatch")
        if "skip" in item:
            jobs.append((item, None))
            continue
        folder = root / item["folder"]
        tam, oam, policy, request = (read(folder / (k + ".json")) for k in ("tam", "oam", "policy", "request"))
        for obj, key in ((tam, "tam"), (oam, "oam"), (policy, "before"), (request, "request")):
            check(digest(obj) == item[key + "Sha256"], f"{folder.name}: changed {key}")
        target = item["target"]
        check(model_request(tam, oam, policy, target) == request, "Request generator changed")
        jobs.append((item, (tam, oam, policy, target)))
    check(len(jobs) == 18 and sum(args is not None for _, args in jobs) == 12, "Incomplete packet")
    return jobs


def run(root, dest, endpoint, prepare_only=True, packet=False):
    url = endpoint_url(endpoint)
    if not packet and prepare_only:
        return prepare_requests(list(inputs(root)), dest)
    if packet:
        jobs = verified_packet(root)
    else:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "packet"
            prepare_requests(list(inputs(root)), path)
            jobs = verified_packet(path)
    dest.mkdir()
    results = []
    for row, args in jobs:
        name = row["folder"]
        item = dict(row, started=datetime.now(timezone.utc).isoformat())
        if args and not prepare_only:
            try:
                item["local"] = generate(*args, "qwen3:4b", url, dest / name, context_tokens=8192)
            except ValueError as exc:
                item["rejected"] = str(exc)
        item["finished"] = datetime.now(timezone.utc).isoformat()
        save(dest / (name + ".json"), item)
        print(name, row["case"], item.get("skip") or item.get("rejected") or
              item.get("local", {}).get("status", "input-verified"), flush=True)
        results.append(item)
    save(dest / "summary.json", dict(cases=results, independentEvaluation=False,
                                     verificationOnly=prepare_only, runtimeExecuted=False))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--endpoint", default="http://127.0.0.1:11439")
    parser.add_argument("--infer-local", action="store_true")
    parser.add_argument("--packet", action="store_true", help="Read extracted frozen RQ3 inputs")
    args = parser.parse_args()
    run(args.root, args.dest, args.endpoint, prepare_only=not args.infer_local, packet=args.packet)
