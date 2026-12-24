# RQ3 – So sánh trên hai ca Ledger

Ngày 25/12/2026 theo giờ Việt Nam, nhóm chạy Qwen3 4B cục bộ với Ollama 0.40.16. Hai ca dùng mã nguồn 5a34a7be, ngữ cảnh 4.096 token, giới hạn đầu ra 2.048 token, nhiệt độ 0, seed 42, tắt chế độ suy luận mở rộng. Mỗi ca chỉ gọi một lần, không sửa câu lệnh hay chọn lại phản hồi. Mã băm và số token nằm trong [kết quả](ledger-qwen.json).

Mỗi phương pháp dùng cùng TAM, OAM và chính sách lỗi của [phiên 51613838538](ledger-51613838538.md). Mô hình nhận thông tin sai lệch được trích từ OAM, không nhận chính sách nền hoặc đề xuất của phương pháp theo quy tắc. [Phiên 51629531285](ledger-rule-51629531285.md) tái tạo bản vá theo quy tắc trên cụm mới và đối chiếu mã băm trước khi áp dụng.

| Ca | Qwen3 4B | Theo quy tắc |
|---|---|---|
| Thừa quyền | 107,187 giây. Vẫn cho reader truy cập journal qua TCP 8112. Đề xuất còn cho archiver truy cập cả 8111 và 8112. Bộ kiểm tra loại đề xuất. | Sau sửa 12/12 khớp, khi hoàn tác tái hiện lỗi |
| Thiếu quyền | 36,953 giây. Lời giải thích đảo ngược kỳ vọng cho phép của publisher trên vault qua TCP 8112. Chính sách trả về giống chính sách lỗi. | Sau sửa 12/12 khớp, khi hoàn tác tái hiện lỗi |

Cả hai phản hồi đều là JSON đọc được, có thể chuyển cấu trúc chính sách sang YAML. Quy trình không xuất tệp bản vá để triển khai vì cả hai đề xuất bị loại. NP-Guard phân tích ngoại tuyến và dự đoán lỗi ban đầu vẫn còn ở cả hai ca, cùng hai quyền dư mới trong ca đầu. Không có quyền nào được mở trên cụm bởi mô hình.

| Tiêu chí | Qwen3 4B | Theo quy tắc |
|---|---:|---:|
| Bản vá qua sàng lọc để triển khai | 0/2 | 2/2 |
| Kubernetes chấp nhận trong số bản đã gửi | Chưa có bản gửi | 2/2 |
| Sửa lỗi và không thêm sai lệch trong TAM trên cụm | Chưa đo | 2/2 |
| Ca có bản vá đạt đủ quy trình trên tổng số ca giao | 0/2 | 2/2 |

Thời gian sinh gồm cả nạp mô hình, lần lượt khoảng 50,83 và 12,67 giây cho phần nạp. Không dùng hai thời lượng này để so sánh chi phí toàn quy trình. Đây là hai ca tổng hợp, chưa đủ để kết luận về ưu thế chung của một phương pháp. Hai ca phát triển trước đây được báo cáo riêng.

## Tái lập phép đối chiếu ngoại tuyến

Từ gốc kho mã, dùng thư mục $source chứa hai thư mục port-union/trial và peer-intersection giải nén từ gói quan sát ban đầu. Biến $data trỏ tới thư mục giải nén gói Qwen3. Biến $binary trỏ tới bản NP-Guard đã ghi mã băm trong docs/experiments/npguard-metadata.json.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.audit_ledger_qwen $source "$data/outputs" $binary .\audit-new
git diff --no-index --ignore-cr-at-eol docs/experiments/ledger-qwen.json .\audit-new\summary.json
~~~

Lệnh trên chỉ kiểm tra lại bằng chứng đã lưu. Kịch bản sinh ban đầu được lưu riêng trong gói và sử dụng đường dẫn tương đối của máy thí nghiệm. Không tính lần phát lại là lần sinh mẫu mới.
