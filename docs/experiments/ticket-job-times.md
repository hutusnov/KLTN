# Thời gian thực hiện sáu cặp Train Ticket

[Phiên 51576627843](https://github.com/hutusnov/KLTN/actions/runs/51576627843) ngày 24/12/2026 dùng cùng lỗi thiếu quyền r110 trên nhóm dịch vụ rút gọn. Mỗi mức tăng số bản sao dashboard, giữ năm Pod ứng dụng khác và ba Pod hỗ trợ. Mỗi thứ tự có một lượt ở mỗi mức. Thời gian dưới đây tính bằng giây, làm tròn đến giây gần nhất từ [bảng dữ liệu](ticket-job-times.json).

| Pod ứng dụng | Chạy trước | Tạo cụm | Triển khai đến sẵn sàng | Thăm dò toàn ma trận | Thăm dò S2 | Lệnh toàn ma trận | Lệnh S2 | Tác vụ ghép cặp |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | Toàn ma trận | 62 | 117 | 105 | 30 | 157 | 68 | 873 |
| 10 | S2 | 62 | 112 | 106 | 30 | 156 | 68 | 871 |
| 25 | Toàn ma trận | 84 | 107 | 286 | 84 | 399 | 186 | 1.921 |
| 25 | S2 | 69 | 101 | 325 | 98 | 461 | 214 | 2.135 |
| 50 | Toàn ma trận | 69 | 120 | 698 | 207 | 974 | 445 | 4.227 |
| 50 | S2 | 85 | 99 | 585 | 181 | 817 | 397 | 3.656 |

## Cách đọc

- Tạo cụm là thời gian bước tạo kind và cài Cilium. Thời gian triển khai xấp xỉ tính từ lệnh tạo namespace đầu tiên đến khi NetPolGuard kiểm tra xong phạm vi và xác nhận các Pod trong danh sách đo đã sẵn sàng. Mốc cuối lấy từ runStartedAt cộng workloadReadiness. Đây là điều kiện sẵn sàng của phép đo, chưa kiểm tra nghiệp vụ toàn ứng dụng.
- Thăm dò là khoảng probeWindow trong [mã đo](../../src/netpolguard/runtime/dedicated.py). Thời gian lệnh bao gồm khoảng này cùng các bước chuẩn bị, kiểm tra, dọn Pod và xuất kết quả. Các cột có phần thời gian trùng nhau nên không cộng ngang.
- Thời gian tác vụ tính từ started_at đến completed_at trên GitHub, gồm thiết lập, kiểm tra mở kết nối, đo nền, chạy hai chiến lược, khôi phục, thu dọn và lưu dữ liệu. Không tính chờ hàng đợi. Không dùng cột này để suy ra mức giảm thời gian của một quy trình CI chỉ chạy một chiến lược.
- Ở mức 50 Pod, riêng lệnh S2 giảm 51,48–54,34%. Khi cộng ba bước mở kết nối, đo nền và khôi phục vào mỗi phương án, mức giảm ước tính còn 13,44–14,47% theo [công thức đối chiếu](recalculate-thesis.md). Chưa có phép đo tách riêng hai quy trình CI hoàn chỉnh. Hai lượt mỗi mức chưa đủ để ước lượng ổn định biến động theo thứ tự.

## Tái lập

Từ gốc kho mã với Python 3.11 trở lên, dùng gói dữ liệu gốc và một đường dẫn đầu ra mới.

~~~powershell
python -I scripts/ticket_job_times.py NetPolGuard-TrainTicket-51576627843.zip times-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-job-times.json times-local.json
~~~

Chương trình đọc jobs.json và sáu kho con đã đối chiếu SHA-256. Các mốc ở từng giai đoạn nằm trong trial/commands.jsonl, synthetic.time.json và synthetic/evidence.json. Tệp jobs.json cung cấp mốc tác vụ và tạo cụm, có độ phân giải một giây.
