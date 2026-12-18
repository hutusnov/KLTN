"""Round-wise S2 medians by modified application, derived from published pairs."""
from statistics import median
from scripts.s2_shared_costs import check, reference


def summarize():
    for medium in (False, True):
        prefix = "medium" if medium else ""
        for n in range(1, 2 if medium else 6):
            rows = reference(n, medium)
            check(len({r["case"] for r in rows}) == 18, "Duplicate trial")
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
                yield prefix or "small", n, app, median(full), median(selected), median(reductions)


if __name__ == "__main__":
    for scale, n, app, full, selected, pct in summarize():
        print(f"{scale},{n},{app},{full:.2f},{selected:.2f},{pct:.2f}")
