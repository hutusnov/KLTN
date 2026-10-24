"""Compare rendered Kubernetes snapshots without contacting a cluster."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path

import yaml

from ..documents import DocumentInputError, MAX_INPUT_BYTES, _StrictLoader, _json_value, load_document

_NAMESPACED = {
    ("v1", "Pod"), ("v1", "Service"),
    ("apps/v1", "Deployment"), ("apps/v1", "StatefulSet"),
    ("apps/v1", "DaemonSet"), ("apps/v1", "ReplicaSet"),
    ("batch/v1", "Job"), ("batch/v1", "CronJob"),
    ("networking.k8s.io/v1", "NetworkPolicy"),
}
_VOLATILE = {"uid", "resourceVersion", "generation", "creationTimestamp", "managedFields"}


def _items(document):
    if isinstance(document, dict) and document.get("kind") == "List":
        if document.get("apiVersion") != "v1" or not isinstance(document.get("items"), list):
            raise DocumentInputError("Expected a v1 List with an items array.")
        return document["items"]
    if isinstance(document, list):
        return document
    return [document]


def load_snapshot(paths):
    """Accept one or more files: object, List, array or multi-document YAML.

    Each file is limited to 1 MiB, like TAM/OAM. Empty YAML documents are
    ignored; use [] or a List with empty items for an intentional empty snapshot.
    """
    result = []
    for filename in paths:
        path = Path(filename)
        if path.suffix.lower() == ".json":
            documents = [load_document(path)]
        elif path.suffix.lower() in (".yaml", ".yml"):
            try:
                with path.open("rb") as stream:
                    raw = stream.read(MAX_INPUT_BYTES + 1)
                if len(raw) > MAX_INPUT_BYTES:
                    raise DocumentInputError("Manifest file exceeds 1 MiB.")
                documents = [doc for doc in yaml.load_all(raw.decode("utf-8-sig"), Loader=_StrictLoader)
                             if doc is not None]
                if not documents:
                    raise DocumentInputError("Empty manifest file; use an explicit empty List or array.")
            except (OSError, ValueError, yaml.YAMLError, RecursionError) as exc:
                # Parser errors may contain Secret values or embedded credentials.
                raise DocumentInputError("Cannot read manifest YAML; check encoding, syntax, duplicate keys and aliases.") from exc
        else:
            raise DocumentInputError("Expected a .json, .yaml or .yml manifest file.")
        for doc in documents:
            _json_value(doc)
            result.extend(_items(doc))
    return result


def _index(snapshot, default_namespace):
    _json_value(snapshot)
    result = {}
    for resource in _items(snapshot):
        if not isinstance(resource, dict):
            raise DocumentInputError("Every manifest resource must be an object.")
        obj = deepcopy(resource)
        api, kind, meta = obj.get("apiVersion"), obj.get("kind"), obj.get("metadata")
        if not isinstance(api, str) or not api or not isinstance(kind, str) or not kind:
            raise DocumentInputError("Every resource requires apiVersion and kind.")
        if not isinstance(meta, dict) or not isinstance(meta.get("name"), str) or not meta["name"]:
            raise DocumentInputError("Every resource requires metadata.name; generateName is unsupported.")
        namespace = meta.get("namespace", default_namespace if (api, kind) in _NAMESPACED else "")
        if not isinstance(namespace, str) or ("namespace" in meta and not namespace):
            raise DocumentInputError("metadata.namespace must be a non-empty string when supplied.")
        if (api, kind) == ("v1", "Namespace") and namespace:
            raise DocumentInputError("Namespace resources cannot have metadata.namespace.")
        for field in ("labels", "annotations"):
            if field in meta and (not isinstance(meta[field], dict) or
                                  any(not isinstance(v, str) for v in meta[field].values())):
                raise DocumentInputError(f"metadata.{field} must map strings to strings.")
        if "spec" in obj and not isinstance(obj["spec"], dict):
            raise DocumentInputError("Resource spec must be an object when supplied.")
        if namespace:
            meta["namespace"] = namespace
        for field in _VOLATILE:
            meta.pop(field, None)
        obj.pop("status", None)
        # Identity uses API group, not version, to detect version changes.
        group = api.split("/")[0] if "/" in api else ""
        key = (group, kind, namespace, meta["name"])
        if key in result:
            raise DocumentInputError("Duplicate resource identity in manifest snapshot.")
        result[key] = obj
    return result


def _paths(before, after, prefix=""):
    if type(before) is not type(after):
        return [prefix]
    if isinstance(before, dict):
        result = []
        for key in sorted(before.keys() | after.keys()):
            path = prefix + "/" + key.replace("~", "~0").replace("/", "~1")
            result.extend([path] if key not in before or key not in after
                          else _paths(before[key], after[key], path))
        return result
    # Treat list edits atomically. Reordering can over-select, never gets hidden.
    # JSON encoding preserves differences such as true versus 1 inside a list.
    return [] if json.dumps(before, sort_keys=True) == json.dumps(after, sort_keys=True) else [prefix]


def _context(resource):
    if resource is None:
        return None
    api, kind = resource["apiVersion"], resource["kind"]
    meta, spec = resource["metadata"], resource.get("spec", {})
    if (api, kind) not in _NAMESPACED and (api, kind) != ("v1", "Namespace"):
        return {"unsupported": True}
    context = {"labels": deepcopy(meta.get("labels", {}))}
    if kind == "NetworkPolicy":
        context["policySpec"] = deepcopy(spec)
    elif kind == "Service":
        context["selector"] = deepcopy(spec.get("selector"))
    elif kind not in ("Pod", "Namespace"):
        template = spec.get("template", {})
        if kind == "CronJob":
            job = spec.get("jobTemplate", {})
            template = job.get("spec", {}).get("template", {}) if isinstance(job, dict) and isinstance(job.get("spec", {}), dict) else None
        if not isinstance(template, dict) or not isinstance(template.get("metadata", {}), dict):
            raise DocumentInputError("Workload template and its metadata must be objects.")
        context["podLabels"] = deepcopy(template.get("metadata", {}).get("labels", {}))
        context["selector"] = deepcopy(spec.get("selector"))
    return context


def _digest(index):
    payload = [index[key] for key in sorted(index)]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def analyze_changes(before, after, default_namespace="default"):
    """Return changes and broad impact hints, not selected TAM relations.

    Inputs must cover the same intended resource scope. No changes in these
    snapshots does not establish runtime correctness or permit a CI pass.
    """
    if not isinstance(default_namespace, str) or not default_namespace.strip():
        raise DocumentInputError("default_namespace must be non-empty.")
    old, new = _index(before, default_namespace), _index(after, default_namespace)
    changes, namespaces = [], set()
    full = False
    for key in sorted(old.keys() | new.keys()):
        left, right = old.get(key), new.get(key)
        paths = [""] if left is None or right is None else _paths(left, right)
        if not paths:
            continue
        resource = right if right is not None else left
        api, kind = resource["apiVersion"], resource["kind"]
        namespace = key[2]
        supported = all((r["apiVersion"], r["kind"]) in _NAMESPACED
                        for r in (left, right) if r is not None)
        if not supported:
            mode, reason = "all", "namespace-change" if (api, kind) == ("v1", "Namespace") else "unsupported-resource-or-api"
            full = True
        else:
            mode, reason = "namespace", "network-policy-change" if kind == "NetworkPolicy" else "workload-or-service-change"
            namespaces.add(namespace)
        changes.append({
            "resource": {"group": key[0], "kind": kind, "namespace": namespace, "name": key[3]},
            "action": "added" if left is None else "deleted" if right is None else "modified",
            "changedPaths": paths,
            "beforeContext": _context(left), "afterContext": _context(right),
            "impact": {"mode": mode, "namespaces": [namespace] if mode == "namespace" else [], "reason": reason},
        })
    return {
        "apiVersion": "netpolguard/v1alpha1", "kind": "ManifestChangeAnalysis",
        "analysisScope": "offline-rendered-manifests", "heuristic": True,
        "beforeSha256": _digest(old), "afterSha256": _digest(new),
        "changes": changes,
        "impact": {"mode": "all" if full else "namespace" if changes else "none",
                   "namespaces": sorted(namespaces)},
        "limitations": ["Requires comparable snapshots covering the intended scope.",
                        "Impact hints are not runtime evidence, a soundness guarantee or a CI verdict.",
                        "No dependency graph or TAM relation selection yet; namespace scope means either endpoint."],
    }
