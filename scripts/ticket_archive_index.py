"""Replay the archived 16 + 10 + 8 pairs and index relation-level observations."""
import csv
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts import ticket_runtime_coverage as initial, replay_ticket_groups as groups
from scripts import ticket_group_order as orders, ticket_database_summary as database
from scripts.ticket_groups import DOCS, SOURCE, check, read

FIRST = "NetPolGuard-TrainTicket-16pairs-2673d30e.zip"
DIGEST = "a803323cf0188b2f3e4ba2ab631b8cdfab4c3ae8d26362fe69dc5520f3ef199e"


def unpack(source, target, expected):
    check(sha256(source.read_bytes()).hexdigest() == expected, f"Archive mismatch {source.name}")
    with ZipFile(source) as z:
        paths = z.namelist()
        check(len(paths) == len(set(p.casefold() for p in paths)) and all(
            not p.startswith("/") and "\\" not in p and ":" not in p and
            not {"", ".", ".."}.intersection(p.rstrip("/").split("/")) for p in paths), "Archive paths")
        z.extractall(target)


def index(tam, trials):
    rows = {r["id"]: dict(**r, fullPairs=[], selectedPairs=[], driftPairs=[]) for r in tam["relations"]}
    check(len(rows) == len(tam["relations"]), "Duplicate TAM id")
    seen = set()
    for name, full, selected, drift in trials:
        check(name not in seen, "Duplicate pair")
        seen.add(name)
        check(len(set(full)) == len(full) and len(set(selected)) == len(selected)
              and drift.keys() <= set(selected) <= set(full) <= rows.keys(), "Scope")
        for rid in full:
            row = rows[rid]
            row["fullPairs"].append(name)
            if rid in selected:
                row["selectedPairs"].append(name)
            if rid in drift:
                check(drift[rid] == {"allow": "under-permission", "deny": "over-permission"}[row["expected"]],
                      "Unexpected direction")
                row["driftPairs"].append(name)
    return [rows[k] for k in sorted(rows)]


def verify(archives, tmp):
    root = tmp / "runs"
    root.mkdir()
    unpack(archives / FIRST, root, DIGEST)
    first = initial.replay(root)
    check(first == read(DOCS / "ticket-coverage.json"), "Historical replay")
    labels = [(meta[3], row["full"], row["selected"], row["drift"])
              for meta, row in zip(initial.trials(), first["trials"], strict=True)]
    expected = read(DOCS / "ticket-combined-runtime.json")
    order = read(DOCS / "ticket-group-order.json")
    hashes = {a["artifact"]: a["sha256"] for a in read(DOCS / "ticket-groups-artifacts.json")}
    for pair in order["pairs"]:
        for name, digest in zip(pair["artifacts"], pair["sha256"], strict=True):
            check(name not in hashes, "Repeated archive")
            hashes[name] = digest
    left = [root / t["artifact"] for t in expected["trials"]]
    right = [root / p["artifacts"][1] for p in order["pairs"]]
    for folder in left + right:
        path = tmp / ("NetPolGuard-" + folder.name + ".zip")
        path.write_bytes((archives / path.name).read_bytes())
        unpack(path, folder, hashes[folder.name])
    result = groups.replay(left)
    check(result == expected, "Combined replay")
    check(database.summarize(result, tmp) == read(DOCS / "ticket-database-summary.json"), "Summary")
    check(orders.analyze(root, right) == order, "Order replay")
    for folder in left + right:
        full = [r["id"] for r in read(folder / "trial/tam.json")["relations"]]
        selected = read(folder / "trial/plan.json")["selected"]
        drift = read(folder / "trial/comparison.json")["referenceDrift"]
        labels.append((folder.name, full, selected, drift))
    runs = set()
    for name, *_ in labels:
        for stage in ("open", "baseline", "reference", "selected", "restore"):
            uid = read(root / name / "trial" / stage / "synthetic/evidence.json")["runId"]
            check(uid and uid not in runs, "Repeated stage")
            runs.add(uid)
    check(len(runs) == 170, "Missing stage")
    return index(read(SOURCE / "tam.json"), labels)


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    with TemporaryDirectory() as work:
        rows = verify(archives, Path(work))
    with output.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "|".join(v) if isinstance(v, list) else v for k, v in row.items()})
