# S2 quy mô vừa – Nhật ký vòng 1 trên EC2

Bắt đầu ngày 17/12/2026 (UTC+7), dùng lại máy m7i-flex.2xlarge và cụm kind một nút của thí nghiệm [S1](ec2-180/README.md). Mã chạy `6029999eca6669a81ca7b1d0ac4cebdcf16f0036`, mã SHA-256 của schedule.json trên cụm và bản cục bộ cùng là `d1d5cf238343eb75f399e63fbbce1a300efa5d2780c27991c9c1b74c2dcf7167`. Tách dữ liệu khỏi 180 cặp S1 và 90 cặp S2 nhỏ.

## Điều kiện và giới hạn thời gian

Hai không gian tên có 35 và 33 Pod sẵn sàng trước khi đo, gồm 32 Pod TeaStore, 30 Pod Online Boutique và ba Pod hỗ trợ mỗi bên. Lượt nền đầu tiên mất 897,174 giây. Khi đọc lại bằng chứng, 21 quan hệ TeaStore khớp qua 356 lần thử, 27 quan hệ Online Boutique khớp qua 117 lần thử. Đây là kiểm tra nền, chưa phải kết quả so sánh S2.

Lệnh gốc yêu cầu 18 cặp. Sau lượt nền đầu tiên và trước khi thử bất kỳ thay đổi nào, nhóm giới hạn đợt này ở mười cặp đầu theo lịch để dành thời gian khôi phục trong giới hạn tám giờ. Mỗi cặp có một lần kiểm tra toàn ma trận, một lần chạy S2 và một lần kiểm tra toàn ma trận sau khôi phục. Với 18 cặp, riêng 36 lần toàn ma trận và ba lượt nền đã cần khoảng 9,72 giờ nếu mỗi lượt kéo dài như lần đầu.

## Quy tắc tiếp nhận dữ liệu

Chương trình chạy cũ tạo thư mục từng ca trước khi thay đổi chính sách. Nhóm tạo trước thư mục `out/case10` với một tệp đánh dấu `budget-stop` chứa thời điểm UTC tính bằng giây Unix. Khi đến đây, thao tác tạo thư mục phải dừng với FileExistsError trước khi áp dụng thay đổi thứ 11. Giữ nguyên lỗi trong run.log và trạng thái lệnh từ xa. Không ghi complete.json cho đợt thiếu ca.

Chỉ dùng tùy chọn sau khi có nhật ký dừng đúng điểm, dữ liệu gốc của ba lượt nền và đủ bằng chứng từng cặp trước đó. Thư mục out và run.log nằm cạnh nhau trong thư mục đã giải nén.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.summarize_s2 medium summary.json out --bounded out
```

Bộ tổng hợp kiểm tra lại lịch, cấu hình, kết quả thăm dò và khôi phục. Nếu dừng sớm vì nguyên nhân khác, không dùng dấu mốc này để hợp thức hóa dữ liệu. Chỉ tính các vị trí đã xác minh. Khi chạy tiếp phải dùng phần lịch còn thiếu và kiểm tra nền lại.
