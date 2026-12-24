# RQ3 – Bản vá theo quy tắc trên hai ca Ledger

Kết quả tiếp theo nằm trong [phiên kiểm chứng bản vá 51629531285](ledger-rule-51629531285.md). Nội dung dưới đây giữ nguyên phạm vi của đợt trước.

Ngày 24/12/2026, nhóm dùng lại [tám lượt đo của phiên 51613838538](ledger-51613838538.md). Mỗi ca lấy OAM ở giai đoạn có lỗi, TAM và NetworkPolicy bị thay đổi. Thuật toán `propose_rule` giữ nguyên theo mốc `a9d493fc`. Đầu vào của thuật toán không chứa chính sách nền.

| Ca | Thay đổi do phương pháp theo quy tắc đề xuất | Kiểm tra tĩnh |
|---|---|---|
| port-union | Tách hai cổng của journal. Cả reader và publisher dùng được TCP 8111. Chỉ publisher trong hai nguồn này được dùng TCP 8112. | Hết sai lệch dự đoán, không mất quyền truy cập của reader trên 8111 |
| peer-intersection | Bổ sung một mục cho publisher truy cập vault qua TCP 8112, giữ các quyền cũ của archiver và reader. | Hết sai lệch dự đoán, không mở thêm cổng cho publisher |

Cả hai ca đều tạo được YAML có thể đọc lại đúng cấu trúc. NetPolGuard phân tích ảnh chụp chính sách lúc đo và NP-Guard phân tích các khai báo tài nguyên. Cả hai tái hiện đúng lỗi ban đầu và dự đoán 12/12 quan hệ phù hợp sau khi thay chính sách trong dữ liệu đầu vào. Hai phép kiểm tra dùng chung TAM. Chưa kiểm tra các luồng ngoài TAM.

**Giới hạn** — Chưa có bằng chứng Kubernetes chấp nhận bản vá hoặc kết nối thực tế được khôi phục. Các trường `apiAccepted` và `runtimeVerified` trong [kết quả](ledger-rule-static.json) giữ giá trị null. Chưa thể so sánh với mô hình trên hai ca này.

## Tái lập

Giải nén hai tệp ZIP thí nghiệm của gói NetPolGuard-Ledger-51613838538 theo [hướng dẫn](ledger-51613838538.md). Tại gốc kho mã, dùng thư mục đầu ra mới và tệp thực thi NP-Guard có SHA-256 khớp [hồ sơ công cụ](npguard-metadata.json).

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.ledger_rules $data $binary .\ledger-rules
~~~

Mỗi thư mục ca chứa đề xuất, YAML thay thế, đầu vào và kết quả phân tích trước và sau thay đổi. Hai lần chạy lại cho kết quả giống từng byte ở 13 tệp gồm bảng tổng hợp và sáu tệp mỗi ca. Đây là kiểm tra khả năng tái lập, chỉ tính một đề xuất cho mỗi ca.

Khi kiểm chứng trên cụm tạm, cần tái hiện lỗi, đối chiếu mã băm bản vá, đo lại toàn bộ TAM, hoàn tác để tái hiện lỗi và cuối cùng khôi phục chính sách nền. Việc áp dụng bên ngoài môi trường thử nghiệm cần người phụ trách xem xét.
