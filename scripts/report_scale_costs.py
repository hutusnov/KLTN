"""Paired costs for complete rounds shared across scale profiles."""
import argparse
from collections import defaultdict
from math import isfinite
from pathlib import Path
from statistics import median

from scripts.report_scale_rounds import APPS, SIZES, number
from scripts.score_single_node import check, read
from scripts.summarize_scaled_pairs import aggregate


def matched(rows):
    groups = defaultdict(dict)
    keys = set()
    for r in rows:
        p, n = r["profile"], r["round"]
        k = r["application"], r["case"]
        check(p in SIZES and n in range(1, 6) and k[0] in APPS, "Unexpected cell")
        check(k not in groups[p, n], "Duplicate cell")
        groups[p, n][k] = r
        keys.add(k)
    for app in APPS:
        check(sum(a == app for a, _ in keys) == 9, "Unexpected case set")
    rounds = [n for n in range(1, 6) if all(groups[p, n].keys() == keys for p in SIZES)]
    check(rounds, "No complete shared rounds")
    return rounds, {p: [r for n in rounds for r in groups[p, n].values()] for p in SIZES}


def costs(rows, key):
    pairs = [(r["full"][key], r["change"][key]) for r in rows]
    for a, b in pairs:
        check(isfinite(a) and isfinite(b) and a > 0 and b >= 0, "Invalid cost")
    full, change = zip(*pairs)
    return (median(full), median(change), median(100 * (1-b/a) for a,b in pairs),
            100 * (1-sum(change)/sum(full)), sum(b>a for a,b in pairs))


def render(rows):
    rounds, profiles = matched(rows)
    lines = [
        "# RQ2 – Các vòng chung đã hoàn tất", "",
        "Các vòng chung gồm " + ", ".join(map(str, rounds)) + ". "
        "Mỗi vòng có 9 ca TeaStore và 9 ca Online Boutique ở mỗi quy mô. "
        f"Còn {len(rows)-sum(map(len, profiles.values()))} cặp ngoài các vòng chung trong [báo cáo từng vòng](report.md).",
        "", "Hai cột chiến lược là trung vị. Mức giảm theo cặp được tính trước khi lấy trung vị. "
        "Mức giảm theo tổng lấy một trừ tỷ số giữa hai tổng chi phí trên cùng tập ca. Số âm biểu thị chi phí tăng.",
    ]
    for key, title in [
        ("seconds", "Thời gian chạy chiến lược (giây)"),
        ("maxProbeWindowSeconds", "Thời gian thăm dò dài nhất trong hai ứng dụng (giây)"),
        ("attempts", "Số lần thăm dò chính"),
    ]:
        lines += ["", "## " + title, "",
                  "| Quy mô | Ứng dụng thay đổi | Cặp | Toàn ma trận | Nhận biết thay đổi | Giảm theo cặp | Giảm theo tổng | Cặp tăng chi phí |",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for p, data in profiles.items():
            for app, label in list(APPS.items()) + [(None, "Cả hai nhóm")]:
                subset = [r for r in data if app is None or r["application"] == app]
                a,b,c,d,e = costs(subset, key)
                lines.append(f"| {SIZES[p]} | {label} | {len(subset)} | {number(a)} | {number(b)} | {number(c)}% | {number(d)}% | {e} |")
    lines += ["", "Hai ứng dụng được xử lý song song. Thời gian chạy chiến lược lấy từ wallSeconds, "
              "không gồm dựng cụm, đo nền hoặc khôi phục. Chỉ số thăm dò lấy giá trị durationSeconds "
              "lớn nhất trong các ứng dụng có thăm dò. Số lần thăm dò chính không gồm năm lần đối chứng mỗi lần thử.",
              "", "Khi hai nhóm có mức giảm cách xa nhau, trung vị gộp có thể nằm giữa hai nhóm. "
              "Cấu hình máy khác nhau giữa hai quy mô nên chưa thể tách riêng ảnh hưởng của số bản sao.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    folder = parser.parse_args().snapshot
    data = read(folder / "pairs.json")
    check(aggregate(data) == read(folder / "summary.json")["profiles"], "Snapshot mismatch")
    result = render(data)
    with (folder / "matched-costs.md").open("x", encoding="utf8") as f:
        f.write(result)
