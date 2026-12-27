"""Compose planner and comparator while retaining explicit offline provenance."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from ..diff import compare, render_markdown
from ..documents import DocumentInputError
from ..oam import validate_oam
from ..probe_planner import build_plan


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, indent=2) + "\n"


def run_offline(tam, oam, output_root, strategy="full-matrix", before=None, after=None,
                baseline_tam=None, default_namespace="default", *, selection_rule="namespace-endpoints-v1"):
    """Replay supplied observations, never create observations or change intent.

    Missing selected relations remain untested. Extra relations are rejected
    to prevent a full OAM from being presented as a change-aware execution.
    A new exclusive directory is used for every invocation that can be planned.
    """
    plan = build_plan(tam, strategy, before, after, baseline_tam, default_namespace,
                      selection_rule=selection_rule)
    issues = [issue.to_dict() for issue in validate_oam(oam, tam)]
    selected = {r["relationId"] for r in plan["selectedRelations"]}
    if not issues:
        if oam["strategy"] != strategy:
            issues.append({"path": "/strategy", "code": "plan.strategy_mismatch",
                           "message": "OAM strategy differs from requested strategy."})
        for i, probe in enumerate(oam["plan"]):
            if probe["relationId"] not in selected:
                issues.append({"path": f"/plan/{i}/relationId", "code": "plan.unselected_relation",
                               "message": "OAM contains a relation outside the logical plan."})
    report = {"status": "invalid", "exitCode": 2, "issues": issues} if issues else compare(tam, oam)
    report.update({"executionMode": "offline-replay", "runtimeExecuted": False,
                   "logicalPlanSummary": plan["summary"],
                   "provenanceLimit": "TAM and relation scope checked; OAM v1alpha1 does not bind manifest hashes or logical plan digest."})
    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex
    root = Path(output_root)
    directory = root / run_id
    try:
        root.mkdir(parents=True, exist_ok=True)
        directory.mkdir(exist_ok=False)
        artifacts = {"tam.json": _json(tam), "oam.json": _json(oam),
                     "logical-plan.json": _json(plan), "report.json": _json(report),
                     "report.md": "Execution mode: **offline replay**. No runtime probes were executed.\n\n" + render_markdown(report)}
        if baseline_tam is not None:
            artifacts["baseline-tam.json"] = _json(baseline_tam)
        hashes = {}
        for name, text in artifacts.items():
            data = text.encode("utf-8")
            with (directory / name).open("xb") as stream:
                stream.write(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        manifest = {"runId": run_id, "createdAt": started.isoformat(), "executionMode": "offline-replay",
                    "runtimeExecuted": False, "status": report["status"], "exitCode": report["exitCode"],
                    "strategy": strategy, "selectionRule": plan["selectionRule"], "artifactSha256": hashes,
                    "inputRepresentation": "Parsed JSON snapshots, not original file bytes.",
                    "manifestInputs": "Not copied; before/after content hashes are in logical-plan.json.",
                    "complete": True}
        # Written last: its absence identifies an interrupted/failed artifact write.
        with (directory / "run.json").open("x", encoding="utf-8") as stream:
            stream.write(_json(manifest))
    except OSError as exc:
        raise DocumentInputError("Cannot write offline artifacts; partial output is retained without a completed run.json.") from exc
    return {"status": report["status"], "exitCode": report["exitCode"],
            "executionMode": "offline-replay", "runtimeExecuted": False,
            "outputDirectory": str(directory.resolve()), "planSummary": plan["summary"]}
