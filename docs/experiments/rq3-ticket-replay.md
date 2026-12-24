# Đối chiếu kết quả sửa chính sách trên Train Ticket

## Mục đích

Kiểm tra lại nhật ký gốc của bốn ca đã áp bản vá trên kind và tái tạo một đề xuất mới từ hai lần quan sát price-wide. Dữ liệu lấy từ các lượt GitHub Actions 50491173750 và 50645625007. Giữ gói trong phạm vi nhóm vì nhật ký chứa thông tin của cụm thử nghiệm.

## Cách chạy

Giải nén vào đường dẫn ngắn. Dùng Python 3.12 và các thư viện trong requirements.lock. Bước cài thư viện có thể cần Internet. Khi đã có môi trường, lệnh đối chiếu chỉ đọc tệp tại máy, không yêu cầu tài khoản đám mây, Git, kubectl hoặc mô hình.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
$env:PYTHONPATH="src;."
.\.venv\Scripts\python.exe -m scripts.replay_ticket_remediation archives ket-qua.json
~~~

Mỗi lần chạy dùng tên đầu ra mới. Chương trình kiểm tra SHA-256 của ba gói gốc trước khi giải nén vào thư mục tạm. Có thể so sánh nội dung JSON với expected.json. Trên Linux dùng dấu hai chấm để phân tách các thư mục trong PYTHONPATH.

## Đọc kết quả

- Trong historicalCases, mở stages của từng ca config, station, peer-mismatch và extra-peer. Hai giai đoạn reference và rollback phải có cùng sai lệch. Ở patch và restore, drift phải rỗng. Kiểm tra attempts và exitCode trước khi kết luận. Hai ca còn lại trong chuỗi sáu giai đoạn là kiểm tra kết nối mở và chính sách nền.
- Trong priceWide, fullObservations bằng 2 và measuredRelations bằng 17. Cả hai lần quan sát đều tạo cùng chính sách giữ quyền của giao diện và thêm quyền cho hai nguồn thiếu. Trường runtimePatchVerified bằng false vì hai OAM lịch sử chỉ ghi nhận lỗi trước sửa. Bản vá đã được kiểm chứng riêng trong [phiên 51554546970](source-price-51554546970.md).
- scope chỉ đối chiếu phạm vi đích theo nhãn khai báo. Kết quả phân tích tĩnh 216 quan hệ được lưu trong docs/experiments/rq3-price-extension.json. Lệnh này không chạy lại NP-Guard. Không dùng số liệu đó để thay cho phép đo trên cụm.
- runtimeExecuted và modelExecuted của lần phát lại đều bằng false. Đây là dữ liệu kiểm tra phương pháp theo quy tắc. Không cộng vào số bản vá do mô hình tạo hoặc số lượt thực nghiệm mới.
