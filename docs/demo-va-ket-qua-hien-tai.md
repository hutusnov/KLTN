# Demo và kết quả hiện tại

Ngày kiểm tra: 02/10/2026. Phạm vi: mã TAM/OAM, validator, comparator và CLI trong workspace. Dữ liệu demo được tạo tổng hợp; không có kết nối Kubernetes được đo trong demo này.

## 1. Nội dung có thể đưa vào báo cáo tiến độ

Nhóm đã có tài liệu khảo sát công trình liên quan, khảo sát lỗi NetworkPolicy và mutation testing, thiết kế nghiên cứu cùng tài liệu thiết kế probe/readiness. Phần phần mềm được chạy kiểm tra trong workspace gồm bộ kiểm tra TAM/OAM và bộ phân loại sai lệch offline. Bộ 35 kiểm thử tự động đạt; bốn tình huống demo trả đúng trạng thái và mã kết quả dự kiến. Các kết quả này xác nhận hành vi trên dữ liệu kiểm thử, chưa chứng minh độ chính xác phát hiện lỗi trên Kubernetes.

Tài liệu probe/readiness của Việt, mục 7, có mô tả các lần chạy kind/Cilium. Chưa có mã và raw artifact tương ứng trong workspace để chạy lại; các số liệu đó không được nhập vào bảng kết quả đã xác minh dưới đây. Trong buổi báo cáo, Việt trình bày nghiên cứu và thiết kế nếu chưa chuẩn bị được phần chạy thực tế.

## 2. Trình tự thao tác demo

Mở PowerShell tại `D:\STUDY\KLTN`. Trước buổi báo cáo, chạy toàn bộ một lần bằng đúng môi trường này.

```powershell
Set-Location D:\STUDY\KLTN
.\.venv\Scripts\python.exe -m netpolguard validate-tam examples/tam/minimal.yaml
$LASTEXITCODE
.\.venv\Scripts\python.exe -m netpolguard validate-oam --tam examples/tam/minimal.yaml --oam examples/oam/match.json
$LASTEXITCODE
.\.venv\Scripts\python.exe -m netpolguard diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json --format markdown
$LASTEXITCODE
.\.venv\Scripts\python.exe docs/demo-offline.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

1. Mở `examples/tam/minimal.yaml`. Nói: “Frontend được phép kết nối database TCP/5432; database không được chủ động kết nối frontend TCP/8080. Đây là hai quan hệ có hướng khác nhau.”
2. Chạy validate-tam. Nói: “Bộ kiểm tra xác nhận cấu trúc và tham chiếu hợp lệ. Nó không chứng minh ý định nghiệp vụ là đúng.”
3. Mở `examples/oam/match.json`, chỉ ra tamSha256, config, plan và attempts. Nói: “OAM này là mẫu tổng hợp; mỗi lần thử lưu outcome và điều kiện đo.”
4. Chạy validate-oam, sau đó diff. Nói: “Hai quan hệ đều khớp, kết quả pass và mã 0 trong phạm vi kế hoạch khai báo.”
5. Chạy demo-offline.py. Dừng đọc từng CASE: match; under-and-over-permission; missing-attempt; wrong-tam-hash. Không chỉnh TAM để ép khớp quan sát.
6. Chạy unittest. Nói: “35 ca kiểm thử đạt. Đây là kiểm thử logic, không phải 35 thí nghiệm NetworkPolicy trên cluster.”

Script gọi trực tiếp hàm main của CLI bốn lần; các dòng `CLI exit code` là số hàm trả về. Mã thoát của toàn script bằng 0 nếu cả bốn kết quả đúng mong đợi. Vì vậy `$LASTEXITCODE` sau script không lần lượt là 0,1,3,2; muốn xem mã tiến trình cho từng ca phải chạy từng lệnh CLI riêng với file tương ứng.

## 3. Kết quả đã chạy lại

| Ca demo | Dữ liệu được thay đổi | Kết quả thực tế | Mã CLI |
|---|---|---|---|
| Match | Giữ mẫu gốc | 2 match, coverage 2/2 | 0 |
| Under và over | Mọi attempt của probe-1 thành timeout; probe-2 thành connected | 1 under-permission, 1 over-permission, coverage 2/2 | 1 |
| Thiếu lần thử | Xóa attempt đầu tiên | 1 match, 1 inconclusive, coverage 1/2 | 3 |
| Sai TAM hash | tamSha256 thành 64 ký tự 0 | invalid, lỗi tam.mismatch | 2 |
| Unit tests | Chạy tests/test_tam.py và tests/test_oam_diff.py | 35 tests, OK | 0 |

Log chạy đạt: [demo.txt](D:/STUDY/KLTN/results/demo-offline-20261002-101256/demo.txt) và [tests.txt](D:/STUDY/KLTN/results/demo-offline-20261002-101256/tests.txt).

Hai lần chạy trước bị lỗi môi trường do các file desktop.ini trong thư mục schema của thư viện jsonschema_specifications. Các file metadata đã được chuyển sang thư mục dự phòng tmp/report-review; không đổi mã thuật toán. Log thất bại vẫn giữ trong results/demo-offline-20261002-101228 và results/demo-offline-20261002-101243. Cần dùng môi trường dependency sạch để tái lập; không lấy các lỗi import này làm kết quả đánh giá comparator.

## 4. Phân vai khi chưa có demo runtime

- Tú: related work, RQ/phạm vi, TAM, CLI và kết quả kiểm thử.
- Việt: taxonomy, một operator với tác động dự kiến; thiết kế probe chuyên dụng, điều kiện bắt đầu đo và cách thu bằng chứng. Ghi rõ phần này là trình bày thiết kế nếu chưa có chương trình chạy.
- Cả hai: trình bày điểm giao tiếp cần tích hợp giữa producer OAM và comparator. Chưa tuyên bố hoàn thành quy trình TAM → probe Kubernetes → OAM → diff.

Kịch bản đầy đủ tuần 1–4: `docs/demo-nhom-tuan-1-4.md`. Hướng dẫn đọc mã: `docs/doc-hieu-code.md`.
