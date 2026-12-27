"""Namespace-wide heuristic planning with an auditable dependency graph."""

from copy import deepcopy
import json

from ..change_analyzer import analyze_changes
from ..change_analyzer.analysis import _index, _context
from ..documents import DocumentInputError
from ..oam import tam_digest
from ..tam import validate_tam


def _id(kind, *parts):
    return kind + ":" + json.dumps(parts, ensure_ascii=True, separators=(",", ":"))


def _selectors(value, path="/spec"):
    """Retain selector expressions and paths, including peer selector grouping."""
    if isinstance(value, dict):
        for key in sorted(value):
            child = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key in ("podSelector", "namespaceSelector"):
                yield child, key, value[key]
            else:
                yield from _selectors(value[key], child)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _selectors(item, path + "/" + str(i))


def _graph(tam, old, new):
    nodes, edges = {}, set()

    def node(kind, parts, **data):
        identifier = _id(kind, *parts)
        nodes[identifier] = {"id": identifier, "type": kind, **data}
        return identifier

    def edge(source, target, kind):
        edges.add((source, target, kind))

    for workload in tam["workloads"]:
        wid = node("workload", [workload["id"]], workload=deepcopy(workload))
        ns = node("namespace", [workload["namespace"]], name=workload["namespace"])
        edge(ns, wid, "contains-workload")
        for key, value in workload["matchLabels"].items():
            lid = node("label", [workload["namespace"], key, value], key=key, value=value)
            edge(lid, wid, "declared-label")
    for relation in tam["relations"]:
        rid = node("relation", [relation["id"]], relationId=relation["id"])
        edge(_id("workload", relation["source"]), rid, "source-of")
        edge(_id("workload", relation["destination"]), rid, "destination-of")
    for version, inventory in (("before", old), ("after", new)):
        for key in sorted(inventory):
            resource = inventory[key]
            rid = node("resource", [version, *key], snapshot=version,
                       resource={"group": key[0], "kind": key[1], "namespace": key[2], "name": key[3]})
            if key[2]:
                ns = node("namespace", [key[2]], name=key[2])
                edge(rid, ns, "namespace-scope")
            # No arbitrary resource payloads (e.g. Secret values) enter the graph.
            context = _context(resource)
            if context.get("unsupported"):
                continue
            for workload in tam["workloads"]:
                if (key[1], key[2], key[3]) == (workload["kind"], workload["namespace"], workload["name"]):
                    edge(rid, _id("workload", workload["id"]), "manifest-for")
            selectors = []
            if key[1] == "NetworkPolicy":
                selectors = list(_selectors(context["policySpec"]))
            elif key[1] == "Service":
                selectors = [("/spec/selector", "serviceSelector", context.get("selector"))]
            for path, selector_kind, expression in selectors:
                sid = node("selector", [version, *key, path], selectorKind=selector_kind,
                           path=path, expression=deepcopy(expression))
                edge(rid, sid, "declares-selector")
                # These are scope edges, not a claim that the selector matches.
                if selector_kind == "namespaceSelector":
                    for namespace in sorted({w["namespace"] for w in tam["workloads"]}):
                        edge(sid, _id("namespace", namespace), "candidate-namespace-scope")
                else:
                    # A peer podSelector may pair with namespaceSelector; widen
                    # peer scope to all TAM namespaces, retain exact expression.
                    peer = key[1] == "NetworkPolicy" and path != "/spec/podSelector"
                    for workload in tam["workloads"]:
                        if peer or workload["namespace"] == key[2]:
                            edge(sid, _id("workload", workload["id"]), "candidate-workload-scope")
    return {"nodes": [nodes[key] for key in sorted(nodes)],
            "edges": [{"source": a, "target": b, "type": c} for a, b, c in sorted(edges)]}


