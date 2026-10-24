from datetime import datetime
import hashlib
from importlib.resources import files
import ipaddress
import json

from jsonschema import Draft202012Validator, FormatChecker

from ..documents import DocumentInputError, _json_value, load_document as load_oam
from ..tam import Issue, validate_tam


_SCHEMA = json.loads(files(__package__).joinpath("oam-v1alpha1.schema.json").read_text())
_VALIDATOR = Draft202012Validator(_SCHEMA, format_checker=FormatChecker())


def tam_digest(tam) -> str:
    """Hash parsed JSON content, ignoring mapping key order and file formatting."""
    content = json.dumps(tam, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00").replace("z", "+00:00"))


def validate_oam(oam, tam) -> list[Issue]:
    issues = validate_tam(tam)
    if issues:
        return [Issue("/tam" + i.path, i.code, i.message) for i in issues]
    try:
        _json_value(oam)
    except DocumentInputError as exc:
        return [Issue("", "input.value", str(exc))]
    issues = [Issue("/" + "/".join(str(p).replace("~", "~0").replace("/", "~1") for p in e.absolute_path),
                    "schema." + str(e.validator), e.message) for e in _VALIDATOR.iter_errors(oam)]
    if issues:
        return sorted(issues)
    if oam["metadata"]["tamSha256"] != tam_digest(tam):
        issues.append(Issue("/metadata/tamSha256", "tam.mismatch", "OAM belongs to different TAM content."))
    relations = {r["id"]: r for r in tam["relations"]}
    workloads = {w["id"]: w for w in tam["workloads"]}
    probes, identities = {}, set()
    for index, probe in enumerate(oam["plan"]):
        path = f"/plan/{index}"
        if probe["id"] in probes:
            issues.append(Issue(path + "/id", "probe.duplicate", "Duplicate probe ID."))
        probes[probe["id"]] = probe
        relation = relations.get(probe["relationId"])
        if relation is None:
            issues.append(Issue(path + "/relationId", "reference.dangling", "Unknown TAM relation."))
        else:
            for field in ("port", "protocol"):
                if probe[field] != relation[field]:
                    issues.append(Issue(path + "/" + field, "connection.mismatch", "Probe differs from TAM connection."))
            for field in ("source", "destination"):
                if probe[field]["namespace"] != workloads[relation[field]]["namespace"]:
                    issues.append(Issue(path + "/" + field, "identity.namespace", "Namespace differs from TAM workload."))
        for field in ("source", "destination"):
            try:
                ipaddress.ip_address(probe[field]["ip"])
            except ValueError:
                issues.append(Issue(path + "/" + field + "/ip", "identity.ip", "Expected an IP address."))
        identity = (probe["relationId"], probe["source"]["uid"], probe["destination"]["uid"], probe["port"], probe["protocol"])
        if identity in identities:
            issues.append(Issue(path, "probe.duplicate_target", "Same concrete connection planned twice."))
        identities.add(identity)

    seen = set()
    for index, attempt in enumerate(oam["attempts"]):
        path = f"/attempts/{index}"
        probe = probes.get(attempt["probeId"])
        if probe is None:
            issues.append(Issue(path + "/probeId", "reference.dangling", "Attempt references an unplanned probe."))
        key = (attempt["probeId"], attempt["number"])
        if key in seen:
            issues.append(Issue(path, "attempt.duplicate", "Duplicate attempt number for probe."))
        seen.add(key)
        if attempt["number"] > oam["config"]["attempts"]:
            issues.append(Issue(path + "/number", "attempt.range", "Attempt exceeds configured count."))
        try:
            if _time(attempt["finishedAt"]) < _time(attempt["startedAt"]):
                issues.append(Issue(path, "time.order", "Attempt ends before it starts."))
        except ValueError:
            issues.append(Issue(path, "time.invalid", "Invalid calendar timestamp."))
        if probe and ((attempt["outcome"] == "connected" and probe["protocol"] != "TCP") or
                      (attempt["outcome"] == "response" and probe["protocol"] != "UDP")):
            issues.append(Issue(path + "/outcome", "outcome.protocol", "Outcome incompatible with transport."))
    return sorted(issues)
