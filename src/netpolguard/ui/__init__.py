"""Local-only workbench. No client-specified paths, commands or cluster credentials."""

from datetime import datetime, timezone
import difflib
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from uuid import uuid4

import yaml

from ..documents import load_document
from ..remediation.core import propose_rule
from ..change_analyzer import load_snapshot
from .guide import CATALOG, discover, inventory, problems, scope, template
from .demo import example
from .live import ProbeProfile, summarize_batch

HERE = Path(__file__).resolve().parent
MODES = {
    "full": ("full-matrix", "namespace-endpoints-v1"),
    "s1": ("change-aware", "namespace-endpoints-v1"),
    "s2": ("change-aware", "relation-endpoints-v1"),
}


def write(path, data):
    with path.open("x", encoding="utf8") as file:
        json.dump(data, file, ensure_ascii=False, allow_nan=False)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def key(value):
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{32}|demo", value):
        raise ValueError("Mã không hợp lệ")
    return value


def dump(value):
    return yaml.safe_dump(value, sort_keys=False, allow_unicode=True)


def parse(raw):
    with tempfile.TemporaryDirectory() as temp:
        f = Path(temp) / "input.yaml"
        f.write_text(raw, encoding="utf8")
        return load_document(f)


def cli(args, kube=None):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=str(HERE.parents[1]))
    env.pop("NETPOLGUARD_UI_PROGRESS", None)
    if args[0] == "test" and "--live" in args:
        env["NETPOLGUARD_UI_PROGRESS"] = str(Path(args[2]).parent)
    if kube:
        env["KUBECONFIG"] = str(kube)
    result = subprocess.run(
        [sys.executable, "-m", "netpolguard", *args],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
    )
    return result.returncode, (result.stdout + result.stderr).strip()