def build_plan(tam, strategy="full-matrix", before=None, after=None,
               baseline_tam=None, default_namespace="default", *, selection_rule="namespace-endpoints-v1"):
    """Plan logical TAM relations. Change-aware requires before/after snapshots.

    Missing or changed baseline TAM causes full selection; identity/intent
    changes must not disappear behind an unchanged manifest diff.
    """
    if selection_rule not in ("namespace-endpoints-v1", "relation-endpoints-v1"):
        raise DocumentInputError("Unknown selection rule.")
    if selection_rule == "relation-endpoints-v1" and strategy != "change-aware":
        raise DocumentInputError("Relation selection requires change-aware planning.")
    if validate_tam(tam):
        raise DocumentInputError("Invalid TAM for planning.")
    if strategy not in ("full-matrix", "change-aware"):
        raise DocumentInputError("Unknown probe strategy.")
    if baseline_tam is not None and validate_tam(baseline_tam):
        raise DocumentInputError("Invalid baseline TAM.")
    if not isinstance(default_namespace, str) or not default_namespace.strip():
        raise DocumentInputError("default_namespace must be non-empty.")
    if (before is None) != (after is None):
        raise DocumentInputError("Supply both manifest snapshots.")
    if strategy == "change-aware" and before is None:
        raise DocumentInputError("Change-aware planning requires both snapshots.")
    analysis = analyze_changes(before, after, default_namespace) if before is not None else None
    old = _index(before, default_namespace) if before is not None else {}
    new = _index(after, default_namespace) if after is not None else {}
    graph = _graph(tam, old, new)
    # Traverse only edges carrying namespace impact. Selector scope is recorded
    # for explanation and later refinement; it does not narrow this heuristic.
    adjacency = {}
    for edge in graph["edges"]:
        if edge["type"] in ("contains-workload", "source-of", "destination-of"):
            adjacency.setdefault(edge["source"], set()).add(edge["target"])

    def relations_in(namespace):
        pending, seen = [_id("namespace", namespace)], set()
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            pending.extend(adjacency.get(current, ()))
        return {r["id"] for r in tam["relations"] if _id("relation", r["id"]) in seen}

    full_reason = None
    if strategy == "full-matrix":
        full_reason = "full-matrix-requested"
    elif baseline_tam is None:
        full_reason = "baseline-tam-missing"
    elif tam_digest(tam) != tam_digest(baseline_tam):
        full_reason = "tam-changed"
    reasons = {r["id"]: [] for r in tam["relations"]}
    if full_reason:
        for entries in reasons.values():
            entries.append({"code": full_reason})
    elif selection_rule == "relation-endpoints-v1":
        from .relation_pilot import plan_relations
        decision = plan_relations(tam, before, after, baseline_tam, default_namespace=default_namespace)
        full_reason = decision["fallbackReason"]
        for relation_id in decision["selected"]:
            reasons[relation_id].append({"code": full_reason or "policy-endpoint-scope"})
    elif analysis:
        for change in analysis["changes"]:
            impact = change["impact"]
            selected = set(reasons) if impact["mode"] == "all" else set().union(
                *(relations_in(ns) for ns in impact["namespaces"]))
            for relation_id in selected:
                reasons[relation_id].append({"code": impact["reason"], "resource": change["resource"],
                                             "scope": impact["mode"], "namespaces": impact["namespaces"]})
    selected, omitted = [], []
    workloads = {w["id"]: w for w in tam["workloads"]}
    for relation in sorted(tam["relations"], key=lambda r: r["id"]):
        if not reasons[relation["id"]]:
            omitted.append(relation["id"])
            continue
        selected.append({"relationId": relation["id"],
                         "source": deepcopy(workloads[relation["source"]]),
                         "destination": deepcopy(workloads[relation["destination"]]),
                         "port": relation["port"], "protocol": relation["protocol"],
                         "expected": relation["expected"], "reasons": reasons[relation["id"]]})
    total, count = len(tam["relations"]), len(selected)
    return {
        "apiVersion": "netpolguard/v1alpha1", "kind": "LogicalProbePlan",
        "strategy": strategy, "heuristic": strategy == "change-aware",
        "tamSha256": tam_digest(tam),
        "baselineTamSha256": tam_digest(baseline_tam) if baseline_tam is not None else None,
        "manifestDigests": {"before": analysis["beforeSha256"], "after": analysis["afterSha256"]} if analysis else None,
        "selectionRule": selection_rule, "fallbackReason": full_reason if strategy == "change-aware" else None,
        "executionStatus": "not-run", "ciVerdict": "not-evaluated",
        "selectedRelations": selected, "omittedRelationIds": omitted,
        "summary": {"totalRelations": total, "selectedRelations": count, "omittedRelations": total-count,
                    "plannedRelationReductionPercent": round(100 * (total-count) / total, 4)},
        "graph": graph,
        "limitations": ["Logical relations only: runtime producer must resolve Pod UID/IP and verify identity/readiness.",
                        "Omitted relations are untested, not matches; an empty plan is not CI success.",
                        "Requires comparable snapshots and a previously verified baseline; baseline TAM alone is not proof.",
                        "Selector edges are candidate scopes, not evaluated matches or a reachability proof.",
                        "Planned relation reduction is not measured probe count, runtime reduction or detection recall."],
    }
