"""Counterfactual single-replica sampling of existing full-matrix TCP observations."""
from pathlib import Path
import json
import sys
import zipfile

from scripts.replay_multinode_archives import verify, DOCS, read, save, check


def project(tam, oam, side, nodes):
    expected = {r["id"]: r["expected"] for r in tam["relations"]}
    attempts = {a["probeId"]: a["outcome"] for a in oam["attempts"]}
    check(len(attempts) == len(oam["attempts"]) == len(oam["plan"]), "One attempt per pair required")
    rows = {k: {} for k in expected}
    for pair in oam["plan"]:
        rid, node = pair["relationId"], pair[side]["node"]
        outcome = attempts[pair["id"]]
        check(node in nodes and node not in rows[rid] and outcome in ("connected", "timeout"), "Invalid path")
        rows[rid][node] = outcome
    for rid, values in rows.items():
        replicated = side == "destination" or rid == "frontend-to-api"
        check(len(values) == (2 if replicated else 1), "Incomplete replica inventory")
    def drift(node):
        result = {}
        for rid, paths in rows.items():
            values = paths.values() if node is None or len(paths) == 1 else [paths[node]]
            if any((v == "connected") != (expected[rid] == "allow") for v in values):
                result[rid] = "under-permission" if expected[rid] == "allow" else "over-permission"
        return result
    full = drift(None)
    return dict(full=full, keepA=drift(nodes[0]), keepB=drift(nodes[1]),
                allAttempts=len(attempts), sampledAttempts=len(rows))


def replay(folder):
    check(verify(folder) == read(DOCS / "multinode-totals.json"), "Unverified archives")
    rows = []
    for name in read(DOCS / "multinode-archives.json"):
        with zipfile.ZipFile(folder / name) as z:
            def load(key):
                return json.loads(z.read(key))
            replayed = load("replay.json")["stages"]
            for layout, cfg in load("trial/inputs/manifest.json").items():
                if layout in ("same-node", "cross-node"):
                    continue
                side, unit = ("source", "frontend") if layout.endswith("source") else ("destination", "api")
                nodes = cfg["expectedNodes"][unit]
                for stage, ref in replayed[layout].items():
                    prefix = f"trial/{layout}/{stage}/"
                    result = project(load(prefix+"tam.json"), load(prefix+"oam.json"), side, nodes)
                    check(result["full"] == ref["observed"], "Full drift mismatch")
                    rows.append(dict(run=name.split("-")[-2], layout=layout, stage=stage, **result))
    check(len(rows) == 30, "Missing stages")
    return dict(runtimeExecuted=False, stages=rows,
                fullAlerts=sum(bool(r["full"]) for r in rows),
                missed={k: sum(r[k] != r["full"] for r in rows) for k in ("keepA", "keepB")},
                fullAttempts=sum(r["allAttempts"] for r in rows),
                sampledAttempts=sum(r["sampledAttempts"] for r in rows))


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
