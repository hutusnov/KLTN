"""Opt-in source comparison for the isolated, single-node kltn-s2 fixture only."""
from datetime import datetime
from ipaddress import ip_address, ip_network
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("frontend", "control", "outsider")
CLIENT = """import json, os, socket, sys, time
from concurrent.futures import ThreadPoolExecutor
def observe(ip):
    start = time.time()
    try:
        with socket.create_connection((ip, 8080), timeout=1.5):
            result = 'connected'
    except TimeoutError:
        result = 'timeout'
    except OSError:
        result = 'error'
    return dict(uid=os.environ['POD_UID'], ip=ip, start=start, end=time.time(), outcome=result)
with ThreadPoolExecutor(max_workers=2) as pool:
    for i in range(2100):
        for row in pool.map(observe, sys.argv[1:]):
            print(json.dumps(row), flush=True)
        time.sleep(1)
"""


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def fixture(pods):
    ips = []
    for pod in pods:
        meta = pod["metadata"]
        ip = ip_address(pod["status"]["podIP"])
        check(meta["namespace"] == "kltn-s2" and meta["labels"]["app"] == "api"
              and not meta.get("deletionTimestamp") and ip in ip_network("10.244.0.0/16")
              and any(c["type"] == "Ready" and c["status"] == "True" for c in pod["status"]["conditions"]),
              "Expected ready fixture API Pod")
        ips.append(str(ip))
    check(len(ips) == len(set(ips)) == 2, "Expected two API addresses")
    docs = list(yaml.safe_load_all((ROOT / "examples/runtime/app.yaml").read_text(encoding="utf8")))
    clients = [d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] in SOURCES]
    check(len(clients) == 3, "Source deployments")
    for d in clients:
        container, = d["spec"]["template"]["spec"]["containers"]
        container["command"] = ["python3", "-c", CLIENT, *sorted(ips)]
        container["env"] = [{"name": "POD_UID", "valueFrom": {"fieldRef": {"fieldPath": "metadata.uid"}}}]
    return dict(apiVersion="v1", kind="List", items=clients)


def compare_sources(e, logs):
    check(e["inventoryStable"] is True and not e.get("stabilityError") and e["status"] == "complete",
          "Incomplete probe")
    inventory = e["originalInventory"]
    samples = e["samples"]
    check(len(samples) == 18 and len(inventory["api"]) == 2, "Expected 18 attempts")
    check(len({p["uid"] for p in inventory["api"]}) == len({p["ip"] for p in inventory["api"]}) == 2,
          "Duplicate API identity")
    results = []
    for src in SOURCES:
        original, = inventory[src]
        probe, = e["sourceInventory"][src]
        check(probe["uid"] != original["uid"] and any(
            m["originalUID"] == original["uid"] and m["probeName"] == probe["name"]
            and m["namespace"] == original["namespace"] for m in e["sourceMapping"]), "Source mapping")
        for dst in inventory["api"]:
            attempts = [s for s in samples if s["sourcePod"] == probe["uid"] and s["destinationPod"] == dst["uid"]]
            check(len(attempts) == 3 and all(s["port"] == 8080 and s["protocol"] == "TCP" for s in attempts),
                  "Wrong attempts")
            attempts.sort(key=lambda s: s["attempt"])
            check([s["attempt"] for s in attempts] == [1, 2, 3], "Duplicate or missing attempt")
            times = [datetime.fromisoformat(s[k]) for s in attempts for k in ("startedAt", "endedAt")]
            check(all(t.tzinfo is not None for t in times) and times == sorted(times),
                  "Invalid attempt timestamps")
            start, end = times[0].timestamp(), times[-1].timestamp()
            direct = [r for r in logs[src] if r["uid"] == original["uid"] and r["ip"] == dst["ip"]
                      and start <= r["start"] <= r["end"] <= end]
            raw = sorted({s["rawOutcome"] for s in attempts})
            actual = sorted({r["outcome"] for r in direct})
            status = "inconclusive"
            if (len({r["start"] for r in direct}) >= 3 and len(raw) == len(actual) == 1
                    and set(raw + actual) <= {"connected", "timeout"}):
                status = "agree" if raw == actual else "disagree"
            results.append(dict(source=src, sourceUid=original["uid"], probeUid=probe["uid"],
                                destinationUid=dst["uid"], windowStart=times[0].isoformat(),
                                windowEnd=times[-1].isoformat(), directCount=len(direct), direct=actual,
                                probe=raw, status=status))
    return results


def replay(root):
    logs = {src: [json.loads(line) for line in (root / ("client-"+src+".txt")).read_text().splitlines()]
            for src in SOURCES}
    pods = json.loads((root / "api-before.txt").read_text())["items"]
    check(fixture(pods) == json.loads((root / "client-fixture.json").read_text()), "Client fixture mismatch")
    expected = {(p["metadata"]["uid"], p["status"]["podIP"]) for p in pods}
    result = {}
    for stage in ("baseline", "blocked", "open", "restored"):
        e = json.loads((root / stage / "evidence.json").read_text(encoding="utf8"))
        check({(p["uid"], p["ip"]) for p in e["originalInventory"]["api"]} == expected,
              "API endpoints changed")
        result[stage] = compare_sources(e, logs)
    return result

def prepare_clients(kube, execute, root):
    get = ["get", "pods", "-n", "kltn-s2", "-l", "app=api", "-o", "json"]
    check(execute(kube + get, "api-before") == 0, "Cannot read API Pods")
    pods = json.loads((root / "api-before.txt").read_text())["items"]
    manifest = root / "client-fixture.json"
    manifest.write_text(json.dumps(fixture(pods), indent=2), encoding="utf8")
    check(execute(kube + ["apply", "-f", str(manifest.resolve())], "apply-clients") == 0, "Client apply failed")
    check(execute(kube + ["rollout", "status", "deployment", "-n", "kltn-s2", "--timeout=180s"],
                  "clients-ready") == 0, "Client readiness failed")


def collect_clients(kube, execute, root):
    inventory = json.loads((root / "baseline/evidence.json").read_text())["originalInventory"]
    for src in SOURCES:
        pod, = inventory[src]
        check(pod["namespace"] == "kltn-s2" and pod["name"].startswith(src+"-"), "Unexpected client")
        check(execute(kube + ["logs", "-n", "kltn-s2", pod["name"], "-c", "app"], "client-"+src) == 0,
              "Missing client logs")
    result = replay(root)
    (root / "source-parity.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    check(all(r["status"] == "agree" for rows in result.values() for r in rows), "Source comparison incomplete or different")
