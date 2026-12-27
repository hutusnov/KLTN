"""Create a Vietnamese progress snapshot from validated, paired results."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import median

from scripts.score_single_node import check, read
from scripts.summarize_scaled_pairs import aggregate, describe

SIZES = {"small": "Nhỏ", "medium": "Vừa"}
APPS = {"teastore": "TeaStore", "online-boutique": "Online Boutique"}


def number(n):
    return f"{n:.2f}".replace(".", ",")


def common_rows(rows):
    by_scale = {
        s: {
            (r["round"], r["application"], r["case"]): r
            for r in rows
            if r["profile"] == s
        }
        for s in SIZES
    }
    keys = sorted(set(by_scale["small"]) & set(by_scale["medium"]))
    return [(by_scale["small"][k], by_scale["medium"][k]) for k in keys]


def category_rows(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["profile"], row["case"]].append(row)
    for (scale, case), group in sorted(groups.items()):
        full = describe(group)["full"]
        yield (
            f"| {SIZES[scale]} | {case} | {len(group)} | {full['tp'] + full['fn']} | "
            f"{full['tp']} | {full['fp']} | {full['fn']} | {full['wrongDirection']} | {full['tn']} |"
        )


def report(rows):
    aggregate(rows)
    blocks = defaultdict(list)
    for r in rows:
        blocks[r["profile"], r["round"]].append(r)
    lines = [
        "# Kết quả đơn nút theo từng vòng",
        "",
        f"Đã xác minh {len(rows)} cặp. Một cặp gồm hai chiến lược trên cùng thay đổi, sau đó khôi phục và kiểm tra toàn ma trận. Các lần lặp không phải lỗi mới. Nhãn dự kiến chưa được duyệt độc lập.",
        "",
        "## RQ1 – Phát hiện sai lệch của toàn ma trận",
        "",
        "| Quy mô | Vòng | Ca đã đo | Phát hiện đúng | Báo sai | Bỏ sót | Sai hướng | Âm đúng |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for (s, n), group in sorted(blocks.items(), reverse=False):
        v = describe(group)["full"]
        lines.append(
            f"| {SIZES[s]} | {n} | {len(group)}/18 | {v['tp']} | {v['fp']} | {v['fn']} | {v['wrongDirection']} | {v['tn']} |"
        )
    lines += [
        "",
        "Phát hiện đúng tính theo việc có sai lệch. Sai hướng được kiểm tra riêng. Mỗi quan hệ chỉ đóng góp một kết quả dù có nhiều bản sao.",
        "",
        "### Theo nhóm thay đổi chính sách",
        "",
        "Mỗi hàng gộp các lượt cùng nhóm trên hai ứng dụng trong một quy mô. Cột dự kiến đếm lượt quan hệ có sai lệch theo nhãn, gồm cả lần lặp. Nhóm equivalent-peer là đối chứng giữ nguyên quyền. Không tính tỷ lệ phát hiện trên nhóm không có sai lệch dự kiến.",
        "",
        "| Quy mô | Nhóm thay đổi | Lượt đo | Dự kiến | Phát hiện | Báo sai | Bỏ sót | Sai hướng | Âm đúng |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
        *category_rows(rows),
        "",
        "## RQ2 – Chi phí và khả năng phát hiện",
        "",
        "| Quy mô | Vòng | Ứng dụng thay đổi | Cặp | Thử toàn bộ | Thử chọn lọc | Trung vị giảm thời gian | Bỏ sót khi chọn lọc | Chưa thử |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for (s, n), group in sorted(blocks.items()):
        for app, title in APPS.items():
            part = [r for r in group if r["application"] == app]
            if not part:
                continue
            g = describe(part)
            a, b = g["full"], g["change"]
            lines.append(
                f"| {SIZES[s]} | {n} | {title} | {len(part)} | {a['attempts']} | {b['attempts']} | {number(g['medianTimeReductionPct'])}% | {b['fn']} | {b['untested']} |"
            )
    lines += [
        "",
        "Số lần thử chính tính theo cặp Pod. Cột chưa thử tính theo quan hệ TAM. Mức giảm tính theo từng cặp chiến lược trước khi lấy trung vị. Không dùng vòng chưa đủ 18 ca để đại diện cả tập.",
        "",
        "## Thời gian thực hiện theo ứng dụng có thay đổi",
        "",
        "| Quy mô | Ứng dụng | Cặp đo | Toàn ma trận (giây) | Chọn lọc (giây) | Tiết kiệm (giây) | Chọn lọc chậm hơn (cặp) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for scale, label in SIZES.items():
        for app, title in APPS.items():
            part = [
                r for r in rows if r["profile"] == scale and r["application"] == app
            ]
            if not part:
                continue
            full = [r["full"]["seconds"] for r in part]
            change = [r["change"]["seconds"] for r in part]
            saved = [a - b for a, b in zip(full, change, strict=True)]
            lines.append(
                f"| {label} | {title} | {len(part)} | {number(median(full))} | {number(median(change))} | {number(median(saved))} | {sum(x < 0 for x in saved)} |"
            )
    lines += [
        "",
        "Các cột thời gian là trung vị trên các lượt đã đo. Thời gian tiết kiệm được tính bằng hiệu của hai lần chạy trong từng cặp trước khi lấy trung vị. Số âm cho biết kiểm tra chọn lọc mất nhiều thời gian hơn. Các vòng còn thiếu có thể làm thay đổi kết quả.",
        "",
        "## So sánh cùng ca và cùng vòng giữa hai quy mô",
        "",
        "| Ứng dụng | Số ca khác nhau | Cặp chung | Trung vị giảm ở mức nhỏ | Trung vị giảm ở mức vừa |",
        "|---|---:|---:|---:|---:|",
    ]
    common = common_rows(rows)
    for app, title in APPS.items():
        pairs = [p for p in common if p[0]["application"] == app]
        if not pairs:
            continue
        values = []
        for i in (0, 1):
            samples = defaultdict(list)
            for pair in pairs:
                r = pair[i]
                samples[r["case"]].append(r["reductionPct"])
            values.append(number(median(median(v) for v in samples.values())))
        lines.append(
            f"| {title} | {len(samples)} | {len(pairs)} | {values[0]}% | {values[1]}% |"
        )
    lines += [
        "",
        "Mỗi ca có trọng số như nhau. Lấy trung vị các vòng chung của từng ca rồi lấy trung vị giữa các ca. Hai máy khác cấu hình phần cứng. Kết quả chỉ mô tả các cặp đã kiểm tra, chưa tách được tác động riêng của số bản sao.",
        "",
        "[Dữ liệu theo cặp](pairs.csv) · [Thống kê theo ứng dụng và ca](summary.json)",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    directory = p.parse_args().folder
    rows = read(directory / "pairs.json")
    check(
        rows and aggregate(rows) == read(directory / "summary.json")["profiles"],
        "Summary mismatch",
    )
    with (directory / "report.md").open("x", encoding="utf8") as f:
        f.write(report(rows))
