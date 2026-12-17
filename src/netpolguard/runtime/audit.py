"""Offline audit of a complete probe directory against a separately supplied TAM."""
from collections import Counter
from pathlib import Path

from ..diff import compare
from ..documents import load_document
from ..oam import tam_digest
from ..tam import validate_tam
from .runner import to_oam


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(tam, root):
    def read(name):
        return load_document(root / (name + ".json"), max_bytes=64 * 1024 * 1024)

    require(read("tam") == tam, "Unexpected TAM")
    evidence, oam, report = map(read, ("evidence", "oam", "report"))
    ids = sorted(r["id"] for r in tam["relations"])
    require(evidence["selection"] == dict(strategy="full-matrix", relationIds=ids,
                                          tamSha256=tam_digest(tam)), "Expected full TAM selection")
    require(evidence["status"] == "complete" and evidence["inventoryStable"] is True
            and evidence["mode"] == "dedicated", "Incomplete runtime")
    pods = Counter((p["namespace"], p["name"]) for group in evidence["sourceInventory"].values()
                   for p in group)
    require(pods and all(v == 1 for v in pods.values()) and
            all(item["deleted"] is True for item in evidence["cleanup"]) and
            Counter((item["namespace"], item["name"]) for item in evidence["cleanup"]) == pods,
            "Probe cleanup not confirmed")
    config = {k: evidence["effectiveConfig"][k] for k in
              ("attempts", "timeoutSeconds", "retryIntervalSeconds", "settleSeconds")}
    rebuilt = to_oam(tam, evidence, config)
    require(rebuilt == oam and len(evidence["samples"]) == len(oam["attempts"]),
            "Raw measurements differ from OAM")
    result = compare(tam, rebuilt)
    require(not result["issues"] and all(report[k] == v for k, v in result.items()),
            "Replayed report differs")
    code = result["exitCode"]
    require(report["executionMode"] == "runtime" and report["runtimeExecuted"] is True and
            report["runtimeStatus"] == report["orchestration"]["status"] == "complete" and
            report["orchestration"]["exitCode"] == report["orchestration"]["connectivityExitCode"] == code,
            "Runtime orchestration differs")
    require(result["summary"]["fullyObservedRelations"] == len(ids), "Partial observations")
    return dict(status=result["status"], exitCode=code, runId=result["runId"],
                tamSha256=result["tamSha256"], summary=result["summary"],
                drift={r["relationId"]: r["classification"] for r in result["relations"]
                       if r["classification"] != "match"})


def audit_runtime(tam_path, directory):
    try:
        tam = load_document(tam_path)
        require(not validate_tam(tam), "Invalid TAM")
    except (OSError, ValueError) as exc:
        result = dict(status="invalid", exitCode=2, message=str(exc))
    else:
        try:
            result = replay(tam, Path(directory))
        except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError) as exc:
            result = dict(status="inconclusive", exitCode=3, message=str(exc))
    return dict(result, mode="offline-replay", runtimeExecuted=False)
