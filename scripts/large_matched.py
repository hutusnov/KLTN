"""Compare identical case, repetition and order across three scale configurations."""
import csv
import json
from pathlib import Path
from statistics import median
import sys

from scripts.large_reduced import FULL, S2, progress, block_plan, collect, save, check
from scripts.recalculate_thesis import SMALL, pct

DOCS = Path(__file__).resolve().parents[1] / "docs/experiments"


def reference():
    def rows(name):
        with (DOCS / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    small = [dict(r, round=i) for i, name in enumerate(SMALL, 1) for r in rows(name)]
    medium = rows("s2-medium-final/pairs.csv")
    result = {}
    for profile, data in (("small", small), ("medium", medium)):
        table = {(int(r["round"]), int(r["index"])): r for r in data}
        check(len(data) == len(table) == 90, "Duplicate or missing pair")
        result[profile] = table
    return result


def stats(full, selected, a, b):
    check(a > 0 and b >= 0, "Attempt count")
    return dict(fullSeconds=full, selectedSeconds=selected, fullAttempts=a, selectedAttempts=b,
                timePct=pct(full, selected))


def compare(pairs, tables):
    rows = []
    for pair in pairs:
        slot = pair["round"], pair["index"]
        row = {k: pair[k] for k in ("round", "index", "key", "order")}
        for profile in ("small", "medium"):
            source = tables[profile][slot]
            check((source["case"], source["first"]) == (pair["key"], pair["order"][0]), "Order or case")
            row[profile] = stats(float(source["fullSeconds"]), float(source["s2Seconds"]),
                                 int(source["fullAttempts"]), int(source["s2Attempts"]))
            check(abs(row[profile]["timePct"] - float(source["reductionPct"])) < .01, "Time mismatch")
        t, n = pair["strategyWallSeconds"], pair["attempts"]
        row["large"] = stats(t[FULL], t[S2], n[FULL], n[S2])
        rows.append(row)
    summary = {}
    for k in ("small", "medium", "large"):
        values = [row[k]["timePct"] for row in rows]
        summary[k] = dict(minimum=min(values), median=median(values), maximum=max(values),
                          fullAttempts=sum(row[k]["fullAttempts"] for row in rows),
                          selectedAttempts=sum(row[k]["selectedAttempts"] for row in rows))
    return dict(rows=rows, timeReductionPctAndAttempts=summary)


def verify_environments(environments):
    """Only tiny boot-time memory differences may vary in the descriptive series."""
    sizes = []
    reference_env = None
    for env in environments:
        capacity = dict(env["capacity"])
        memory = capacity.pop("memory")
        check(memory.endswith("Ki") and memory[:-2].isdigit(), "Memory units")
        sizes.append(int(memory[:-2]))
        current = dict(env, capacity=capacity)
        check(reference_env in (None, current), "Different environment")
        reference_env = current
    check(min(sizes) > 0 and max(sizes) - min(sizes) <= 1024, "Memory spread exceeds 1 MiB")


def matched_blocks(plan, folders):
    pairs, blocks, ids = [], [], set()
    for i, root in enumerate(folders):
        if i:
            evidence = root.parent / ("memory.sh" if root.parent.name == "reduced25-a" else "prepare.sh")
            command = evidence.read_text()
            check("patch deployment teastore-image" in command and
                  '"/spec/template/spec/containers/0/resources/limits/memory","value":"1536Mi"' in command,
                  "Missing memory adjustment")
        block = collect(plan, [root], bounded=[root] if i == 0 else [])
        if not i:
            check([(r["round"], r["index"]) for r in block["pairs"]] == [(1, 0), (1, 1)],
                  "Expected the original two-pair block first")
        progress(plan, block)
        for file in root.rglob("evidence.json"):
            rid = json.loads(file.read_bytes())["runId"]
            check(rid and rid not in ids, "Repeated run ID across blocks")
            ids.add(rid)
        blocks.append(dict(environment=block["environment"],
                           slots=[[r["round"], r["index"]] for r in block["pairs"]]))
        pairs.extend(block["pairs"])
    verify_environments([b["environment"] for b in blocks])
    report = progress(plan, dict(profile="large", environment=blocks[0]["environment"],
                                 pairs=pairs, scheduleComplete=False))
    # The historical bounded block predates the teastore-image memory change.
    # Never report a pooled timing estimate across these two configurations.
    report.pop("overall")
    report.pop("byCase")
    tables = reference()
    report["strata"] = []
    for limit, group in ((768, pairs[:len(blocks[0]["slots"])]),
                         (1536, pairs[len(blocks[0]["slots"]):])):
        if not group:
            continue
        metrics = progress(plan, dict(profile="large", environment=blocks[0]["environment"],
                                      pairs=group, scheduleComplete=False))
        report["strata"].append(dict(teastoreImageLimitMiB=limit, overall=metrics["overall"],
                                     byCase=metrics["byCase"], matched=compare(group, tables)))
    lookup = {(p["round"], p["index"]): p for p in pairs}
    for group in report["strata"]:
        for row in group["matched"]["rows"]:
            pair = lookup[row["round"], row["index"]]
            row.update(referenceDrift=pair["referenceDrift"], selectedDrift=pair["selectedDrift"])
    report.update(blocks=blocks, descriptiveOnly=True)
    return report


if __name__ == "__main__":
    output, first, *other = map(Path, sys.argv[1:])
    plan = block_plan("large")
    save(output, matched_blocks(plan, [first, *other]))
