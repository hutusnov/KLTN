# Kiểm tra lại một lượt đo toàn ma trận

Người đánh giá dùng bản TAM đã thống nhất trước khi đo và thư mục đầu ra của lệnh probe. Chạy từ gốc kho mã với các thư viện trong requirements.lock. Nếu có nhiều ứng dụng, kiểm tra từng thư mục và từng TAM riêng.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m netpolguard audit-runtime --tam docs/independent-app/tam.yaml --evidence-dir ../ket-qua/blocked
$LASTEXITCODE
~~~

Đường dẫn trên minh họa cách đặt tên cho [bài kiểm tra ứng dụng riêng](ban-giao-viet.md). Thay bằng đường dẫn thực tế. Không lấy tam.json bên trong gói làm bản tham chiếu duy nhất. Lệnh chỉ đọc tệp, không gọi Kubernetes. Trường runtimeExecuted bằng false cho biết đây là lần tính lại ngoại tuyến.

| Mã | Diễn giải |
|---|---|
| 0 | Hồ sơ đầy đủ, mọi quan hệ trong TAM đều khớp |
| 1 | Dựng lại được sai lệch. Xem drift để biết mã quan hệ và chiều lỗi |
| 2 | TAM tham chiếu không đọc được hoặc không hợp lệ |
| 3 | Chưa thể xác nhận kết quả toàn ma trận. Xem message |

Chương trình so tam.json với bản tham chiếu, kiểm tra tập quan hệ, trạng thái hoàn tất, độ ổn định và bản ghi xóa Pod thăm dò. Từ evidence.json, chương trình dựng lại OAM theo các cặp Pod và kiểm tra đối chứng, đối chiếu với oam.json rồi tính lại phân loại để so với report.json. Phạm vi là toàn ma trận của **một lần đo**. Lệnh từ chối hồ sơ chọn lọc kể cả khi các quan hệ được chọn đều khớp. Mỗi tệp JSON kết quả giới hạn 64 MiB. TAM tham chiếu vẫn giới hạn 1 MiB.

Việc đối chiếu không xác thực nguồn gốc hồ sơ, số Pod đang chạy ngoài danh sách đã lưu, phiên bản chính sách thực tế hoặc tính đúng đắn của ý định nghiệp vụ. Cần giữ thông tin phiên, phiên bản mã và mã băm riêng. Lệnh này bổ sung cho bước xem xét kết quả của ứng dụng. Cổng PR cho bộ mẫu có quy trình kiểm tra riêng.

## Đối chiếu trên hồ sơ có sẵn

Đã tính lại sáu hồ sơ thuộc [hai phiên CI](experiments/ci-history.md) và 36 hồ sơ toàn ma trận của [vòng 5](experiments/s2-small-r45/pairs-r5.csv). Hai phiên CI có hai lượt nền khớp và bốn lượt gây sai lệch. Mỗi ứng dụng ở vòng 5 có mười lượt khớp và tám lượt sai lệch. Khi ghép theo mã ca, tập và chiều sai lệch trùng cột referenceDrift ở cả 18 ca. Đây là kiểm tra lại dữ liệu đã công bố, không tăng cỡ mẫu RQ1 hoặc RQ2.

Ví dụ với gói vòng 5 đã giải nén theo [hướng dẫn](experiments/s2-small-r45/README.md), ca 01 của TeaStore trả mã 1 và báo thiếu quyền r010.

~~~powershell
python -m netpolguard audit-runtime --tam benchmarks/extended-candidates-v2/teastore/tam.json --evidence-dir local-r5/out/case01/full-matrix/teastore
python -m unittest discover -s tests -p test_runtime_integration.py
~~~
