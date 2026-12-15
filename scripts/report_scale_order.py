"""Compare paired time savings by execution order using only complete rounds."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median

from scripts.report_scale_rounds import APPS, SIZES, number
from scripts.score_single_node import check, read
from scripts.summarize_scaled_pairs import aggregate


def compare(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["profile"], row["round"]].append(row)
    for scale in SIZES:
        rounds = sorted(
            n for (s, n), group in groups.items() if s == scale and len(group) == 18
        )
        if not rounds:
            continue
        for app in APPS:
            by_case = defaultdict(lambda: defaultdict(list))
            for n in rounds:
                subset = [r for r in groups[scale, n] if r["application"] == app]
                check(
                    len({r["case"] for r in subset}) == len(subset) == 9,
                    "Expected nine distinct cases per app",
                )
                for r in subset:
                    check(
                        sorted(r["order"]) == ["change-aware", "full-matrix"],
                        "Invalid order",
                    )
                    by_case[r["case"]][r["order"][0]].append(r["reductionPct"])
            check(len(by_case) == 9, "Case set changed between rounds")
            shared = [v for v in by_case.values() if len(v) == 2]
            if not shared:
                continue
            a, b = (
                [median(v[k]) for v in shared] for k in ("full-matrix", "change-aware")
            )
            yield (
                scale,
                app,
                rounds,
                len(shared),
                median(a),
                median(b),
                median(x - y for x, y in zip(a, b, strict=True)),
            )


def render(rows):
    lines = [
        "# RQ2 – Kiểm tra ảnh hưởng của thứ tự chạy",
        "",
        "Chỉ dùng vòng đủ 18 ca. Với mỗi kịch bản đã chạy theo cả hai thứ tự, lấy trung vị mức giảm thời gian của từng thứ tự, sau đó lấy trung vị giữa các kịch bản. Mỗi kịch bản có trọng số bằng nhau.",
        "",
        "| Quy mô | Ứng dụng | Vòng | Ca có hai thứ tự | Toàn ma trận trước | Chọn lọc trước | Chênh lệch theo ca (điểm phần trăm) |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for scale, app, rounds, count, a, b, delta in compare(rows):
        label = ", ".join(map(str, rounds))
        lines.append(
            f"| {SIZES[scale]} | {APPS[app]} | {label} | {count}/9 | {number(a)}% | {number(b)}% | {number(delta)} |"
        )
    lines += [
        "",
        "Chênh lệch là trung vị của hiệu theo từng ca (toàn ma trận chạy trước trừ chọn lọc chạy trước). Giá trị dương cho biết mức tiết kiệm thường lớn hơn khi chạy toàn ma trận trước. Hai thứ tự diễn ra ở các vòng khác nhau nên chưa thể tách ảnh hưởng của thứ tự khỏi tải máy hoặc thời điểm chạy.",
        "",
        "[Dữ liệu từng cặp](pairs.csv)",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("snapshot", type=Path)
    d = p.parse_args().snapshot
    rows = read(d / "pairs.json")
    check(aggregate(rows) == read(d / "summary.json")["profiles"], "Snapshot mismatch")
    result = render(rows)
    with (d / "order.md").open("x", encoding="utf8") as f:
        f.write(result)