class Workbench:
    def __init__(
        self,
        root,
        live=None,
        discovery=None,
        probe_profile=None,
        model=None,
        endpoint=None,
    ):
        self.discovery = scope(**discovery) if discovery else None
        self.profile = (
            ProbeProfile(probe_profile, self.discovery) if probe_profile else None
        )
        self.root = Path(root).resolve()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.live = Path(live).resolve() if live else None
        self.live_hash = (
            sha256(self.live.read_bytes()).hexdigest() if self.live else None
        )
        self.lock = threading.Lock()
        self.model_lock = threading.Lock()
        self.model = model
        self.active = None
        if model:
            from ..remediation.local import endpoint_url

            self.endpoint = endpoint_url(endpoint)
        if not (self.root / "demo").exists():
            self.save(example(), "demo")

    def save(self, data, project=None, binding=None):
        name = data["name"].strip()
        if not name or len(name) > 80:
            raise ValueError("Tên dự án phải có từ 1 đến 80 ký tự.")
        issues = problems(data["tam"], data.get("oam"))
        if issues:
            raise ValueError(
                " • ".join(
                    i["source"] + i["path"] + " " + i["message"] for i in issues[:4]
                )
            )
        obj = {
            k: data[k]
            for k in ("name", "tam", "oam", "before", "after", "baseline", "policy")
            if data.get(k) is not None
        }
        if binding:
            obj.update(
                binding=self.profile.signature,
                context=self.profile.context,
                namespaces=binding["namespaces"],
                target=binding["target"],
                cni="cilium",
                mode="full",
            )
        if project == "demo":
            obj["samples"] = data["samples"]
        folder = self.root / (project or uuid4().hex)
        folder.mkdir()
        write(folder / "project.json", obj)
        return folder.name

    def folder(self, project):
        if self.live and project == "live":
            return self.root / ("cluster-" + self.live_hash)
        return self.root / key(project)

    def state(self, project):
        folders = [
            p
            for p in self.root.iterdir()
            if re.fullmatch("[a-f0-9]{32}|demo", p.name)
            and not p.is_symlink()
            and (p / "project.json").is_file()
        ]
        projects = {p.name: read(p / "project.json")["name"] for p in folders}
        if self.live and sha256(self.live.read_bytes()).hexdigest() != self.live_hash:
            raise ValueError(
                "Cấu hình cụm đã thay đổi. Khởi động lại Web UI để xác nhận."
            )
        cfg = load_document(self.live) if self.live else {}
        if self.live:
            projects["live"] = "Kubernetes · " + cfg["context"]
        folder = self.folder(project)
        if project == "live":
            obj = dict(
                name=projects[project],
                tam=load_document(self.live.parent / cfg["tam"]),
                context=cfg["context"],
                namespaces=cfg["namespaces"],
                cni=cfg.get("cni", "cilium"),
                mode="full"
                if cfg.get("strategy", "full-matrix") == "full-matrix"
                else (
                    "s2"
                    if cfg.get("selectionRule") == "relation-endpoints-v1"
                    else "s1"
                ),
            )
        else:
            obj = read(folder / "project.json")
        batch = None
        if (folder / "group.json").exists():
            obj["children"] = read(folder / "group.json")
            latest = max(
                folder.glob("batch-*.json"),
                key=lambda p: p.stat().st_mtime_ns,
                default=None,
            )
            if latest:
                batch = read(latest)
        history = sorted(
            (read(p) for p in folder.glob("*/meta.json")),
            key=lambda m: m["time"],
            reverse=True,
        )
        return dict(
            projects=projects,
            project=obj,
            history=history,
            id=project,
            catalog=CATALOG,
            batch=batch,
            model=self.model,
            canProbe=bool(self.profile),
            discovery=scope(cfg["context"], cfg["namespaces"])
            if self.live
            else self.discovery,
        )

    def run(self, project, mode, action, confirm=None, replay=None, changes=None):
        state = self.state(project)
        obj = state["project"]
        guided = "binding" in obj
        live = project == "live" or guided
        if guided and (
            not self.profile
            or self.profile.signature != obj["binding"]
            or replay is not None
        ):
            raise ValueError("Dự án cần đúng cấu hình đo và không nhận OAM phát lại.")
        if action not in ("plan", "test", "doctor", "validate") or mode not in MODES:
            raise ValueError("Lệnh không hợp lệ")
        if obj.get("children"):
            raise ValueError("Chọn chạy nhóm hoặc mở từng dự án con.")
        if live and (
            (mode != obj["mode"] and not (guided and changes))
            or (action == "test" and confirm != obj["context"])
        ):
            raise ValueError("Xác nhận lại cấu hình cụm.")
        if guided:
            bound = self.profile.bind(obj["tam"], discover(self.discovery))
            if bound["tam"] != obj["tam"]:
                raise ValueError("Phạm vi đo không còn khớp.")
        uid = uuid4().hex
        folder = self.folder(project) / uid
        folder.mkdir(parents=True)
        if guided:
            cfg = self.profile.config(bound)
            write(folder / "tam.json", obj["tam"])
            write(folder / "controls.json", bound["controls"])
            if mode != "full":
                if not isinstance(changes, dict):
                    raise ValueError("Thiếu thông tin thay đổi.")
                cfg["strategy"], cfg["selectionRule"] = MODES[mode]
                for side in ("before", "after"):
                    value = changes.get(side)
                    if (
                        not isinstance(value, str)
                        or not value.strip()
                        or len(value) > 1048576
                    ):
                        raise ValueError("Chọn hai tệp cấu hình trước và sau thay đổi.")
                    target = folder / (side + ".yaml")
                    target.write_text(value, encoding="utf8")
                    load_snapshot([str(target)])
                    cfg[side] = target.name
                if changes.get("sameTam") is True:
                    cfg["baseline-tam"] = "tam.json"
                else:
                    old = parse(changes["baseline"])
                    if problems(old):
                        raise ValueError("TAM gốc không hợp lệ.")
                    write(folder / "baseline.json", old)
                    cfg["baseline-tam"] = "baseline.json"
        elif live:
            cfg = load_document(self.live)
            for item in ["tam", "controls", "before", "after", "baseline-tam"]:
                if item in cfg:
                    cfg[item] = str(self.live.parent / cfg[item])
            cfg["manifests"] = [str(self.live.parent / p) for p in cfg["manifests"]]
            if cfg["context"] != obj["context"]:
                raise ValueError("Context đã thay đổi.")
        else:
            strategy, rule = MODES[mode]
            cfg = dict(strategy=strategy, selectionRule=rule, tam="tam.json")
            write(folder / "tam.json", obj["tam"])
            oam = (
                parse(replay)
                if replay
                else obj.get("samples", {}).get(mode, obj.get("oam"))
            )
            if oam:
                cfg["oam"] = "oam.json"
                write(folder / "oam.json", oam)
            if mode != "full":
                for k in ("before", "after", "baseline"):
                    if not obj.get(k):
                        raise ValueError(
                            "S1/S2 cần TAM gốc và cấu hình trước, sau thay đổi."
                        )
                    filename = k + ".yaml"
                    cfg["baseline-tam" if k == "baseline" else k] = filename
                    value = obj[k]
                    docs = value if isinstance(value, list) else [value]
                    (folder / filename).write_text(
                        yaml.safe_dump_all(docs), encoding="utf8"
                    )
        cfg["output"] = "reports"
        path = folder / "config.json"
        write(path, cfg)
        args = [action, "-c", str(path)]
        if live and action in ("test", "doctor"):
            args.append("--live")
        if live and action == "test" and self.active:
            self.active.update(folder=folder, target=obj.get("target"), uid=uid)
            if self.active.get("cancel"):
                (folder / "cancel").touch()
        code, log = cli(args, self.profile.kube) if guided else cli(args)
        meta = dict(
            id=uid,
            mode=mode,
            code=code,
            action=action,
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        write(folder / "log.json", log)
        if action == "test":
            write(folder / "meta.json", meta)
        return self.result(project, uid, meta)

    def result(self, project, uid, meta=None):
        folder = self.folder(project) / key(uid)
        report = next((folder / "reports").rglob("report.json"), None)
        plan = report.parent / "logical-plan.json" if report else None
        return dict(
            fallback=read(plan).get("fallbackReason")
            if plan and plan.is_file()
            else None,
            meta=meta or read(folder / "meta.json"),
            log=read(folder / "log.json"),
            report=read(report) if report else None,
            tam=read(report.parent / "tam.json")
            if report and (report.parent / "tam.json").exists()
            else None,
        )

    def handle(self, body):
        op = body["op"]
        project = body.get("id", "demo")
        if op == "state":
            return self.state(project)
        if op == "result":
            return self.result(project, body["run"])
        if op == "template":
            return template(body["code"])
        if op in ("progress", "cancel"):
            active = self.active
            if not active or active["project"] != project:
                return dict(busy=False)
            folder = active.get("folder")
            if op == "cancel":
                if body.get("ticket") != active["ticket"]:
                    raise ValueError("Lượt đo đã thay đổi.")
                active["cancel"] = True
                if folder:
                    (folder / "cancel").touch()
            status = {}
            if folder and (folder / "progress.json").exists():
                status = read(folder / "progress.json")
            return dict(
                busy=True,
                ticket=active["ticket"],
                seconds=int(time.monotonic() - active["start"]),
                cancel=active.get("cancel", False),
                target=active.get("target"),
                **status,
            )
        if op == "discover":
            selection = self.state("demo")["discovery"]
            if not selection or body.get("confirm") != selection["context"]:
                raise ValueError("Chưa cho phép đọc cụm hoặc context không đúng.")
            chosen = body.get("namespaces", selection["namespaces"])
            if (
                not isinstance(chosen, list)
                or not chosen
                or not set(chosen) <= set(selection["namespaces"])
            ):
                raise ValueError("Chọn namespace được phép đọc.")
            return discover(scope(selection["context"], chosen))
        if op == "prepare":
            if not self.profile or body.get("confirm") != self.profile.context:
                raise ValueError("Chưa bật quyền đo trên cụm này.")
            inventory_now = discover(self.discovery)
            if body.get("split", True) is True:
                tam = body["tam"]
                if problems(tam):
                    raise ValueError("TAM không hợp lệ.")
                ns = {w["id"]: w["namespace"] for w in tam["workloads"]}
                groups = {}
                for r in tam["relations"]:
                    groups.setdefault(ns[r["destination"]], []).append(r)
                if len(groups) > 1:
                    parts = [
                        self.profile.bind({**tam, "relations": rows}, inventory_now)
                        for rows in groups.values()
                    ]
                    title = body["name"].strip()
                    if not 1 <= len(title) <= 80:
                        raise ValueError("Tên dự án từ 1 đến 80 ký tự.")
                    children = []
                    for part in parts:
                        child = self.save(
                            dict(
                                name=title[:14] + " / " + part["target"],
                                tam=part["tam"],
                            ),
                            binding=part,
                        )
                        children.append(
                            dict(
                                id=child,
                                target=part["target"],
                                count=len(part["tam"]["relations"]),
                            )
                        )
                    root = self.save(
                        dict(name=title, tam=tam),
                        binding=dict(
                            target="Nhiều đích", namespaces=sorted({n for part in parts for n in part["namespaces"]})
                        ),
                    )
                    write(self.folder(root) / "group.json", children)
                    return dict(id=root)
            bound = self.profile.bind(body["tam"], inventory_now)
            return dict(
                id=self.save(dict(tam=bound["tam"], name=body["name"]), binding=bound)
            )
        if op == "check":
            tam = body.get("tam")
            oam = body.get("oam")
            if isinstance(tam, str):
                tam = parse(tam)
            if isinstance(oam, str):
                oam = parse(oam) if oam.strip() else None
            return dict(issues=problems(tam, oam))
        if op in ("draft", "inventory"):
            with tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "app.yaml"
                path.write_text(body["manifests"], encoding="utf8")
                if op == "inventory":
                    return inventory(load_snapshot([str(path)]))
                code, log = cli(
                    [
                        "init",
                        "-c",
                        str(path.parent / "project.yaml"),
                        "--manifests",
                        str(path),
                    ]
                )
                if code:
                    raise ValueError(log[:1200])
                return load_document(path.parent / "tam.yaml")
        if op == "save":
            data = body["data"]
            for k in ("tam", "oam", "before", "after", "baseline", "policy"):
                if isinstance(data.get(k), str):
                    data[k] = parse(data[k]) if data[k].strip() else None
            return self.state(self.save(data))
        if op == "yaml":
            issues = problems(body["data"])
            if issues:
                raise ValueError(issues[0]["message"])
            return dict(text=dump(body["data"]))
        if op in ("patch", "artifact"):
            obj = self.state(project)["project"]
            folder = self.folder(project) / key(body["run"]) / "reports"
            reports = list(folder.rglob("report.json"))
            if len(reports) != 1:
                raise ValueError("Không tìm thấy một báo cáo duy nhất.")
            archive = reports[0].parent
            if op == "artifact":
                name = body["file"]
                if name not in (
                    "tam.json",
                    "oam.json",
                    "logical-plan.json",
                    "evidence.json",
                ):
                    raise ValueError("Tệp không hợp lệ.")
                return read(archive / name)
            policy = parse(body["policy"]) if body.get("policy") else obj.get("policy")
            if body.get("useModel") is True:
                if not self.model or not self.model_lock.acquire(False):
                    raise ValueError("Mô hình chưa được bật hoặc đang bận.")
                try:
                    from ..remediation.local import generate

                    output = folder.parent / ("local-" + uuid4().hex)
                    result = generate(
                        read(archive / "tam.json"),
                        read(archive / "oam.json"),
                        policy,
                        body["relation"],
                        self.model,
                        self.endpoint,
                        output,
                    )
                    if result["status"] != "prepared-unverified":
                        raise ValueError(
                            "Không nhận bản vá. "
                            + result.get("error", "Kiểm tra mô hình.")[:360]
                        )
                    proposal = read(output / "proposal.json")
                    # A preservation check alone cannot tell if a missing grant was added.
                    from ..remediation.screen import declared_grants

                    if proposal["targetClassification"] == "under-permission":
                        target = proposal["targetRelationId"]
                        tam = read(archive / "tam.json")
                        if target not in (
                            declared_grants(tam, proposal["after"], "allow")
                            - declared_grants(tam, proposal["before"], "allow")
                        ):
                            raise ValueError(
                                f"Không nhận bản vá. Chính sách chưa bổ sung quyền cho {target}."
                            )
                finally:
                    self.model_lock.release()
            else:
                proposal = propose_rule(
                    read(archive / "tam.json"),
                    read(archive / "oam.json"),
                    policy,
                    body["relation"],
                )
            before, after = [dump(proposal[k]) for k in ("before", "after")]
            diff = "".join(
                difflib.unified_diff(
                    before.splitlines(True),
                    after.splitlines(True),
                    "policy.yaml",
                    "candidate.yaml",
                )
            )
            return dict(proposal=proposal, diff=diff, yaml=after)
        if op == "run":
            if not self.lock.acquire(False):
                raise ValueError("Một lượt kiểm tra đang chạy.")
            try:
                if body["action"] == "test":
                    self.active = dict(
                        project=project, ticket=uuid4().hex, start=time.monotonic()
                    )
                obj = self.state(project)["project"]
                if obj.get("children"):
                    if (
                        body["action"] == "test"
                        and body.get("confirm") != obj["context"]
                    ):
                        raise ValueError("Nhập đúng context trước khi chạy nhóm.")
                    if (
                        not self.profile
                        or obj["binding"] != self.profile.signature
                        or body["mode"] != "full"
                        or body.get("replay") is not None
                    ):
                        raise ValueError("Nhóm cần đúng cấu hình toàn ma trận.")
                    results = []
                    for child in obj["children"]:
                        if self.active and self.active.get("cancel"):
                            break
                        if self.active:
                            self.active.update(target=child["target"], folder=None)
                        try:
                            item = self.run(
                                child["id"], "full", body["action"], body.get("confirm")
                            )
                        except (ValueError, OSError) as exc:
                            results.append({**child, "error": str(exc)})
                            break
                        results.append(
                            {
                                **child,
                                "log": item["log"][:1400],
                                "meta": item["meta"],
                                "report": {
                                    **{k: item["report"].get(k) for k in (
                                        "summary", "runId", "tamSha256", "runtimeExecuted",
                                        "runtimeStatus", "exitCode",
                                    )},
                                    "relations": [
                                        {k: v for k, v in row.items() if k != "probes"}
                                        for row in item["report"].get("relations", [])
                                    ],
                                } if item["report"] else None,
                            }
                        )
                        if item["meta"]["code"] not in (0, 1):
                            break
                    batch = dict(
                        items=results,
                        count=len(obj["children"]),
                        cancelled=bool(self.active and self.active.get("cancel")),
                    )
                    if body["action"] == "test":
                        summarize_batch(obj, batch)
                        write(
                            self.folder(project) / ("batch-" + uuid4().hex + ".json"),
                            batch,
                        )
                    return batch
                return self.run(
                    project,
                    body["mode"],
                    body["action"],
                    body.get("confirm"),
                    body.get("replay"),
                    body.get("changes"),
                )
            finally:
                self.active = None
                self.lock.release()
        raise ValueError("Unknown operation")


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    def send_body(self, code, value, mime="application/json"):
        data = (
            json.dumps(value, ensure_ascii=False).encode()
            if mime == "application/json"
            else value
        )
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        files = {
            "/": ("index.html", "text/html"),
            "/ui.css": ("ui.css", "text/css"),
            "/ui.js": ("ui.js", "text/javascript"),
        }
        if self.headers.get("Host") != self.server.host or self.path not in files:
            return self.send_error(404)
        name, mime = files[self.path]
        self.send_body(
            200,
            (HERE / name)
            .read_bytes()
            .replace(b"__TOKEN__", self.server.token.encode()),
            mime,
        )

    def do_POST(self):
        if (
            self.path != "/api"
            or self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get("X-NetPolGuard") != self.server.token
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8 * 1024 * 1024:
                return self.send_error(413)
            value = self.server.app.handle(json.loads(self.rfile.read(size)))
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            AttributeError,
            RecursionError,
        ) as exc:
            return self.send_body(400, dict(error=str(exc)[:1600]))
        self.send_body(200, value)


def create_server(app, port):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = False
    server.host = "127.0.0.1:" + str(server.server_port)
    server.app = app
    server.token = secrets.token_hex(32)
    return server


def serve(args):
    discovery = None
    if getattr(args, "probe_profile", None) and not (
        args.discover_context or args.namespace
    ):
        try:
            profile = load_document(Path(args.probe_profile))
            args.discover_context = profile["context"]
            args.namespace = list(profile["targets"])
        except (OSError, KeyError, ValueError, TypeError) as exc:
            print("Không đọc được cấu hình đo:", exc, file=sys.stderr)
            return 2
    if args.discover_context or args.namespace:
        if args.live_config:
            print(
                "Use --live-config alone or --discover-context with --namespace.",
                file=sys.stderr,
            )
            return 2
        try:
            discovery = scope(args.discover_context, args.namespace)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 2
    try:
        app = Workbench(
            args.data_dir or Path.home() / ".netpolguard" / "ui",
            args.live_config,
            discovery,
            getattr(args, "probe_profile", None),
            getattr(args, "local_model", None),
            getattr(args, "local_endpoint", None),
        )
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        print("Không khởi động được giao diện:", exc, file=sys.stderr)
        return 2
    with create_server(app, args.port) as server:
        url = "http://" + server.host
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
