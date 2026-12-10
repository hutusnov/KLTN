# Xác minh khắc phục thiếu quyền trên TeaStore — lượt hai

Lượt [48472572632](https://github.com/hutusnov/KLTN/actions/runs/48472572632), nguồn `1760e9106bf750e46209d1cfd8926a906412385e`, nhánh `feature/remediation-multiport`. **Đang chạy, chưa có kết luận bản vá.** Đây là ca phát triển `peer-mismatch`, chưa thuộc bộ đánh giá độc lập.

## Mục đích và cách kiểm tra

Kiểm tra bản vá theo quy tắc có khôi phục kết nối webui → auth TCP/8080 bị sai bộ chọn nguồn hay không. Luồng gồm: đo nền đủ 21 quan hệ → áp dụng lỗi đã khai báo → đo và đối chiếu nhãn lỗi → đề xuất bản vá → đo lại trước bản vá → Kubernetes kiểm tra và áp dụng bản vá trong namespace riêng → đo lại toàn bộ 21 quan hệ → kiểm tra không phát sinh sai lệch mới → phục hồi chính sách → xóa namespace.

Mỗi phép đo dùng 3 lần thử cho mỗi quan hệ, tương ứng 63 lần thử chính, chưa gồm lưu lượng đối chứng và kiểm tra sẵn sàng. Không thay đổi TAM để phù hợp kết quả quan sát. Bộ xác minh quyết định chấp nhận bằng điều kiện xác định; không gọi mô hình trong lượt này.

## Cấu hình đã chọn

| Thành phần | Cấu hình đầu vào; cần đối chiếu artifact sau khi chạy |
|---|---|
| Máy chủ | AWS ap-southeast-2, m7i-flex.large, 2 vCPU, RAM danh nghĩa 8 GiB |
| Lưu trữ | gp3 30 GiB, mã hóa, DeleteOnTermination=true |
| Cụm | kind v0.28.0; Kubernetes v1.33.0; 1 control-plane, không có worker riêng |
| CNI | Cilium 1.18.3; 1 operator; Hubble Relay |
| Ứng dụng | 7 Deployment TeaStore × 1 replica; phiên bản ảnh ghim trong bundle |
| Cổng ứng dụng | 6 dịch vụ TCP/8080; cơ sở dữ liệu TCP/3306 |
| Đối chứng | witness, outsider, sentinel: mỗi Deployment 1 replica; sentinel TCP/8090 và TCP/8091 |
| Thăm dò | 7 danh tính nguồn, 21 quan hệ; timeout kết nối 2 giây; khoảng cách lần thử 1 giây |
| Tài nguyên mỗi Pod thăm dò | request 5m CPU / 16 MiB RAM; limit 1000m CPU / 64 MiB RAM |
| Giới hạn thời gian | mỗi lệnh thông thường 900 giây; xác minh trước/sau 2100 giây; SSM toàn luồng 5100 giây; workflow 110 phút; dừng dự phòng 120 phút |

So với lượt đầu, tăng giới hạn CPU probe từ 100m lên 1000m và điều chỉnh các giới hạn thời gian lồng nhau. Giữ 21 quan hệ và 3 lần thử. Chưa đủ dữ liệu tách riêng ảnh hưởng của CPU và thời hạn; không coi đây là thí nghiệm chứng minh nguyên nhân chậm. Giới hạn CPU/RAM là cấu hình, không phải lượng tiêu thụ đã đo.

Chi tiết các Deployment, Service, requests/limits và cách phân biệt số Pod nằm trong [phụ lục cấu hình TeaStore](../thong-so-day-du-teastore.md). Phụ lục phản ánh cohort trước; tham số 1 lần thử của cohort không áp dụng cho lượt khắc phục này. Số Pod hệ thống và tổng Pod đồng thời phải đọc từ bằng chứng của lượt này, không gán lại số đếm lịch sử.

## Bằng chứng và lệnh

Thư mục `results/teastore-remediation-under-48472572632/` lưu `launch-observation.json` và script `observe.py`. Script chỉ đọc trạng thái bootstrap và tiến trình, kiểm tra đúng tag lượt chạy, dùng STS kiểm tra project trước gửi lệnh SSM; không khởi động lại hoặc sửa lab. Mỗi lần quan sát ghi tệp mới theo CommandId.

```powershell
python results/teastore-remediation-under-48472572632/observe.py
```

Máy của lượt này: `i-080fa9d3b66ce30f8`; ổ: `vol-0cc020c9663a75d42`. Chỉ kết luận thu hồi sau khi có biên nhận xuất bằng chứng, cleanup và kiểm kê độc lập. Việc có hẹn dừng không chứng minh đã xóa ổ hoặc không còn chi phí.
