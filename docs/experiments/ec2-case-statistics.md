# RQ1 và RQ2 theo loại lỗi và ứng dụng

**Kết luận trong phạm vi 180 cặp EC2.** Hai ứng dụng có mức giảm thời gian tách biệt. Dùng số liệu từng ứng dụng khi trình bày lợi ích của S1. Các tỷ lệ gộp chỉ mô tả bộ ca cân bằng 45 cặp mỗi ứng dụng ở mỗi quy mô.

![Phân bố 180 cặp](ec2-distribution.svg)

## RQ2 – Chi phí tính theo cặp

| Quy mô | Ứng dụng thay đổi | Giảm số lần thử | Trung vị thời gian tiết kiệm | Trung vị mức giảm | 50% quan sát ở giữa | Khoảng lấy mẫu lại 95% của trung vị |
|---|---|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 32,53% | 7,54 giây | 3,96% | 3,49–4,36% | 3,80–4,27% |
| Nhỏ | Online Boutique | 67,47% | 81,00 giây | 43,17% | 42,89–43,53% | 42,96–43,53% |
| Vừa | TeaStore | 24,74% | 10,47 giây | 1,14% | 0,92–1,47% | 0,93–1,32% |
| Vừa | Online Boutique | 75,26% | 543,27 giây | 61,75% | 61,61–62,03% | 61,66–62,07% |

Sắp xếp 90 tỷ lệ theo từng quy mô. Hai giá trị ở vị trí 45 và 46 là 5,29% và 42,13% ở quy mô nhỏ, 2,13% và 61,32% ở quy mô vừa. Trung bình của hai giá trị chưa làm tròn cho kết quả 23,71% và 31,73%. Không có cặp nào nằm bên trong hai khoảng trống tương ứng. Khi tỷ trọng thay đổi nghiêng về một ứng dụng, trung vị gộp có thể chuyển hẳn sang nhóm đó.

Ngưỡng giảm 30% số lần thử trong H2 không đạt riêng ở TeaStore quy mô vừa. S1 ở đây bỏ qua không gian tên còn lại. Hai ứng dụng chạy song song nên giảm số lần thử không đồng nghĩa giảm thời gian cùng tỷ lệ. [Phân tích thứ tự](ec2-180/order.md) cho thấy cả hai thứ tự xuất hiện ở từng ca. Chưa tách được tác động riêng của tải máy và thời điểm chạy.

## RQ1 – Hướng sai lệch theo nhãn sơ bộ

| Thay đổi | Loại kết quả | Ca khác nhau | Lượt sai lệch của toàn ma trận | Lượt sai lệch S1 phát hiện |
|---|---|---:|---:|---:|
| Thay bộ chọn nguồn nhưng giữ nguyên quyền | Đối chứng | 2 | 0 | 0 |
| Thêm nguồn | Thừa | 2 | 20 | 20 |
| Thêm quy tắc quá rộng | Thừa | 2 | 20 | 20 |
| Xóa chính sách ứng dụng | Thiếu | 2 | 20 | 20 |
| Xóa quy tắc | Thiếu | 2 | 20 | 20 |
| Bộ chọn nguồn không khớp | Thiếu | 2 | 20 | 20 |
| Sai cổng | Thiếu | 2 | 20 | 20 |
| Sai giao thức | Thiếu | 2 | 20 | 20 |
| Bộ chọn đích không khớp | Thiếu | 2 | 20 | 20 |

Mỗi loại có một ca trên mỗi ứng dụng, năm vòng ở hai quy mô. Việc xóa chính sách ứng dụng dẫn đến thiếu quyền trong cấu hình này vì vẫn có chính sách khác chọn đích. Không suy rộng hướng lỗi sang cấu hình bất kỳ. Toàn ma trận ghi nhận 8.480 lượt khớp và 160 lượt sai lệch. S1 ghi nhận 4.160 lượt khớp, 160 lượt sai lệch và 4.320 lượt chưa thử. Các sai lệch chỉ liên quan [bốn quan hệ](rq2-replay.md). Không có báo sai, bỏ sót hoặc sai hướng theo nhãn hiện tại. Lấy mẫu lại trên các ca đều phân loại đúng chỉ lặp lại cùng tỷ lệ. Không dùng khoảng suy biến đó để kết luận H1 hoặc bảo đảm không bỏ sót.

## Tái lập và phạm vi suy luận

Theo [thiết kế nghiên cứu, mục 9](../../research-design/research-design-details-2026-09-28.md), lấy mẫu lại 2.000 lần theo ca. Chọn hạt giống 20261216 khi phân tích hồi cứu. Mỗi lượt lấy có hoàn lại chín ca mỗi ứng dụng, dùng cùng danh sách cho hai quy mô và giữ nguyên cả năm vòng cùng hai chiến lược. Không phân tầng thêm theo nhóm lỗi vì mỗi ô chỉ có một ca. Tính tỷ lệ giảm từng cặp bằng 100 × (1 − S1 / toàn ma trận), sau đó lấy trung vị. Dùng nội suy tuyến tính ở phân vị 2,5% và 97,5% của các trung vị. Giữ giá trị null khi hai cận trùng nhau. Thống kê cửa sổ thăm dò dùng thời gian dài hơn trong hai tác vụ ứng dụng.

Các khoảng trên mô tả độ biến động khi lấy mẫu lại chính bộ ca đã chọn. Chúng không bao gồm bất định do đổi ứng dụng, đổi đích, môi trường hay nhãn. Chỉ có năm vòng, so với mười vòng dự kiến cho E2. Không coi đây là đánh giá chính thức của H1/H2. Giữ [gói dữ liệu gốc](ec2-180/README.md) riêng và [bảng phân tích máy đọc được](ec2-case-statistics.json) bên ngoài gói.

~~~powershell
$env:PYTHONPATH = 'src'
python docs/experiments/ec2-180/verify.py
python -m scripts.ec2_case_statistics stats-local.json
python -m scripts.ec2_distribution chart-local.svg
python -m unittest discover -s tests -p test_ec2_case_statistics.py
~~~
