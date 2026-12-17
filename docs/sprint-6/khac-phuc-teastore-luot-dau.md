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

## Phân tích thời gian từ bằng chứng

`baseline/evidence.json` ghi tổng thời gian 738,374 giây, phần đo 690,107 giây; `fault/evidence.json` lần lượt 709,395 và 675,428 giây. Hai pha đã dùng 1.447,769 giây (24,13 phút), chưa tính dựng ứng dụng và bước xác minh. Mỗi pha có 21 probe, 3 lần thử, timeout kết nối 2 giây, khoảng cách lần thử 1 giây. Không so trực tiếp với cohort trước dùng 1 lần thử và cấu hình khác.

Mã xác minh vẫn cần hai lượt full-matrix mới trước/sau bản vá. Runner ngoài giới hạn mọi lệnh ở 900 giây, trong khi riêng lệnh verify gồm hai phép đo, mỗi phép được phép tới 900 giây. SSM lại giới hạn toàn bộ ở 2.100 giây. Các giới hạn lồng nhau không phù hợp với thời gian đã quan sát; cần sửa trước lượt tiếp theo và dành thời gian cho phục hồi, xuất bằng chứng, dọn tài nguyên.

Probe mặc định giới hạn CPU 100m; cohort hiệu năng trước dùng 1000m. Đây là khác biệt cấu hình có thể liên quan đến thời gian chạy, chưa phải bằng chứng CPU throttling: lượt này không lưu số liệu throttling hoặc controller-resources.json. Phương án tiếp theo cần cấu hình tài nguyên probe rõ ràng, nhất quán giữa baseline/fault/verify và ghi lại cấu hình; giữ nguyên 21 quan hệ, 3 lần thử và kiểm tra toàn TAM. Không giảm phạm vi để tạo kết quả đạt.

Dữ liệu: `results/teastore-remediation-under-48202052495/`. Artifact lab `16238499472`, cleanup `16238704270`; SHA-256 gói xuất `9db873177babd145804700f53199a0b4f9d41a8c928bae9f81d70b6c350b54f7` khớp biên nhận. Có cấu hình nút/cụm, inventory ứng dụng, đầu vào, báo cáo nền/lỗi và đề xuất. Không ghi đè dữ liệu lượt này.

Bản tổng hợp dẫn xuất: `descriptive-summary-20261210.json` trong thư mục trên, tạo bằng `scripts/summarize_teastore_remediation.py`. Script ghi mã băm từng tệp đã đọc, 10 Pod ứng dụng/đối chứng tại thời điểm kiểm kê, replica và cổng từng thành phần, kết quả và thời gian hai pha; các pha xác minh thiếu dữ liệu giữ null. Không có ảnh chụp Pod toàn cụm của lượt này nên không suy số đó từ replica hoặc từ lượt khác. Bản tổng hợp không thay thế bộ xác minh bản vá.

Biên nhận cleanup: exported=true, EC2 `i-06d2f5ad78f64a022` terminated, ổ `vol-00c0e51a73730f01b`. Quyền nhánh tạm `70123542` đã gỡ sau khi kiểm tra đúng tên. Hậu kiểm độc lập bằng AWS CLI ngày 10/12/2026 không còn tìm thấy máy và ổ này; xem `results/teastore-remediation-under-48202052495/cleanup-independent-20261210-02.json`. Kết luận chỉ áp dụng cho tài nguyên của lượt này, không phải toàn bộ chi phí project.
