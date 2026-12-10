# Lượt xác minh khắc phục TeaStore đầu tiên

Lượt [48202052495](https://github.com/hutusnov/KLTN/actions/runs/48202052495), nguồn `ac91b4c15f8725688372c651d02485cc5a2c2db9`, chạy ca `peer-mismatch` trong namespace `npg-remediation-ts-2ed135479f06`. Kết quả: **chưa hoàn tất xác minh bản vá**, không tính là khắc phục thành công hoặc bản vá sai.

| Giai đoạn | Bằng chứng |
|---|---|
| Nền | 21/21 quan hệ khớp; 21 probe, 63 lần thử |
| Gây lỗi | 20 khớp, 1 thiếu quyền; 21 probe, 63 lần thử; không có quan hệ chưa quan sát hoặc chưa kết luận |
| Đề xuất | Đã tạo đề xuất theo quy tắc cho r010 webui → auth TCP/8080 |
| Xác minh | Chỉ có kế hoạch đo `verified/before/logical-plan.json`; chưa có báo cáo trước/sau hoặc kết luận chấp nhận bản vá |
| Kết thúc | SSM TimedOut, ResponseCode=137, từ 01:11:43 đến 01:46:43 UTC ngày 09/12/2026, đủ 35 phút |

Không suy nguyên nhân là thiếu RAM chỉ từ mã 137: SSM ghi rõ `ExecutionTimedOut`. Cần kiểm tra thời gian từng pha, giới hạn CPU của probe và ngân sách thời gian toàn luồng trước lượt tiếp theo. Không tăng thời hạn hoặc đổi cấu hình giữa một phép đo đang chạy. Bản vá chưa được chứng minh đã áp dụng; chưa thể đánh giá sửa đúng lỗi hoặc không phát sinh sai lệch mới.

Dữ liệu: `results/teastore-remediation-under-48202052495/`. Artifact lab `16238499472`, cleanup `16238704270`; SHA-256 gói xuất `9db873177babd145804700f53199a0b4f9d41a8c928bae9f81d70b6c350b54f7` khớp biên nhận. Có cấu hình nút/cụm, inventory ứng dụng, đầu vào, báo cáo nền/lỗi và đề xuất. Không ghi đè dữ liệu lượt này.

Biên nhận cleanup: exported=true, EC2 `i-06d2f5ad78f64a022` terminated, ổ `vol-00c0e51a73730f01b`. Quyền nhánh tạm `70123542` đã gỡ sau khi kiểm tra đúng tên. Chưa kiểm kê AWS độc lập vì MCP không có trong phiên hậu kiểm; không khẳng định toàn project không còn chi phí.
