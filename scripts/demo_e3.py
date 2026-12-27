"""Replay only the pinned E3 archives in temporary directories."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from netpolguard.documents import load_document
from netpolguard.runtime.audit import replay
from scripts.pr_gate import replay_suite

ROOT = Path(__file__).resolve().parents[1]
STAGES = {"baseline": "Chính sách nền", "blocked": "Chặn nhầm",
          "open": "Mở nhầm", "restored": "Khôi phục"}
LABELS = {"under-permission": "thiếu quyền", "over-permission": "thừa quyền"}


def demonstrate(folder):
    if not replay_suite(folder):
        raise ValueError("Bằng chứng không đủ hoặc không nhất quán")
    tam = load_document(ROOT / "examples/runtime/tam.yaml")
    runtime = folder / "evidence/runtime"
    rows = {key: replay(tam, runtime / key) for key in STAGES}
    if sum(r["summary"]["attemptCount"] for r in rows.values()) != 72:
        raise ValueError("Sai số lần thử")
    return rows


def main():
    summary = json.loads((ROOT / "docs/experiments/e3-series.json").read_bytes())
    if summary["run"] != "50699326478" or set(summary["trials"]) != {"1", "2", "3"}:
        raise ValueError("Thiếu lượt đo hoặc sai phiên GitHub Actions")
    print("NetPolGuard | Phát lại ngoại tuyến | GitHub Actions", summary["run"])
    print("TCP 8080 tới api. Cho phép frontend và control. Chặn outsider.")
    for i, trial in summary["trials"].items():
        archive = ROOT / "data" / ("NetPolGuard-regression-" + i + "-" + summary["run"] + "-1.zip")
        if hashlib.sha256(archive.read_bytes()).hexdigest() != trial["negative"]["archiveSha256"]:
            raise ValueError("Gói dữ liệu đã thay đổi")
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with ZipFile(archive) as z:
                z.extractall(folder)
            rows = demonstrate(folder)
            if rows != trial["suite"]["cases"]:
                raise ValueError("Kết quả khác bản đã lưu")
            print(f"\nLượt {i} | 72 lần thử chính")
            for stage, row in rows.items():
                message = ", ".join(f"{k} {LABELS[v]}" for k, v in row["drift"].items())
                print(f"  {STAGES[stage]:16} mã {row['exitCode']}   {message or 'khớp 3/3'}")
            if i == "3":
                path = folder / "evidence/runtime/blocked/evidence.json"
                copy = json.loads(path.read_bytes())
                copy["samples"].pop()
                path.write_text(json.dumps(copy), encoding="utf8")
                if replay_suite(folder):
                    raise ValueError("Cổng chấp nhận bản sao thiếu mẫu")
                print("\nBỏ một mẫu trên bản sao tạm, giữ nguyên OAM và báo cáo.")
                print("Cổng từ chối xác nhận. Dữ liệu gốc được giữ nguyên.")
    print("Đã đối chiếu 216 lần thử. Không chạy cụm hoặc cập nhật PR.")


if __name__ == "__main__":
    main()
