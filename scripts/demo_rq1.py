"""Replay the first small round against the original provisional labels."""
from collections import Counter
import csv
import json
from pathlib import Path
import tarfile

from netpolguard.diff import compare
from scripts.replay_rq1_ec2 import ROOT, metrics, score
from scripts.score_single_node import check, read


def rows():
    with (ROOT / "pairs.csv").open(encoding="utf8") as f:
        subset = [r for r in csv.DictReader(f) if r["profile"] == "small" and r["round"] == "1"]
    check(len(subset) == len({(r["application"], r["case"]) for r in subset}) == 18, "Case set")
    return subset


def package(source, out):
    from scripts.replay_s2_ec2 import APPS, INPUT, match_archive, records

    hashes = read(ROOT / "small-archives.json")["archives"]
    result = []
    for row in rows():
        folder = source / row["block"]
        name = "case%02d" % int(row["index"])
        match_archive(folder / "input.tgz", INPUT)
        with tarfile.open(folder / "input.tgz") as archive:
            app = row["application"]
            spec, = [x for x in json.load(archive.extractfile(app + "/cases.json")) if x["id"] == row["case"]]
            tams = {a: json.load(archive.extractfile(a + "/tam.json")) for a in APPS}
        path = folder / name / "data.tar.xz"
        match_archive(path, hashes[row["block"]][name])
        saved = records(path, "out/" + name + "/")
        result.append(dict(app=app, case=row["case"], expected=spec["expected"]["labels"], tams=tams,
                           oams={a: saved[f"full-matrix/{a}/oam.json"] for a in APPS}))
    with out.open("x", encoding="utf8") as stream:
        json.dump(result, stream, ensure_ascii=False)
    replay(out)


def replay(path):
    total, runs, positives = Counter(), set(), 0
    print("RQ1 | Phát lại ngoại tuyến, quy mô nhỏ, vòng 1. Nhãn sơ bộ.")
    for item, row in zip(read(path), rows(), strict=True):
        app = item["app"]
        check((app, item["case"]) == (row["application"], row["case"]), "Case mismatch")
        counts = Counter()
        hits = []
        for a in ("teastore", "online-boutique"):
            tam, oam = item["tams"][a], item["oams"][a]
            report = compare(tam, oam)
            check(not report["issues"] and report["strategy"] == "full-matrix"
                  and report["summary"]["coverage"] == 1 and report["runId"] not in runs, "Coverage")
            runs.add(report["runId"])
            expected = item["expected"] if a == app else {r["id"]: "match" for r in tam["relations"]}
            actual = {r["relationId"]: r["classification"] for r in report["relations"]}
            counts.update(score(expected, actual))
            for key, value in actual.items():
                if value != "match":
                    hits.append(a + "/" + key + (" thừa quyền" if value == "over-permission" else " thiếu quyền"))
        check(all(counts[k] == int(row["full_" + k]) for k in counts), "Archive disagreement")
        positives += bool(counts["tp"] + counts["fn"])
        total.update(counts)
        print(f"{app} | {item['case']} | {', '.join(hits) or 'không ghi nhận sai lệch'}")
    m = metrics(total)
    units = sum(total[k] for k in ("tp", "tn", "fp", "fn"))
    print(f"18 ca, {positives} ca có lỗi theo nhãn, {len(runs)} OAM, {units} tổ hợp ca và quan hệ.")
    print(f"Phát hiện đúng {m['tp']} | Báo nhầm {m['fp']} | Bỏ sót {m['fn']} | Khớp đúng {m['tn']}")
    print(f"Sai chiều {m['wrongDirection']} | Thừa quyền {m['over']} | Thiếu quyền {m['under']}")
    print(f"Precision {m['precision']:.1%} | Recall {m['recall']:.1%} | F1 {m['f1']:.1%} | FPR {m['falsePositiveRate']:.1%}")
    print("Nhãn chưa qua hai lượt rà soát độc lập. Chưa thể suy rộng sang các lỗi khác.")
    return m


if __name__ == "__main__":
    replay(Path(__file__).resolve().parents[1] / "data/rq1.json")