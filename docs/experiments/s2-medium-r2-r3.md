# S2 quy mô vừa trên EC2 – ba vòng đầu

[Vòng 1](s2-medium-r1.md) có 18 cặp. Bốn đợt dưới đây bổ sung 36 cặp. [Đối chiếu lịch đo](s2-medium-r3.json) xác nhận 54/90 vị trí và 372 mã lượt chạy riêng biệt. Mỗi cặp gồm hai chiến lược. Các lượt kiểm tra cấu hình gốc và khôi phục được theo dõi riêng.

| Vòng | Vị trí | Toàn ma trận | S2 | Trung vị giảm thời gian toàn nhánh | Cùng chiều / sai lệch tham chiếu | Đối chứng |
|---|---|---:|---:|---:|---:|---:|
| 2 | [00–08](s2-med-r2-00.json) | 4257 | 162 | 93.87% | 7/7 | 2 |
| 2 | [09–17](s2-med-r2-09.json) | 4257 | 270 | 80.29% | 9/9 | 0 |
| 3 | [00–08](s2-med-r3-00.json) | 4257 | 234 | 83.85% | 7/7 | 2 |
| 3 | [09–17](s2-med-r3-09.json) | 4257 | 198 | 93.85% | 9/9 | 0 |

Vòng 2 giảm từ 8.514 xuống 432 lần thử (94,93%). Bộ nhớ nút giữa hai đợt chênh 4 KiB. Giữ riêng thời gian từng đợt. Kết nối thu thập bị gián đoạn, các tệp đã được đối chiếu SHA-256. Vòng 3 có 18 cặp, ghi nhận đủ 16 sai lệch cùng chiều với toàn ma trận và hai đối chứng không có cảnh báo. Đây là so sánh với toàn ma trận cho RQ2. Nhãn RQ1 còn chờ rà soát độc lập.

Ví dụ tái lập từ thư mục gốc với gói dữ liệu lưu riêng, dùng thư mục đầu ra mới cho mỗi đợt.

```powershell
python -m scripts.extract_s2 NetPolGuard-S2-medium-R2-00-08.zip docs/experiments/s2-med-r2-00.sha256 check-r2-00
python -m scripts.summarize_s2 medium check-r2-00/summary.json check-r2-00/out
```
