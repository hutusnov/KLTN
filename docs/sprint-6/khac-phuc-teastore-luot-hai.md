# Xác minh khắc phục thiếu quyền trên TeaStore — lượt hai

Lượt [48472572632](https://github.com/hutusnov/KLTN/actions/runs/48472572632), nguồn `1760e9106bf750e46209d1cfd8926a906412385e`, nhánh `feature/remediation-multiport`. **Thất bại ở bước dựng cụm quá thời hạn, chưa chạy TeaStore hoặc xác minh bản vá.** Đây là ca phát triển dự kiến `peer-mismatch`, chưa thuộc bộ đánh giá độc lập.

## Kết quả thực tế

`lab/failure.json` ghi `Bootstrap deadline exceeded` lúc 04:51:48 UTC ngày 10/12/2026. Bootstrap chưa đạt READY trong giới hạn 20 phút. Nhật ký ghi bước cập nhật chỉ mục Ubuntu tải 80,7 MB trong 13 phút 54 giây, tốc độ trung bình 96,7 kB/s; sau đó còn cần tải 84,2 MB gói cài đặt Docker/Python. Khi xuất bằng chứng, vẫn ở bước tải gói và có các dòng `Ign` rồi tải lại. Chưa đủ dữ liệu quy nguyên nhân sâu hơn cho mạng AWS, kho snapshot hoặc máy chủ nguồn.

Không có OAM/báo cáo runtime của lượt này. Không đánh giá hiệu quả CPU 1000m, thời hạn xác minh mới hoặc chất lượng bản vá từ lượt chưa chạy ứng dụng. Không gộp lượt này vào sáu cặp đo hiệu năng hoặc tính thành một ca bản vá sai.

Artifact lab `16366284019`, cleanup `16367516668`; `collect.ps1` đã tải và kiểm tra gói xuất 2.773 byte, SHA-256 `1d45c2fbcb1182b7af36be99c620447f7f29e7ffbafb36eb1a784343676e0128`. Biên nhận exported=true và EC2 terminated. Kiểm kê độc lập lúc 04:53:22 UTC xác nhận máy terminated, ổ không còn; lưu `cleanup-independent.json`. Quyền nhánh tạm `70298693` đã gỡ sau khi kiểm tra đúng tên. Không giữ lab của lượt này để chờ sửa lỗi.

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

Máy của lượt này: `i-080fa9d3b66ce30f8`; ổ: `vol-0cc020c9663a75d42`, đã thu hồi theo bằng chứng trên. Script `collect.ps1` lưu trong cùng thư mục kết quả; chỉ tải khi workflow completed, kiểm tra commit nguồn và từ chối ghi đè artifact cũ. Chạy bằng `./results/teastore-remediation-under-48472572632/collect.ps1`. Bước tiếp theo cần giảm tải dữ liệu không cần thiết ở bootstrap hoặc chuẩn bị môi trường tái lập phù hợp; chưa tăng thời hạn hay mở lượt mới.
