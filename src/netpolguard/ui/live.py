"""Bind an operator-approved measurement scope to a saved matrix."""

from hashlib import sha256
from pathlib import Path

from ..documents import load_document
from ..tam import validate_tam


def identity(w):
    return w["namespace"], w["name"]


class ProbeProfile:
    def __init__(self, path, selection):
        path = Path(path).resolve()
        cfg = load_document(path)
        if (
            not selection
            or cfg["context"] != selection["context"]
            or set(cfg["targets"]) != set(selection["namespaces"])
        ):
            raise ValueError("Phạm vi đo khác phạm vi đọc cụm.")
        self.context = cfg["context"]
        self.kube = (path.parent / cfg["kubeconfig"]).resolve()
        self.controls = {}
        self.witness = {}
        self.workloads = {}
        self.destinations = set()
        self.sources = set()
        self.files = [path, self.kube]
        self.manifests = {}
        for ns, entry in cfg["targets"].items():
            paths = [
                (path.parent / entry[k]).resolve()
                for k in ("tam", "controls", "manifest")
            ]
            self.files.extend(paths)
            tam, controls = map(load_document, paths[:2])
            if validate_tam(tam) or controls["sentinel"]["namespace"] != ns:
                raise ValueError("TAM hoặc đối chứng không hợp lệ.")
            self.manifests[ns] = str(paths[2])
            by_id = {w["id"]: w for w in tam["workloads"]}
            for w in by_id.values():
                if w["namespace"] != ns or w["kind"] != "Deployment":
                    raise ValueError("Deployment ngoài phạm vi đo.")
                self.workloads[identity(w)] = w
            self.controls[ns] = controls
            self.witness[ns] = identity(by_id[controls["listenerSource"]])
            for r in tam["relations"]:
                self.destinations.add(
                    (identity(by_id[r["destination"]]), r["port"], r["protocol"])
                )
                self.sources.add(identity(by_id[r["source"]]))
        self.signature = self.digest()

    def digest(self):
        return sha256(
            b"".join(sha256(p.read_bytes()).digest() for p in self.files)
        ).hexdigest()

    def bind(self, tam, current):
        if self.digest() != self.signature or validate_tam(tam):
            raise ValueError("Cấu hình đo đã đổi hoặc TAM không hợp lệ.")
        ws = {w["id"]: w for w in tam["workloads"]}
        rows = tam["relations"]
        ns_set = {ws[r["destination"]]["namespace"] for r in rows}
        if len(ns_set) != 1:
            raise ValueError(
                "Mỗi lượt dùng một namespace đích. Hãy tách bảng theo đích để dùng đúng bộ đối chứng."
            )
        ns = ns_set.pop()
        if ns not in self.controls:
            raise ValueError("Namespace ngoài phạm vi đo.")
        used = set()
        for r in rows:
            src, dst = identity(ws[r["source"]]), identity(ws[r["destination"]])
            if (
                src not in self.sources
                or (dst, r["port"], r["protocol"]) not in self.destinations
            ):
                raise ValueError(
                    f"{r['id']}: nguồn hoặc cổng đích chưa được cho phép đo."
                )
            used.update((src, dst))
        used.add(self.witness[ns])
        active = {identity(w): w for w in current["tam"]["workloads"]}
        chosen = [w for w in ws.values() if identity(w) in used]
        if len(chosen) != len(used) or {identity(w) for w in chosen} != used:
            raise ValueError("Thiếu thành phần đối chứng. Đọc lại cụm.")
        for w in chosen:
            for source in (active, self.workloads):
                ref = source.get(identity(w))
                if not ref or any(ref[k] != w[k] for k in ("matchLabels", "kind")):
                    raise ValueError("Thành phần hoặc nhãn đã thay đổi. Đọc lại cụm.")
        listener = next(w["id"] for w in chosen if identity(w) == self.witness[ns])
        return dict(
            tam={**tam, "workloads": chosen},
            controls={**self.controls[ns], "listenerSource": listener},
            target=ns,
            namespaces=sorted({w["namespace"] for w in chosen}),
        )

    def config(self, bound):
        return {
            "tam": "tam.json",
            "controls": "controls.json",
            "context": self.context,
            "namespaces": bound["namespaces"],
            "strategy": "full-matrix",
            "attempts": 3,
            "timeout": 2,
            "max-probe-pods": 20,
            "max-measurement-attempts": 150,
            "max-total-attempts": 900,
            "manifests": [self.manifests[n] for n in bound["namespaces"]],
        }



def summarize_batch(project, batch):
    """Keep each CLI result bound to its own witness, OAM and run ID."""
    states = ("match", "over-permission", "under-permission")
    totals = dict.fromkeys(states, 0)
    targets = {w["id"]: w["namespace"] for w in project["tam"]["workloads"]}
    pending = {r["id"]: r for r in project["tam"]["relations"]}
    total = len(pending)
    completed = 0
    for item in batch["items"]:
        report = item.get("report") or {}
        rows = report.get("relations", [])
        code = item.get("meta", {}).get("code")
        valid = (
            code in (0, 1)
            and report.get("runtimeExecuted") is True
            and report.get("runtimeStatus") == "complete"
            and report.get("exitCode") == code
            and len(rows) == item["count"]
            and len({r["relationId"] for r in rows}) == len(rows)
            and all(
                r["relationId"] in pending
                and targets[pending[r["relationId"]]["destination"]] == item["target"]
                and r["classification"] in states
                and all(r[k] == pending[r["relationId"]][k] for k in
                        ("source", "destination", "expected", "port", "protocol"))
                for r in rows
            )
            and bool(code) == any(r["classification"] != "match" for r in rows)
        )
        if valid:
            completed += 1
            for row in rows:
                pending.pop(row["relationId"])
                totals[row["classification"]] += 1
        item["complete"] = valid
    complete = completed == batch["count"] and not pending and not batch["cancelled"]
    batch.update(
        context=project["context"],
        status=("pass" if totals["match"] == total else "drift") if complete else "incomplete",
        completed=completed,
        pendingTargets=[c["target"] for c in project["children"][len(batch["items"]):]],
        summary={**totals, "totalRelations": total, "unconfirmed": list(pending)},
    )
