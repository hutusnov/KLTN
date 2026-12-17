"""Check exported RQ1 responses locally, without inferring or printing answers."""
from pathlib import Path
import argparse
from datetime import datetime
from hashlib import sha256
import json
from zipfile import ZipFile, ZIP_DEFLATED
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.compare_scale_reviews import filled, require


def decode(raw):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Khóa JSON bị lặp")
        return result
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)


def inspect_form(form, template, app, count):
    require("draftSlot" not in form, "Đây là bản nháp")
    require(form["application"] == template["application"] == app and
            form["inputManifestSha256"] == template["inputManifestSha256"], "Sai bộ đầu vào")
    require(form["evaluationEligible"] is False and form["decision"] == "pending",
            "Giữ nguyên trạng thái chờ duyệt")
    require(filled(form["reviewer"]) and not form["reviewer"].casefold().startswith("codex ai"),
            "Cần bản cá nhân do người đọc xuất")
    require(filled(form["reviewedAt"]) and datetime.fromisoformat(form["reviewedAt"]).tzinfo,
            "Thiếu thời điểm xuất")
    require(filled(form["baselineReasoning"]) and type(form["baselineMatchesIntent"]) is bool,
            "Kiểm tra phần nền")
    exposure = form["priorExposureToCandidateLabels"]
    require(exposure is False or filled(exposure), "Cần khai báo phạm vi đã xem")
    expected = {c["caseId"]:set(c["independentLabels"]) for c in template["cases"]}
    cases = {c["caseId"]:c for c in form["cases"]}
    require(len(cases) == len(form["cases"]) == 9 and cases.keys() == expected.keys(), "Bộ mã ca")
    for key, c in cases.items():
        labels = c["independentLabels"]
        require(filled(c["category"]) and filled(c["reasoning"]) and type(c["apiValid"]) is bool,
                key+" thiếu nhận định")
        require(len(labels) == count and labels.keys() == expected[key] and
                all(v in (None,"match","over-permission","under-permission") for v in labels.values()),
                key+" sai cấu trúc nhãn")
        if c["apiValid"]:
            require(None not in labels.values() or filled(c["uncertainties"]),key+" thiếu lý do để trống")
        else:
            require(all(v is None for v in labels.values()),key+" cấu hình không hợp lệ còn nhãn")
    return form["reviewer"].strip().casefold()


def collect(packet, answers):
    exports = {}
    names = set()
    for app, count in (("teastore",21),("online-boutique",27)):
        filename = app+".json"
        template = decode((packet/"forms"/"slot-2"/filename).read_bytes())
        folder = packet/"inputs"/app
        manifest = (folder/"input-hashes.json").read_bytes()
        require(sha256(manifest).hexdigest()==template["inputManifestSha256"],"Sai manifest")
        for name, h in decode(manifest).items():
            path = (folder/name).resolve()
            require(path.is_relative_to(folder.resolve()) and sha256(path.read_bytes()).hexdigest()==h,
                    "Có thay đổi đầu vào")
        raw = (answers/filename).read_bytes()
        names.add(inspect_form(decode(raw),template,app,count))
        exports[filename] = raw
    require(len(names)==1, "Hai phiếu cần có cùng người đọc")
    return exports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    parser.add_argument("answers",type=Path)
    parser.add_argument("--zip",type=Path)
    args = parser.parse_args()
    try:
        files = collect(args.packet,args.answers)
        if args.zip:
            with ZipFile(args.zip,"x",compression=ZIP_DEFLATED) as z:
                for name,raw in files.items():
                    z.writestr(name,raw)
        print("Đủ cấu trúc. Nội dung và tính độc lập vẫn cần người phụ trách rà soát.")
    except (KeyError,ValueError,OSError,TypeError,AttributeError) as exc:
        sys.exit(f"Chưa đóng gói ({exc})")
