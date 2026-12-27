"""Verify frozen grants in a fresh kind lab, with separate scope checks."""
from pathlib import Path
import subprocess
import argparse

from scripts import catalog_patch_screen as shop
import time

from netpolguard.probe_planner import build_plan
from netpolguard.remediation.snapshot import assess
from netpolguard.remediation.core import digest, candidate
from netpolguard.tam import validate_tam
from scripts.tea_patch_screen import proposals
from scripts.tea_recommender_trial import (CONFIG, DOCS, TeaTrial, check, inputs, measure, read, save, steps)


def prepare(catalog=False):
    files = inputs(catalog)
    tam = files["tam"]
    if catalog:
        target, port, size = shop.TARGET, 3550, 9
        listed = {r["source"] for r in tam["relations"] if r["destination"] == target}
        sources = sorted(o["metadata"]["name"] for o in files["before"]["items"]
                         if o["kind"] == "Deployment" and o["metadata"]["name"] not in listed
                         and o["spec"]["template"]["metadata"]["labels"].get("npg-application") == "online-boutique")
    else:
        target, port, size = "teastore-recommender", 8080, 5
        sources = read(DOCS / "tea-patch-delta.json")["comparisons"]["both"]["lostOutsideTam"]
    check(len(set(sources)) == len(sources) == size and not any(
        r["destination"] == target and r["source"] in sources for r in tam["relations"]), "Diagnostic overlap")
    files["extra"] = dict(tam, metadata=dict(name="catalog-extra" if catalog else "teastore-extra", revision="1"), relations=[
        dict(id=f"extra-{i}", source=name, destination=target, protocol="TCP", port=port, expected="allow")
        for i, name in enumerate(sources)])
    check(not validate_tam(files["extra"]), "Invalid diagnostic TAM")
    opened, base, fault, _, restore = list(steps(files))
    fixed = dict(fault, stage="fixed", snapshot="patched")
    rollback = dict(fault, stage="rollback")

    def extra(stage):
        return dict(stage, stage=stage["stage"] + "-extra", tam="extra", plan=build_plan(files["extra"]))

    return files, [opened, base, extra(base), fault, extra(fault), fixed, extra(fixed),
                   rollback, restore, extra(restore)]


def bind(root, files):
    folder = root / "reference/synthetic"
    tam, oam = files["tam"], read(folder / "oam.json")
    docs = files["after"]["items"]
    catalog = "accounts" in files
    target = shop.TARGET if catalog else "teastore-recommender"
    old, = [x for x in docs if x["metadata"]["name"] == "app-" + target and x["kind"] == "NetworkPolicy"]
    ids = list(shop.IDS) if catalog else ["r008", "r013"]
    key = "+".join(ids) if catalog else "both"
    screens = "catalog-patch-screens.json" if catalog else "tea-patch-screens.json"
    generate = shop.proposals if catalog else proposals
    proposal = dict(generate(tam, oam, old))[key]
    verdict = assess(tam, oam, read(folder / "evidence.json"), proposal)
    check(verdict["status"] == "prepared-unverified" and verdict["resolvedAlerts"] == ids
          and proposal["afterSha256"] == read(DOCS / screens)[key]["afterSha256"],
          "Unexpected proposal")
    files["patched"] = dict(files["after"], items=[proposal["after"] if obj == old else obj for obj in docs])
    return proposal


def frozen_context(files, sequence, method, proposal):
    from scripts.rq3_group_scope import FROZEN
    from scripts.check_group_transfer import stage_snapshot

    key = "catalog" if "accounts" in files else "tea"
    check(FROZEN.get((key, method)) == digest(proposal), "Unexpected frozen proposal")
    record = read(DOCS / "rq3-group-transfer.json")["comparisons"][key + "/" + method]
    target = shop.TARGET if key == "catalog" else "teastore-recommender"
    patched = stage_snapshot(files["after"], proposal, "app-" + target)
    check(record["proposalDigest"] == digest(proposal) and record["policyDigest"] == digest(proposal["after"])
          and record["failedSnapshot"] == digest(files["after"])
          and record["stagedSnapshot"] == digest(patched)
          and record["stages"] == [s["stage"] for s in sequence], "Trial differs from screened configuration")
    return record, patched


def require_fresh(record, evidence, proposal, oam):
    check(evidence["runId"] not in (record["original"], record["separate"])
          and proposal["oamSha256"] != digest(oam), "Reused reference observation")


def bind_frozen(root, files, sequence, method):
    proposal = read(root / "frozen.json")
    record, patched = frozen_context(files, sequence, method, proposal)
    ref = root / "reference/synthetic"
    tam, oam, evidence = files["tam"], read(ref / "oam.json"), read(ref / "evidence.json")
    require_fresh(record, evidence, proposal, oam)
    wrapper = candidate(tam, oam, proposal["before"], proposal["targetRelationId"],
                        proposal["after"], proposal["method"], proposal["explanation"])
    if "provenance" in proposal:
        wrapper["provenance"] = proposal["provenance"]
    screen = assess(tam, oam, evidence, wrapper)
    check(screen["status"] == "prepared-unverified" and screen["runId"] == evidence["runId"]
          and screen["resolvedAlerts"] == record["reproducedAlerts"]
          and screen["afterSha256"] == record["policyDigest"], "Different fault or policy")
    files["patched"] = patched
    return wrapper


