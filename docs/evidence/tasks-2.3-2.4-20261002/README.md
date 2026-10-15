# Bằng chứng rà soát mục 2.3 và 2.4 — 02/10/2026

- `unittest.txt`: stdout/stderr nguyên bản của bộ 84 tests chạy lại, exit 0.
- `verification.json`: lệnh, Python, commit và trạng thái chạy. Không có thực nghiệm Kubernetes mới.
- `cluster-check.txt`: lỗi kết nối API server của lần kiểm tra cluster.
- `archive-analysis.json`: tính lại từ archive 23/09, kèm SHA-256 và đường dẫn JSON từng ca.

Dữ liệu lab gốc ở `../dedicated-probes-20260923.zip`; không thay đổi ngày hoặc thêm số liệu vào archive.

Hai báo cáo mục 2.3 và 2.4 được duy trì trực tiếp dưới dạng Markdown trong docs/. Log kiểm thử và archive-analysis.json là bằng chứng của lần xác minh đã ghi; chỉnh sửa tài liệu không tạo lượt thực nghiệm mới. Khi thực nghiệm bổ sung, lưu artifact/ngày mới và cập nhật kết quả tương ứng.
