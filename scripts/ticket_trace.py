"""Trace the frozen Train Ticket candidate TAM to pinned references and controls."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.benchmark_ports import audit
from scripts.build_s4_profiles import build
from scripts.score_single_node import check

ROOT = Path(__file__).resolve().parents[1] / "benchmarks/applications/train-ticket"


def read(path):
    return json.loads(path.read_bytes())


def trace(root=ROOT):
    lock = read(root / "source-lock.json")
    generated = root / "generated"
    check(read(generated / "profile.json")["sourceCommit"] == lock["commit"], "Wrong revision")
    for name, meta in lock["files"].items():
        data = (root / "upstream" / name).read_bytes()
        check(hashlib.sha256(data).hexdigest() == meta["sha256"], name)
    with TemporaryDirectory() as folder:
        rebuilt = Path(folder) / "candidate"
        build(root, rebuilt)
        for name in ("app.json", "tam.json", "connectivity.json"):
            check(read(rebuilt / name) == read(generated / name), name)
    tam = read(generated / "tam.json")
    audit(read(generated / "app.json"), tam)
    connections = read(generated / "connectivity.json")["connections"]
    by_key = {(x["source"], x["destination"], x["port"], x["protocol"]): x for x in connections}
    check(len(by_key) == len(connections), "Duplicate edge")
    rows = []
    for r in tam["relations"]:
        row = dict(r)
        if r["expected"] == "deny":
            check(r["source"] == "npg-outsider", r["id"])
            row.update(basis="outsider-control", references=0, links="")
        else:
            edge = by_key.pop((r["source"], r["destination"], r["port"], r["protocol"]))
            links = []
            kinds = set()
            for e in edge["evidence"]:
                name = e["file"]
                check(name.split("/")[0] == r["source"], name)
                url = lock["files"][name]["url"]
                check(url == f"{lock['repository']}/blob/{lock['commit']}/{name}", name)
                if "line" in e:
                    url += f"#L{e['line']}"
                    kinds.add("url")
                else:
                    check(e["key"] == "spring.data.mongodb", name)
                    kinds.add("mongodb-default" if "placeholder" in e else "mongodb")
                links.append(url)
            check(len(kinds) == 1, r["id"])
            row.update(basis=kinds.pop(), references=len(links), links=" | ".join(links))
        rows.append(row)
    check(not by_key, "Unused edge")
    return rows


if __name__ == "__main__":
    rows = trace()
    with Path(sys.argv[1]).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "source", "destination", "port",
                                                    "protocol", "expected", "basis", "references", "links"])
        writer.writeheader()
        writer.writerows(rows)
