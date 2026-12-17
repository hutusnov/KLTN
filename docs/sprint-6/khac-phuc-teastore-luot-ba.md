# Khắc phục TeaStore — lượt ba

Lượt [48559125805](https://github.com/hutusnov/KLTN/actions/runs/48559125805), nguồn `7b9de2cd3c2466e62f18974cb566d2c7731cfe01`, suite `teastore-remediation-under`, ca `peer-mismatch`. **Đã xác minh bản vá theo quy tắc trên ca thiếu quyền r010, webui → auth TCP/8080.** Đây là một ca phát triển, chưa phải đánh giá độc lập hoặc kết quả mô hình AI.

## Kết quả hậu kiểm

| Pha | Kết quả 21 quan hệ | Thời gian thăm dò / tổng pha (giây) |
|---|---|---|
| Nền | 21 khớp | 307,553 / 355,435 |
| Gây lỗi | 20 khớp, 1 thiếu quyền | 304,368 / 337,654 |
| Đo mới trước bản vá | 20 khớp, 1 thiếu quyền | 301,688 / 335,335 |
| Sau bản vá | 21 khớp | 294,682 / 329,094 |

Mỗi pha quan sát đủ 21 quan hệ với 63 lần thử chính, không có quan hệ chưa kiểm tra hoặc chưa kết luận. Kubernetes chấp nhận bản vá; `targetFixed=true`, `newDrift=[]`, `allIntentRestored=true`, `accepted=true`. Bộ xác minh kiểm tra các chính sách khác không đổi và phục hồi chính sách ban đầu; `restoredStateProbed=false` nghĩa là không đo kết nối lại sau thao tác phục hồi. Runner xác nhận xóa namespace đúng quyền sở hữu. Không suy tính đúng ngoài 21 quan hệ TAM.

Runner chạy từ 20:54:16 đến 21:18:30 ngày 10/12/2026 (UTC+7), khoảng 24 phút 14 giây; không gồm toàn bộ thời gian dựng máy/cụm và xuất artifact. Sinh đề xuất theo quy tắc mất 0,193 giây; lệnh xác minh trước/sau mất 665,561 giây. CPU user/system của các tiến trình con đã thu hồi: pha nền 39,38/9,88 giây, pha lỗi 37,39/9,83 giây, lệnh verify 76,06/19,57 giây. Không phải CPU của Pod hoặc toàn máy, chưa có RAM tiêu thụ.

Inventory thực tế: 10 Deployment, mỗi Deployment 1 replica mong muốn và 1 ready; 10 Pod trong namespace, gồm 7 TeaStore và 3 đối chứng. Ảnh chụp toàn cụm trước thăm dò có 22 Pod, tức 12 Pod ngoài namespace ứng dụng; không phải số Pod cực đại khi thêm probe. Tệp `descriptive-summary.json` lưu từng Deployment, container/image, cổng, requests/limits, Service và nút, kèm mã băm tệp nguồn.

Gói xuất 369.603 byte có SHA-256 `e0a6ec8ebd91964365997003c34645abb364737cdcd9ce316cd42a737bc4cf33`, đã đối chiếu biên nhận. Workflow completed/success; artifact lab `16414268004`; cleanup ghi exported=true, EC2 terminated và ổ đi kèm. Quyền nhánh tạm `70359821` đã gỡ. Sau khi đăng nhập lại và xác nhận đúng project, kiểm kê EC2/EBS độc lập trả danh sách rỗng cho đúng máy và ổ của lượt này; lưu tại `results/teastore-remediation-under-48559125805/cleanup-independent.json`.

Mục đích: hoàn tất phép đo nền → gây lỗi → đề xuất theo quy tắc → xác minh trước/sau trên Kubernetes thật. Giữ 21 quan hệ, 3 lần thử, timeout kết nối 2 giây, khoảng cách lần thử 1 giây, CPU limit probe 1000m. Không gọi mô hình hoặc huấn luyện trong lượt này. Phạm vi vẫn là ca phát triển, không phải tập đánh giá độc lập.

## Khác biệt so với lượt hai

- Bootstrap bỏ chỉ mục bản dịch/CNF/DEP-11, giữ snapshot Ubuntu 20261203T000000Z và các chỉ mục Packages. Chưa có bằng chứng tăng tốc trên AWS tại thời điểm ghi.
- Runner lưu CPU của tiến trình con đã được thu hồi theo từng lệnh; không phải CPU toàn máy hoặc Pod. Chưa đo RAM tiêu thụ.
- Lưu ảnh chụp Pod toàn cụm sau khi ứng dụng sẵn sàng, trước khi tạo Pod thăm dò; không gọi đó là số Pod cực đại.

Cấu hình được chọn giữ như [bảng lượt hai](khac-phuc-teastore-luot-hai.md): EC2 m7i-flex.large 2 vCPU/8 GiB, gp3 30 GiB, kind một control-plane, Kubernetes v1.33.0/Cilium 1.18.3; 7 Deployment TeaStore và 3 đối chứng, mỗi Deployment 1 replica. Cổng ứng dụng TCP/8080 và TCP/3306; đối chứng TCP/8090 và TCP/8091. Cần đối chiếu inventory thực tế sau lượt chạy, không gán cấu hình này thành số liệu quan sát khi chưa triển khai xong.

Thời hạn dựng cụm vẫn 20 phút; SSM phép thử 85 phút, workflow 110 phút, dừng dự phòng 120 phút. Không tăng thời hạn để che lỗi bootstrap. Sau xuất bằng chứng phải kiểm tra cleanup và gỡ quyền nhánh tạm.

## Nguồn và thao tác

Thư mục: `results/teastore-remediation-under-48559125805/`. Có `launch-observation.json`, `observe.py` và `collect.ps1`. Biên nhận yêu cầu chạy: `results/teastore-remediation-dispatch-20261210-03.json`.

Đã chạy `python results/teastore-remediation-under-48559125805/observe.py` để đọc trạng thái; script lưu từng phản hồi theo CommandId, không sửa hoặc khởi động lại lab. `collect.ps1` chỉ dùng sau khi workflow completed; không ghi đè artifact đã tải.

Máy `i-0bfa82a14fdbee644`, ổ `vol-090efd67e7a99e8ec`; biên nhận cleanup và giới hạn hậu kiểm nêu trên. Đã chạy `collect.ps1`, sau đó `python scripts/summarize_teastore_remediation.py --input results/teastore-remediation-under-48559125805/lab/evidence/runtime/teastore-remediation-under --output results/teastore-remediation-under-48559125805/descriptive-summary.json`; cả hai mã thoát 0. Đã đọc bốn báo cáo runtime, cấu hình từng pha, verdict và inventory. Không gộp ca này vào sáu cặp hiệu năng dùng cấu hình một lần thử.