def validate_receipt(receipt, expected, start, end):
    check(receipt["requestSha256"] == digest(expected), "Wrong applied policy")
    check(start <= receipt["receivedAt"] <= end, "Receipt outside patch interval")
    response = receipt["response"]
    meta = response["metadata"]
    check(response["apiVersion"] == expected["apiVersion"] and response["kind"] == "NetworkPolicy"
          and all(meta[k] == expected["metadata"][k] for k in ("namespace", "name"))
          and response["spec"] == expected["spec"], "Unexpected admitted policy")
    check(all(isinstance(meta[k], str) and meta[k] for k in ("uid", "resourceVersion"))
          and type(meta["generation"]) is int and meta["generation"] > 0, "Missing server metadata")
    return dict(policySha256=digest(expected), uid=meta["uid"], resourceVersion=meta["resourceVersion"],
                generation=meta["generation"], receivedAt=receipt["receivedAt"])


def verify_policy_series(snapshots, proposal, receipt=None):
    """Require the admitted object to persist across both post-patch observations."""
    from scripts.audit_s2_pair import compare_policies, index
    target = proposal["after"]["metadata"]
    versions = {}
    uids = set()
    for stage in ("reference", "fixed", "rollback", "restore"):
        matching = [p for p in snapshots[stage]["policySnapshot"]["policies"]
                    if all(p["metadata"][k] == target[k] for k in ("namespace", "name"))]
        check(len(matching) == 1, "Missing or ambiguous target: " + stage)
        policy = matching[0]
        meta = policy["metadata"]
        check(all(isinstance(meta[k], str) and meta[k] for k in ("uid", "resourceVersion")),
              "Missing policy identity")
        uids.add(meta["uid"])
        versions[stage] = meta["resourceVersion"]
        if stage != "restore":
            expected = proposal["after" if stage == "fixed" else "before"]
            compare_policies(index([expected]), index([policy]))
    check(len(uids) == 1 and len(set(versions.values())) == 4, "Policy replaced or stale")
    if receipt is not None:
        check(receipt["uid"] in uids and receipt["resourceVersion"] == versions["fixed"],
              "Admitted policy differs from measured version")
    return dict(uid=next(iter(uids)), versions=versions)


class FrozenTrial(TeaTrial):
    pending_policy = None

    def kube(self, *args, body=None):
        response = super().kube(*args, body=body)
        if self.pending_policy is not None and args == ("apply", "-f", "-") and body == self.pending_policy:
            receipt = dict(requestSha256=digest(body), receivedAt=time.time(), response=response)
            save(self.root / "patch-apply.json", receipt)
            validate_receipt(receipt, body, 0, receipt["receivedAt"])
        return response

    def apply_candidate(self, step, policy):
        check(step["stage"] == "fixed", "Wrong patch phase")
        self.pending_policy = policy
        try:
            self.transition(step)
            check((self.root / "patch-apply.json").is_file(), "Missing patch response")
        finally:
            self.pending_policy = None


def score_frozen(before, after, target, rows):
    """Score complete observations even when an admitted proposal failed to repair intent."""
    from netpolguard.remediation.verify import verdict

    for stage, report in (("reference", before), ("fixed", after)):
        rels = report["relations"]
        labels = {r["relationId"]: r["classification"] for r in rels}
        check(len(labels) == len(rels) == report["summary"]["totalRelations"]
              and set(labels.values()) <= {"match", "over-permission", "under-permission"}
              and {k: v for k, v in labels.items() if v != "match"} == rows[stage]["drift"],
              "Inconsistent classifications")
        code = report.get("exitCode")
        check(type(code) is int and code == int(bool(rows[stage]["drift"]))
              and type(report.get("orchestration", {}).get("exitCode")) is int,
              "Inconsistent probe status: " + stage)
        check(isinstance(report.get("runId"), str) and report["runId"].strip(),
              "Missing measurement ID: " + stage)
    check(target in rows["reference"]["drift"] and before["tamSha256"] == after["tamSha256"]
          and before["runId"] != after["runId"] and
          {r["relationId"] for r in before["relations"]} == {r["relationId"] for r in after["relations"]},
          "Unpaired observations")
    score = verdict(before, after, target)
    check(score["completeEvidence"], "Incomplete measurement")
    score["acceptedWithinTam"] = score["allIntentRestored"] and score["targetFixed"] and not score["newDrift"]
    score["unresolved"] = sorted(set(rows["reference"]["drift"]) & set(rows["fixed"]["drift"]))
    prior, post = (set(rows[s]["drift"]) for s in ("reference-extra", "fixed-extra"))
    score["outsideTam"] = dict(persistent=sorted(prior & post), introduced=sorted(post - prior),
                               resolved=sorted(prior - post))
    return score


