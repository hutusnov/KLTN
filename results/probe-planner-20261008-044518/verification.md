# Kiểm chứng Job 3.2 — 08/10/2026

Phạm vi: mã offline trên working tree chưa commit. Không có cluster hoặc probe runtime trong lần kiểm chứng này.

- Lệnh đã chạy tại `D:\STUDY\KLTN\KLTN`: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
- Kết quả quan sát: `Ran 65 tests in 0.865s`, `OK`, exit 0. Gồm 50 test hiện có và 15 test mới cho Probe Planner. Đây là tóm tắt kết quả đã quan sát, không phải bản sao toàn bộ console log.
- `full.json`: chọn 4/4 relation, bỏ qua 0.
- `change-aware.json`: chọn 3/4 relation, bỏ qua `batch-db`; mức giảm relation dự kiến 25%.
- Cả hai kế hoạch giữ `executionStatus: not-run`, `ciVerdict: not-evaluated`.
- Script kiểm chứng demo đã assert số relation và trạng thái chưa đánh giá CI; hai lệnh exit 0.
- `git diff --check` không phát hiện lỗi whitespace; có cảnh báo chuyển LF/CRLF.

Không suy ra recall, precision, thời gian probe hoặc tính đúng của kết nối thực tế từ các kết quả này. Xem `verification.json` để biết lệnh demo và commit nền.
