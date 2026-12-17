"""Strict JSON/YAML input shared by TAM and OAM."""
import json
import math
from pathlib import Path
import yaml

MAX_INPUT_BYTES = 1024 * 1024

class DocumentInputError(ValueError):
    """Unreadable or ambiguous document."""

def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str):
            raise DocumentInputError("Mapping keys must be strings.")
        if key in result:
            raise DocumentInputError(f"Duplicate mapping key: {key!r}.")
        result[key] = value
    return result


class _StrictLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise DocumentInputError("YAML aliases are not supported; use explicit values.")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        return _unique_pairs(
            (self.construct_object(k, deep=deep), self.construct_object(v, deep=deep))
            for k, v in node.value
        )


def _json_value(value, depth=0):
    """Reject YAML-specific values and cycles before passing data to JSON Schema."""
    if depth > 64:
        raise DocumentInputError("Document exceeds the supported nesting depth (64).")
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float and math.isfinite(value):
        return
    if type(value) is list:
        for item in value:
            _json_value(item, depth + 1)
        return
    if type(value) is dict and all(isinstance(k, str) for k in value):
        for item in value.values():
            _json_value(item, depth + 1)
        return
    raise DocumentInputError("Only JSON-compatible values and string mapping keys are supported.")


def load_document(path: str | Path, *, max_bytes=MAX_INPUT_BYTES):
    """Read one UTF-8 JSON/YAML document, rejecting duplicate keys and aliases."""
    path = Path(path)
    if path.suffix.lower() not in (".json", ".yaml", ".yml"):
        raise DocumentInputError("Expected a .json, .yaml or .yml file.")
    try:
        with path.open("rb") as stream:
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise DocumentInputError(f"Document exceeds {max_bytes // (1024 * 1024)} MiB.")
        text = raw.decode("utf-8-sig")
        if path.suffix.lower() == ".json":
            value = json.loads(text, object_pairs_hook=_unique_pairs)
        else:
            value = yaml.load(text, Loader=_StrictLoader)
        _json_value(value)
        return value
    except (OSError, ValueError, yaml.YAMLError, RecursionError) as exc:
        raise DocumentInputError(str(exc)) from exc


