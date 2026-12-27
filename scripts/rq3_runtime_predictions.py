"""Compare prior static predictions with the replayed isolated RQ3 observations."""

from pathlib import Path
import csv
import sys

from scripts.replay_frozen_series import compare, summarize
from scripts.rq3_group_npguard import split
from scripts.rq3_group_scope import check, digest, read, DOCS


def predictions(app, scope, tam, case, config):
    coverage = split(tam)
    check(coverage == case["coverage"][scope], "Coverage mismatch")
    predictions = config["scopes"][scope]
    local = predictions["local"]
    external = predictions["npguard"]
    ids = {r["id"] for r in tam["relations"]}
    comparable = ids - set(coverage["excludedSelf"])
    check(
        set(local) <= ids and set(external) <= {app + "/" + k for k in comparable}, "Unknown prediction"
    )
    for r in tam["relations"]:
        key = r["id"]
        value = external.get(app + "/" + key, "match") if key in comparable else "excluded"
        yield r, local.get(key, "match"), value


def rows(folder, row):
    app, method = row["application"], row["method"]
    case = read(DOCS / "rq3-group-npguard.json")["cases"][app]
    root = folder / "trial"
    stages = read(root / "verified.json")["stages"]
    for phase, file, stage in (
        ("baseline", "before", "baseline"),
        ("fault", "after", "reference"),
        (method, "patched", "fixed"),
    ):
        config = case["configurations"][phase]
        check(
            digest(read(root / (file + ".json"))["items"]) == config["snapshotSha256"],
            "Snapshot mismatch",
        )
        for scope in ("tam", "extra"):
            measured = stages[stage if scope == "tam" else stage + "-extra"]
            tam = read(root / (scope + ".json"))
            check(measured["relations"] == len(tam["relations"]), "Missing observations")
            for r, local, external in predictions(app, scope, tam, case, config):
                yield dict(
                    app=app,
                    method=method,
                    stage=stage,
                    scope=scope,
                    relation=r["id"],
                    source=r["source"],
                    destination=r["destination"],
                    port=r["port"],
                    protocol=r["protocol"],
                    local=local,
                    npguard=external,
                    observed=measured["drift"].get(r["id"], "match"),
                )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    series = read(DOCS / "rq3-frozen-series.json")
    check(compare([summarize(root / r["artifact"]) for r in series]) == series, "Replay mismatch")
    table = [v for r in series for v in rows(root / r["artifact"], r)]
    with Path(sys.argv[2]).open("x", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=table[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
