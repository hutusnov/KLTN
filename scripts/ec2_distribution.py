"""Draw every paired time reduction. Pure SVG, no plotting dependency."""
import argparse
import csv
from pathlib import Path
from statistics import median

from scripts.ec2_case_statistics import APPS, ROOT, SIZES, clusters, costs


def pct(x):
    return f"{x:.2f}%".replace(".", ",")


def chart(rows):
    clusters(rows)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="405" viewBox="0 0 1050 405">',
           '<title>Phân bố mức giảm thời gian S1 so với toàn ma trận trên 180 cặp</title>',
           '<rect width="1050" height="405" fill="white"/>',
           '<g font-family="Arial, sans-serif" font-size="19" fill="#172536">']

    def label(x, y, text, anchor="start", bold=400):
        out.append(f'<text x="{x}" y="{y}" font-weight="{bold}" text-anchor="{anchor}">{text}</text>')

    def axis(value):
        return 220 + 10 * value

    label(18, 30, "Ứng dụng thay đổi", bold=700)
    label(570, 30, "Mức giảm thời gian theo cặp (%)", "middle", 700)
    label(987, 30, "Trung vị", "middle", 700)
    for tick in range(0, 71, 10):
        x = axis(tick)
        out.append(f'<path d="M{x} 70 V350" stroke="#d8dfe5"/>')
        label(x, 60, str(tick), "middle")
    for i, size in enumerate(SIZES):
        y = 85 + i*144
        label(18, y+2, ("Quy mô nhỏ", "Quy mô vừa")[i], bold=700)
        for j, app in enumerate(APPS):
            group = [r for r in rows if r["profile"] == size and r["application"] == app]
            group.sort(key=lambda r: (int(r["round"]), r["case"]))
            values = [costs(r)[0] for r in group]
            mid = y+33+j*53
            label(18, mid+6, ("TeaStore", "Online Boutique")[j])
            label(987, mid+6, pct(median(values)), "middle", 700)
            color = ("#115a87", "#993e13")[j]
            for r, v in zip(group, values, strict=True):
                cy = mid + 8*(int(r["round"])-3)
                out.append(f'<circle cx="{axis(v):.3f}" cy="{cy}" r="3.2" fill="{color}" fill-opacity=".56">'
                           f'<title>{app} · {r["case"]} · vòng {r["round"]} · {pct(v)}</title></circle>')
        vals = [costs(r)[0] for r in rows if r["profile"] == size]
        x = axis(median(vals))
        out.append(f'<path d="M{x:.2f} {y+10} v99" stroke="#4f5860" stroke-width="2" stroke-dasharray="5 4"/>')
        label(x+9, y+62, "Gộp " + pct(median(vals)), bold=700)
    label(18, 387, "Mỗi điểm là một cặp đo. Năm hàng điểm của mỗi ứng dụng tương ứng năm vòng. Các điểm có thể trùng.")
    return "\n".join(out + ["</g></svg>",""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        content = chart(list(csv.DictReader(f)))
    with args.output.open("x", encoding="utf8") as f:
        f.write(content)
