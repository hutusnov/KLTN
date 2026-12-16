# Phạm vi lựa chọn trên bộ thử dùng Pod độc lập

[Chương trình đối chiếu](../../scripts/replay_s3_history.py) đọc dữ liệu ngày 14/10/2026 của bộ thử nhỏ gồm hai không gian tên và chín quan hệ TCP. S3 trong tên tệp là mã bộ thử. Hai thuật toán lập kế hoạch được đánh giá ngoại tuyến là S1 và S2. Không đưa kết quả này vào 180 cặp EC2.

## Từ mẫu kết nối tới sai lệch

Trong 25 ca, API từ chối S3-022 và S3-023. Mỗi ca còn lại có chín quan hệ, thử ba lần cho mỗi quan hệ. Trong 621 lần thử sau thay đổi, 237 lần nhận đúng phản hồi của dịch vụ và 384 lần hết thời gian chờ có sự kiện Hubble ghi nhận chính sách từ chối. Khi đối chiếu sự kiện, chương trình kiểm tra khoảng thời gian, tên Pod, không gian tên, địa chỉ IP và cổng hai đầu của kết nối TCP. Không suy ra từ chối chỉ vì hết thời gian chờ.

Ba lần thử của từng quan hệ đều cho kết quả nhất quán. Tổng cộng 207 lượt quan hệ gồm 171 lượt khớp, 23 lượt thừa quyền và 13 lượt thiếu quyền. Kết quả phù hợp nhãn dự kiến. Chương trình thí điểm thu thập dữ liệu riêng, dùng đối chứng lắng nghe cục bộ. Chưa dùng kết quả này để kết luận độ chính xác của NetPolGuard. Ngoài 621 lần thử trên, có 315 lần kiểm tra nền, gồm ba lượt nền đầu, một lượt trước mỗi ca và một lượt cuối. Tên thư mục restored-baseline chỉ lượt nền **trước** ca tương ứng.

## Đối chiếu kế hoạch

| Quy tắc | Lượt quan hệ được chọn | Lượt bỏ qua | Sai lệch nằm trong kế hoạch |
|---|---:|---:|---:|
| Toàn ma trận | 207 | 0 | 36/36 |
| S1 theo không gian tên | 162 | 45 | 36/36 |
| S2 theo thành phần đầu cuối | 207 | 0 | 36/36 |

S1 giảm 45/207 lượt quan hệ, tương ứng 21,74%. Trong 20 ca, S2 thiếu mẫu Pod của Deployment vì bộ thử sử dụng Pod độc lập. Ba ca khác có thay đổi ngoài NetworkPolicy. S2 quay về toàn ma trận trong cả hai tình huống. Việc bao phủ 36 sai lệch ở đây chưa cho thấy lợi ích chọn lọc của S2. Không suy ra thời gian hay số lần kết nối thực tế của từng chiến lược từ các kế hoạch này.

## Tái lập

Từ gốc kho mã, dùng bản dữ liệu gốc của bộ thử. Chương trình xác minh mã băm bộ ca và mã nguồn đã chạy, dựng lại quan sát từ các tệp measurement.json và hubble.json, sau đó so với [kết quả từng ca](s3-replay.json). Bộ lập kế hoạch chỉ nhận TAM và cấu hình trước, sau thay đổi.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.replay_s3_history ../reconcile-main/results/s3-pilot-20261014-05 s3-local.json
Compare-Object (Get-Content docs/experiments/s3-replay.json) (Get-Content s3-local.json) -SyncWindow 0
```
