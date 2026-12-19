"""Round-wise S2 medians by modified application, derived from published pairs."""
from statistics import median
from scripts.s2_shared_costs import check, reference


def groups():
    for medium in (False, True):
        prefix = "medium" if medium else ""
        for n in range(1, 2 if medium else 6):
            rows = reference(n, medium)
            check(len(rows) == 18 and len({r["case"] for r in rows}) == 18, "Duplicate trial")
            for app in ("teastore", "online-boutique"):
                group = [r for r in rows if r["case"].startswith(app + "/")]
                check(len(group) == 9, app)
                full, selected, reductions = [], [], []
                for r in group:
                    a = float(r["mediumFullSeconds" if medium else "fullSeconds"])
                    b = float(r["mediumS2Seconds" if medium else "s2Seconds"])
                    check(a > 0 and b > 0, r["case"])
                    pct = 100 * (a - b) / a
                    check(abs(pct - float(r["mediumReductionPct" if medium else "reductionPct"])) < 1e-7,
                          "Inconsistent reduction")
                    full.append(a)
                    selected.append(b)
                    reductions.append(pct)
                yield prefix or "small", n, app, [r["case"] for r in group], full, selected, reductions


def summarize():
    for scale, n, app, _, full, selected, pct in groups():
        yield scale, n, app, median(full), median(selected), median(pct)


def spread():
    data = {}
    for scale, n, app, names, full, selected, pct in groups():
        cases = data.setdefault((scale, app), {name: [] for name in names})
        check(set(cases) == set(names), f"Changed cases in round {n}")
        for name, a, b, rate in zip(names, full, selected, pct):
            cases[name].append((a - b, rate))
    for (scale, app), cases in data.items():
        seconds, rates = zip(*(pair for series in cases.values() for pair in series))
        widths = {}
        for name, series in cases.items():
            if len(series) > 1:
                values = [rate for _, rate in series]
                widths[name] = max(values) - min(values)
        yield (scale, app, len(seconds), sum(d <= 0 for d in seconds),
               min(rates), median(rates), max(rates), min(seconds), median(seconds),
               max(seconds), max(widths.values(), default=None), max(widths, key=widths.get, default=None))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spread", action="store_true")
    if parser.parse_args().spread:
        print("scale,app,pairs,notFaster,minPct,medianPct,maxPct,minSec,medianSec,maxSec,maxRangePP,case")
        for row in spread():
            print(",".join(f"{v:.2f}" if isinstance(v, float) else str(v if v is not None else "") for v in row))
        raise SystemExit
    for scale, n, app, full, selected, pct in summarize():
        print(f"{scale},{n},{app},{full:.2f},{selected:.2f},{pct:.2f}")
