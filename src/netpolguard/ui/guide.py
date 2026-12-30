"""Read-only input helpers. These functions never decide whether a connection should be allowed."""

import json
from pathlib import Path
import re
import subprocess

from ..tam import validate_tam
from ..oam import validate_oam
from .demo import example

CATALOG = {
    "minimal": "Minimal",
    "shop": "Shop Demo",
    "teastore": "TeaStore",
    "online-boutique": "Online Boutique",
    "both": "TeaStore + Online Boutique",
    "aws": "AWS Runtime Lab",
    "eks": "Amazon EKS",
}


def template(code):
    if code not in CATALOG:
        raise ValueError("Mẫu không tồn tại.")
    data = json.loads(
        Path(__file__).with_name("library.json").read_text(encoding="utf8")
    )
    if code == "shop":
        obj = example()
        obj["oam"] = obj.pop("samples")["full"]
    elif code == "both":
        combined = dict(
            apiVersion="netpolguard/v1alpha1",
            kind="TargetAccessMatrix",
            metadata=dict(name="combined-demo", revision="1"),
            workloads=[],
            relations=[],
        )
        for prefix, app in [("tea-", "teastore"), ("ob-", "online-boutique")]:
            tam = data[app]["tam"]
            for w in tam["workloads"]:
                w["id"] = prefix + w["id"]
                combined["workloads"].append(w)
            for r in tam["relations"]:
                for field in ("id", "source", "destination"):
                    r[field] = prefix + r[field]
                combined["relations"].append(r)
        obj = {"tam": combined}
    else:
        obj = data[code]
    return {**obj, "name": CATALOG[code] + " · Bản mẫu"}


def problems(tam, oam=None):
    errors = validate_tam(tam)
    source = "TAM"
    if not errors and oam is not None:
        errors = validate_oam(oam, tam)
        source = "OAM"
    messages = {
        "reference.dangling": "Không tìm thấy mã nguồn hoặc đích trong danh sách thành phần.",
        "relation.duplicate": "Quan hệ đã được khai báo.",
        "relation.conflict": "Hai quyền mâu thuẫn cho cùng một kết nối.",
        "relation.duplicate_id": "Mã quan hệ đã được sử dụng.",
        "workload.duplicate_id": "Mã thành phần đã được sử dụng.",
        "workload.duplicate_identity": "Thành phần đã được khai báo trong namespace này.",
        "tam.mismatch": "OAM thuộc một TAM khác. Chọn đúng cặp tệp hoặc đo lại với TAM mới.",
    }

    def describe(issue):
        msg = messages.get(issue.code, issue.message[:240])
        if issue.path.endswith("/port"):
            msg = "Cổng phải là số nguyên từ 1 đến 65535."
        elif issue.path.endswith("/expected"):
            msg = "Chọn Cho phép hoặc Từ chối."
        return dict(source=source, path=issue.path, code=issue.code, message=msg)

    return [describe(i) for i in errors]


def scope(context, namespaces):
    if not isinstance(context, str) or not context.strip() or context.startswith("-"):
        raise ValueError("Cần chỉ định context cụ thể.")
    if (
        not isinstance(namespaces, list)
        or not namespaces
        or not all(
            isinstance(ns, str)
            and len(ns) <= 63
            and re.fullmatch(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?", ns)
            for ns in namespaces
        )
    ):
        raise ValueError("Cần chỉ định namespace hợp lệ, không được để trống.")
    return dict(context=context, namespaces=list(dict.fromkeys(namespaces)))


def discover(selection):
    docs = []
    for ns in selection["namespaces"]:
        for resource in (
            "deployments.apps",
            "services",
            "networkpolicies.networking.k8s.io",
        ):
            try:
                proc = subprocess.run(
                    [
                        "kubectl",
                        "--context",
                        selection["context"],
                        "--namespace",
                        ns,
                        "--request-timeout=10s",
                        "get",
                        resource,
                        "-o",
                        "json",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf8",
                    timeout=15,
                    check=True,
                )
                for obj in json.loads(proc.stdout)["items"]:
                    if obj["metadata"]["namespace"] != ns:
                        raise ValueError("Phản hồi ngoài namespace đã chọn.")
                    docs.append(obj)
            except (
                OSError,
                subprocess.SubprocessError,
                json.JSONDecodeError,
                KeyError,
            ) as exc:
                raise ValueError(
                    f"Không đọc được {resource} tại {ns}. Kiểm tra kubectl, context và quyền list."
                ) from exc
    return inventory(docs)


def inventory(docs):
    workloads, hints, skipped = [], {}, []
    services = [d for d in docs if d.get("kind") == "Service"]
    policies = [d for d in docs if d.get("kind") == "NetworkPolicy"]
    for dep in docs:
        if dep.get("kind") != "Deployment":
            continue
        meta, spec = dep["metadata"], dep["spec"]
        ns = meta.get("namespace", "default")
        selector = spec.get("selector", {})
        labels = selector.get("matchLabels")
        if not labels or selector.get("matchExpressions"):
            skipped.append(ns + "/" + meta["name"])
            continue
        wid = "w" + str(len(workloads) + 1)
        workloads.append(
            dict(
                id=wid,
                name=meta["name"],
                namespace=ns,
                kind="Deployment",
                matchLabels=labels,
            )
        )
        pod = spec.get("template", {})
        actual = pod.get("metadata", {}).get("labels", labels)
        ports, names, matches = set(), {}, []
        for container in pod.get("spec", {}).get("containers", []):
            for entry in container.get("ports", []):
                protocol = entry.get("protocol", "TCP")
                if protocol in ("TCP", "UDP"):
                    ports.add((entry["containerPort"], protocol))
                    if entry.get("name"):
                        names[entry["name"], protocol] = entry["containerPort"]
        for svc in services:
            sm = svc["metadata"]
            ss = svc.get("spec", {})
            sel = ss.get("selector")
            if (
                sm.get("namespace", "default") != ns
                or not sel
                or not all(actual.get(k) == v for k, v in sel.items())
            ):
                continue
            matches.append(sm["name"])
            for p in ss.get("ports", []):
                proto = p.get("protocol", "TCP")
                target = p.get("targetPort", p.get("port"))
                if isinstance(target, str):
                    target = names.get((target, proto))
                if type(target) is int and proto in ("TCP", "UDP"):
                    ports.add((target, proto))
        hints[wid] = dict(services=matches, ports=sorted(ports))
    if not workloads:
        raise ValueError(
            "Không có Deployment dùng matchLabels đơn giản. Kiểm tra manifest hoặc namespace."
        )
    return dict(
        tam=dict(
            apiVersion="netpolguard/v1alpha1",
            kind="TargetAccessMatrix",
            metadata=dict(name="project", revision="1"),
            workloads=workloads,
            relations=[],
        ),
        hints=hints,
        skipped=skipped,
        policies=[
            d["metadata"].get("namespace", "default") + "/" + d["metadata"]["name"]
            for d in policies
        ],
    )
