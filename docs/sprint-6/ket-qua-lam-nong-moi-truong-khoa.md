# Lượt làm nóng với môi trường Python và kho gói cố định

## Yêu cầu và cấu hình

Xác minh bootstrap dùng snapshot Ubuntu `20261203T000000Z` và phép đo tuân thủ khóa bản dựng Python/thư viện trước các cặp đo mới. Lượt [47402106454](https://github.com/hutusnov/KLTN/actions/runs/47402106454) dùng commit `770a4cc55fc0b0c8d28d7bf1cd8a7bab08a50a87`, cặp 0 (làm nóng), full-matrix trước change-aware. Ứng dụng TeaStore và cấu hình bản sao/cổng theo [báo cáo nền](../cau-hinh-nen-thu-nghiem.md).

## Kết quả hậu kiểm

Dữ liệu tại `results/teastore-locked-warmup-47402106454/`. Gói xuất khớp SHA-256 `d6aaed6acd56c1158d17fb789a0358d869716f60407ed2b66df26d1c44d74099`. `warmup-verified.json` được tạo sau kiểm tra hash, mã nguồn, các baseline, TAM/OAM và môi trường ghi nhận so với khóa. Hai lượt đều qua kiểm tra. Lỗi đường dẫn tương đối trong lệnh hậu kiểm đầu tiên đã được sửa bằng đường dẫn tuyệt đối; không chỉnh raw.

| Cửa sổ mutant | Full-matrix | Change-aware |
|---|---:|---:|
| Probe / attempts chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 96,815705 | 95,952963 |

`bootstrap/ubuntu-snapshot.txt` ghi đúng mốc; bản dựng Python và PyYAML/jsonschema khớp `environmentLock`. Định nghĩa mới có hash `984aabf326902373eb9efaab4de915c4c6c7e1f4648509896720a084f02bcba3`, khác nhóm chẩn đoán cũ. Đây là lượt làm nóng, không đưa vào thống kê sáu cặp đo hoặc kết luận tăng tốc; mức giảm probe của ca này vẫn bằng 0. Việc khớp khóa không chứng minh mức tranh chấp tài nguyên hay mọi gói hệ điều hành giống nhau giữa các máy.

## Tái kiểm tra

### Tài nguyên tiến trình điều phối tại cửa sổ mutant

| Chiến lược | CPU user (giây) | CPU system (giây) | RSS đầu (MiB) | RSS cuối (MiB) |
|---|---:|---:|---:|---:|
| full-matrix | 0,46 | 0,11 | 33,137 | 33,156 |
| change-aware | 0,50 | 0,09 | 33,270 | 33,383 |

Đọc từ `pair-00/<strategy>/raw/peer-mismatch/mutant/controller-resources.json`, đã đối chiếu hash với `artifact-hashes.json` của từng lượt. RSS quy đổi từ byte bằng cách chia 1.048.576. Chỉ đo tiến trình điều phối, không gồm kubectl, Pod hoặc toàn cụm; hai điểm RSS không phải đỉnh. Không suy kết quả chi phí tài nguyên từ chênh lệch của lượt làm nóng.

Đọc manifest tại `lab/evidence/runtime/teastore-pair/manifest.json`, gọi `measurement` trong `scripts/summarize_paired_experiment.py` với đường dẫn tuyệt đối tới từng thư mục `pair-00/full-matrix` và `pair-00/change-aware`. Hàm `summarize` chủ động bỏ cặp làm nóng nên không dùng số cặp được tổng hợp để nghiệm thu lượt này. Giữ nguyên `mainEvaluationEligible=false`.

## Thu hồi và công việc còn lại

Workflow success, biên nhận `cleanup/cleanup.json` ghi `exported=true`, máy `i-069b943467e0bb14b` terminated và EBS `vol-0ff3d36f0e568e319`. Bước cleanup chỉ thành công sau kiểm tra EBS không còn. Quyền nhánh tạm đã gỡ. Truy vấn AWS local hậu kiểm bị hết phiên, nên kết luận thu hồi dựa trên workflow/biên nhận, không phải kiểm kê local mới.

Còn sáu cặp đo theo định nghĩa mới, đối chiếu môi trường giữa lượt, và nghiệm thu nhãn độc lập trước đánh giá chính thức. Chưa coi lượt này là kết quả huấn luyện hoặc đánh giá khắc phục bằng mô hình.