def replay(root, catalog=False, method=None):
    files, sequence = prepare(catalog)
    check((root / "frozen.json").exists() == bool(method), "Incorrect replay mode")
    proposal = bind_frozen(root, files, sequence, method) if method else bind(root, files)
    check(proposal == read(root / "proposal.json"), "Proposal mismatch")
    for key, value in files.items():
        check(read(root / (key + ".json")) == value, key)
    rows, seen, inventories, snapshots = {}, set(), {}, {}
    last_end = 0
    for step in sequence:
        name = step["stage"]
        path = root / name / "synthetic"
        labels, count, inv = measure(path, files[step["tam"]], step["plan"], files[step["snapshot"]]["items"])
        timing = read(root / name / "synthetic.time.json")
        check(last_end <= timing["start"] < timing["end"], "Unexpected stage order")
        last_end = timing["end"]
        if name.endswith("-extra"):
            check(snapshots[name[:-6]] == inv, "Different scope check context")
        else:
            snapshots[name] = inv
        run = read(path / "evidence.json")["runId"]
        check(run not in seen and inv["controlConfig"] == files["controls"], name)
        seen.add(run)
        identity = (inv["originalInventory"], inv["controlInventory"], inv["policySnapshot"]["namespaceLabels"])
        group = step["tam"]
        check(inventories.setdefault(group, identity) == identity, "Inventory changed")
        check(set(labels.values()) <= {"match", "over-permission", "under-permission"}
              and set(labels) == {r["id"] for r in files[step["tam"]]["relations"]},
              "Incomplete full-matrix coverage: " + name)
        if name in ("reference", "rollback"):
            check(labels == files["static_labels"], "Expected original faults")
        elif name not in ("fixed-extra", "reference-extra") and not (method and name == "fixed"):
            check(set(labels.values()) == {"match"}, name)
        rows[name] = dict(runId=run, attempts=count, relations=len(labels),
                          drift={k: v for k, v in labels.items() if v != "match"},
                          exitCode=read(path / "report.json")["exitCode"],
                          seconds=read(root / name / "elapsed.json")["wallSeconds"])
    result = dict(run=read(root / "run.json"), afterSha256=proposal["afterSha256"], stages=rows,
                  humanReviewRequired=True, method="catalog-rule" if catalog else "paired-rule")
    if method:
        result["apiAcceptance"] = validate_receipt(
            read(root / "patch-apply.json"), proposal["after"],
            read(root / "reference-extra/synthetic.time.json")["end"],
            read(root / "fixed/synthetic.time.json")["start"])
        result.update(method="frozen-" + method, proposalDigest=digest(read(root / "frozen.json")),
                      stagedSnapshot=digest(files["patched"]), newInference=False)
    verify_policy_series(snapshots, proposal, result.get("apiAcceptance"))
    if method:
        result["repairOutcome"] = score_frozen(
            read(root / "reference/synthetic/report.json"), read(root / "fixed/synthetic/report.json"),
            proposal["targetRelationId"], rows)
    return result


def execute(root, config, catalog=False, method=None, archive=None):
    files, seq = prepare(catalog)
    if method:
        from scripts.rq3_group_scope import load_frozen
        proposal = load_frozen(archive, "catalog" if catalog else "tea", method)
        frozen_context(files, seq, method, proposal)
    root.mkdir()
    if method:
        save(root / "frozen.json", proposal)
    for k, v in files.items():
        save(root / (k + ".json"), v)
    save(root / "run.json", dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"],
         text=True).strip(), started=time.time(), config=CONFIG))
    trial = (FrozenTrial if method else TeaTrial)(root, files, config)
    trial.preflight()
    for step in seq[:3]:
        if step["tam"] != "extra":
            trial.transition(step)
        labels, _, _ = trial.probe(step)
        check(set(labels.values()) == {"match"}, "Unexpected baseline")
    try:
        trial.transition(seq[3])
        trial.probe(seq[3])
        proposal = bind_frozen(root, files, seq, method) if method else bind(root, files)
        save(root / "proposal.json", proposal)
        save(root / "patched.json", files["patched"])
        trial.probe(seq[4])
        try:
            if method:
                trial.apply_candidate(seq[5], proposal["after"])
            else:
                trial.transition(seq[5])
            trial.probe(seq[5])
            trial.probe(seq[6])
        finally:
            trial.transition(seq[7])
            trial.probe(seq[7])
    finally:
        trial.transition(seq[8])
        trial.probe(seq[8])
        trial.probe(seq[9])
    save(root / "verified.json", replay(root, catalog, method))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("config", nargs="?", type=Path)
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--frozen-method", choices=("model", "rule"))
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--execute-isolated-lab", action="store_true")
    args = parser.parse_args()
    if bool(args.archive) != bool(args.frozen_method and args.config) or (
            args.frozen_method and args.config and not args.execute_isolated_lab):
        parser.error("Frozen runs require --archive and --execute-isolated-lab. Replay uses --frozen-method only.")
    if args.config:
        execute(args.root, args.config.resolve(strict=True), args.catalog, args.frozen_method, args.archive)
    else:
        check(replay(args.root, args.catalog, args.frozen_method) == read(args.root / "verified.json"), "Replay mismatch")
