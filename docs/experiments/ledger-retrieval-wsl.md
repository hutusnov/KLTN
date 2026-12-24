# RQ3 bổ sung – Kiểm chứng bản vá Ledger trên WSL2

Ngày 25/12/2026 (UTC+7), một trong hai đề xuất Qwen3:4b có bổ sung tài liệu truy xuất đã vượt qua cả sàng lọc tĩnh và kiểm thử trên Kubernetes. Ca port-union bị loại từ bước tĩnh. Chỉ ca peer-intersection được gửi đến Kubernetes và được chấp nhận. Dùng lại câu trả lời đã lưu trong [thử nghiệm ngoại tuyến](ledger-retrieval.md).

## Kịch bản

Cụm kind 0.28.0 một nút chạy Kubernetes 1.33.0, Cilium 1.18.3 trên Ubuntu 24.04, Docker 29.1.3. WSL2 nhận 16 CPU logic và 7.752 MiB RAM. Mã nguồn 272c0c47b6522d85876034b8f148b392b8f25d75. Mỗi lượt kiểm tra toàn bộ 3 nguồn × 2 đích × 2 cổng TCP (8111, 8112). Mỗi quan hệ thử một lần, chờ tối đa 1 giây. Giới hạn CPU Pod thăm dò 1000m. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi 2 giây.

| Chính sách | Quan hệ khớp | Thời gian lệnh thăm dò (giây) |
|---|---:|---:|
| Mở kết nối, đối chiếu ma trận cho phép tất cả | 12/12 | 122,48 |
| Nền | 12/12 | 126,12 |
| Tạo lỗi thiếu quyền | 11/12 | 133,09 |
| Áp bản vá | 12/12 | 129,08 |
| Áp lại chính sách lỗi | 11/12 | 131,61 |
| Khôi phục nền | 12/12 | 127,08 |

Hai lần sai lệch đều do publisher không thể kết nối tới vault trên TCP 8112. Bản vá cho phép publisher truy cập cổng này, giữ chặn TCP 8111 và không phát sinh sai lệch khác trong ma trận. Phần giải thích của mô hình mô tả sai quyền ban đầu của reader trên TCP 8112, vẫn cần người đọc rà soát.

Tổng cộng 72 phép thử chính trên sáu trạng thái của một ca. Kết quả đạt 1/1 bản vá được triển khai và 1/2 đề xuất ban đầu. Hai ca đã được xem khi điều chỉnh đầu vào. Kết quả thăm dò này chưa tách riêng tác động của truy xuất và không thay thế đánh giá RQ3 chính. Không gộp thời gian với phép đo trên GitHub Actions.

## Đối chiếu

[Số liệu từng lượt](ledger-retrieval-wsl.json) được tổng hợp từ run-20261224-214210. Trong gói dữ liệu, xem trial/commands.jsonl, trial/candidate.yaml và trial/<lượt>/synthetic/report.json. Chạy từ gốc kho mã với PYTHONPATH gồm src và thư mục hiện hành.

~~~text
python -m scripts.verify_ledger_retrieval audit run-20261224-214210/trial 272c0c47b6522d85876034b8f148b392b8f25d75
~~~

Sau khi lưu sáu lượt và kết quả kiểm tra, tệp lệnh điều phối bị sửa khi đang chạy nên Bash kết thúc với lỗi cú pháp. Đã chạy riêng phần kiểm tra lại, ghi trạng thái cuối và xác minh bản sao trên Windows. Mốc finished.txt ghi thời điểm kết thúc kiểm tra bổ sung. Các thời gian trong bảng lấy từ synthetic.time.json của từng lượt.
