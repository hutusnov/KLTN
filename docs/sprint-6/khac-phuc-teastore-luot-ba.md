# Khắc phục TeaStore — lượt ba

Lượt [48559125805](https://github.com/hutusnov/KLTN/actions/runs/48559125805), nguồn `7b9de2cd3c2466e62f18974cb566d2c7731cfe01`, suite `teastore-remediation-under`, ca `peer-mismatch`. **Đang chạy; chưa có kết quả xác minh bản vá.**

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

Máy `i-0bfa82a14fdbee644`, ổ `vol-090efd67e7a99e8ec`, quyền nhánh tạm `70359821`. Chưa có biên nhận thu hồi ở thời điểm khởi chạy.
