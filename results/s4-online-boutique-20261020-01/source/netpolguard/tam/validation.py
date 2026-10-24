"""Structural and referential validation of the versioned TAM contract."""

from dataclasses import asdict, dataclass
from importlib.resources import files
import json
import re

from jsonschema import Draft202012Validator


from ..documents import DocumentInputError as TamInputError, load_document as load_tam, _json_value
_SCHEMA = json.loads(files(__package__).joinpath("tam-v1alpha1.schema.json").read_text())
_VALIDATOR = Draft202012Validator(_SCHEMA)
_LABEL_NAME = re.compile(r"[A-Za-z0-9]([A-Za-z0-9_.-]*[A-Za-z0-9])?\Z")
_DNS_PART = re.compile(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?\Z")


@dataclass(frozen=True, order=True)
class Issue:
    path: str
    code: str
    message: str

    def to_dict(self) -> dict:
        return asdict(self)


def _pointer(parts) -> str:
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


def _valid_label_key(key: str) -> bool:
    parts = key.split("/")
    if len(parts) > 2:
        return False
    name = parts[-1]
    if len(name) > 63 or not _LABEL_NAME.fullmatch(name):
        return False
    if len(parts) == 2:
        prefix = parts[0]
        return bool(prefix) and len(prefix) <= 253 and all(
            len(part) <= 63 and _DNS_PART.fullmatch(part) for part in prefix.split(".")
        )
    return True


def validate_tam(document) -> list[Issue]:
    """Return sorted issues without modifying the input or validating business intent.

    Semantic checks run only after structural validation succeeds. References resolve
    against the TAM workload registry, not a live cluster or a manifest inventory.
    """
    try:
        _json_value(document)
    except TamInputError as exc:
        return [Issue("", "input.value", str(exc))]
    issues = [
        Issue(_pointer(error.absolute_path), "schema." + str(error.validator), error.message)
        for error in _VALIDATOR.iter_errors(document)
    ]
    if issues:
        return sorted(issues)

    workload_ids = set()
    identities = {}
    for i, workload in enumerate(document["workloads"]):
        path = f"/workloads/{i}"
        identifier = workload["id"]
        if identifier in workload_ids:
            issues.append(Issue(path + "/id", "workload.duplicate_id", f"Duplicate workload ID: {identifier}."))
        workload_ids.add(identifier)
        identity = (workload["namespace"], workload["kind"], workload["name"])
        if identity in identities:
            issues.append(Issue(path, "workload.duplicate_identity", f"Same workload identity as {identities[identity]}."))
        else:
            identities[identity] = identifier
        for key in workload["matchLabels"]:
            if not _valid_label_key(key):
                issues.append(Issue(path + "/matchLabels" + _pointer([key]), "label.invalid_key", "Invalid label key."))

    relation_ids = set()
    edges = {}
    for i, relation in enumerate(document["relations"]):
        path = f"/relations/{i}"
        identifier = relation["id"]
        if identifier in relation_ids:
            issues.append(Issue(path + "/id", "relation.duplicate_id", f"Duplicate relation ID: {identifier}."))
        relation_ids.add(identifier)
        for field in ("source", "destination"):
            if relation[field] not in workload_ids:
                issues.append(Issue(path + "/" + field, "reference.dangling", f"Unknown workload ID: {relation[field]}."))
        edge = (relation["source"], relation["destination"], relation["port"], relation["protocol"])
        if edge in edges:
            previous = edges[edge]
            code = "relation.duplicate" if relation["expected"] == previous["expected"] else "relation.conflict"
            issues.append(Issue(path, code, f"Same directed connection as {previous['id']}: {previous['expected']} vs {relation['expected']}."))
        else:
            edges[edge] = relation
    return sorted(issues)
