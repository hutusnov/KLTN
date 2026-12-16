# Nhu cầu tài nguyên khi chạy toàn ma trận

## Vì sao Train Ticket chưa được triển khai?

[Lượt 20/10](../../results/s4-train-ticket-20261020-01/summary/summary.json) dừng trước khi tạo không gian tên. Nút có 110 vị trí Pod, trong đó 34 đã dùng. Bộ đầu vào lúc đó cần thêm 109 vị trí. Bộ nhớ có thể cấp phát còn 5.540,18 MiB sau khi trừ yêu cầu hiện hữu, trong khi cần thêm 8.680 MiB kể cả 1.024 MiB dự phòng. Thiếu đồng thời **33 vị trí Pod và 3.139,82 MiB**. Chưa có phép đo kết nối nào của lượt này.

| Thông số | [Đầu vào đã thử](../../results/s4-train-ticket-20261020-01/inputs/tam.json) | [Đầu vào hiện tại](../../benchmarks/applications/train-ticket/generated/tam.json) |
|---|---:|---:|
| Quan hệ TCP | 214 | 216 |
| Pod ứng dụng + hỗ trợ | 68 + 3 | 68 + 3 |
| Pod thăm dò | 38 | 40 |
| Số vị trí cần thêm | 109 | 111 |
| Yêu cầu bộ nhớ có dự phòng (MiB) | 8.680 | 8.712 |
| Vị trí thiếu nếu vẫn có 34 Pod trên nút 110 chỗ | 33 | 35 |

Hai TAM cùng ghi s4-candidate-1 nên cần dùng SHA-256 để phân biệt. Bản hiện tại bổ sung ts-delivery-service tới ts-delivery-mongo và ts-notification-service tới ts-notification-mongo qua TCP 27017. Cả hai là nguồn mới, mỗi nguồn có một bản sao. [Căn cứ tĩnh](../../benchmarks/applications/train-ticket/generated/connectivity.json) cần được xác nhận khi chạy. Cột hiện tại là phép tính lại trên dung lượng cũ. Không gán trạng thái đã thử cho bản 216 quan hệ.

## Dự toán từng ứng dụng

Số liệu là yêu cầu tài nguyên từ cấu hình đã lưu khi chạy riêng từng ứng dụng. Chưa cộng Pod hệ thống, tải khác, dự phòng, dung lượng tạm hoặc bộ nhớ thực tế lúc khởi động. Mỗi dòng có ba Pod hỗ trợ. Số bản sao chỉ áp dụng cho các dịch vụ cho phép tăng bản sao trong [cấu hình](../../scripts/single_node_scale.py).

| Ứng dụng | Bản sao | Pod ứng dụng | Pod thăm dò | Tổng gồm hỗ trợ | CPU (m) | RAM (MiB) | Cặp Pod theo quan hệ |
|---|---:|---:|---:|---:|---:|---:|---:|
| TeaStore | 1 | 7 | 7 | 17 | 400 | 1.824 | 21 |
| TeaStore | 2 | 12 | 12 | 27 | 675 | 3.184 | 56 |
| TeaStore | 6 | 32 | 32 | 67 | 1.775 | 8.624 | 356 |
| TeaStore | 11 | 57 | 57 | 117 | 3.150 | 15.424 | 1.091 |
| Online Boutique | 1 | 12 | 7 | 22 | 1.620 | 1.528 | 27 |
| Online Boutique | 3 | 30 | 13 | 46 | 3.850 | 3.320 | 117 |
| Online Boutique | 6 | 57 | 22 | 82 | 7.195 | 6.008 | 357 |
| Train Ticket | 1 | 68 | 40 | 111 | 5.715 | 7.688 | 216 |

Nút 110 chỗ không đủ cho Train Ticket ngay cả khi chưa cộng Pod hệ thống. Với giả định 12 Pod hệ thống và không có tải khác, Train Ticket cần tối thiểu 123 chỗ, TeaStore 11 bản sao cần 129 chỗ. Chỉ tăng RAM sẽ không giải quyết giới hạn số Pod. Cần kiểm tra thêm CPU, bộ nhớ, khả năng cấp IP, phân bố Pod và trạng thái sẵn sàng thực tế trước khi nhận cấu hình nền.

## Cách tính và tái lập

Bộ thực thi tạo một Pod thăm dò cho mỗi bản sao nguồn và nguồn đối chứng khai báo trong listenerSource. Nếu cùng nguồn xuất hiện trong nhiều quan hệ thì chỉ tính một lần mỗi bản sao. Mỗi Pod thăm dò yêu cầu 5m CPU và 16 MiB. Với từng quan hệ, số cặp bằng số bản sao nguồn nhân số bản sao đích. Dự toán dùng một lần thử chính và năm lần đối chứng cho mỗi cặp. Việc thay đổi số lần thử không làm tăng số Pod thăm dò đồng thời theo công thức này.

[Kiểm tra trước triển khai](../../src/netpolguard/experiments/runner.py) xét tổng yêu cầu bộ nhớ và vị trí Pod cho các Deployment. Trước khi sửa, bộ kiểm tra đếm mã nguồn duy nhất và dùng tên nguồn đối chứng cố định nên có thể bỏ sót bản sao. Thay đổi này chỉ ảnh hưởng dự toán cho lần chạy mới. Gói 180 cặp EC2 được giữ riêng. [Dữ liệu chi tiết](replica-demand.json) ghi số bản sao từng dịch vụ và mã băm TAM.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.audit_replica_demand demand-local.json
Compare-Object (Get-Content docs/experiments/replica-demand.json) (Get-Content demand-local.json) -SyncWindow 0
python -m unittest discover -s tests -p test_replica_demand.py
~~~
