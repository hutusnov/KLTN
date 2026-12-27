# Nhu cầu tài nguyên khi chạy toàn ma trận

## Vì sao Train Ticket chưa được triển khai?

[Lượt 20/10](../../results/s4-train-ticket-20261020-01/summary/summary.json) dừng trước khi tạo không gian tên. Nút có 110 vị trí Pod, trong đó 34 đã dùng. Bộ đầu vào lúc đó cần thêm 109 vị trí. Bộ nhớ có thể cấp phát còn 5.540,18 MiB sau khi trừ yêu cầu hiện hữu, trong khi cần thêm 8.680 MiB kể cả 1.024 MiB dự phòng. Thiếu đồng thời **33 vị trí Pod và 3.139,82 MiB**. Chưa có phép đo kết nối nào của lượt này.

| Thông số | [Đầu vào đã thử](../../results/s4-train-ticket-20261020-01/inputs/tam.json) | [Đầu vào hiện tại](../../benchmarks/applications/train-ticket/generated/tam.json) |
|---|---:|---:|
| Quan hệ TCP | 214 | 216 |
| Pod ứng dụng + hỗ trợ | 68 + 3 | 68 + 3 |
| Pod thăm dò | 38 | 40 |
| Số vị trí cần thêm | 109 | 111 |
| CPU cần thêm theo yêu cầu khai báo (m) | 5.705 | 5.715 |
| Yêu cầu bộ nhớ có dự phòng (MiB) | 8.680 | 8.712 |
| Vị trí thiếu nếu vẫn có 34 Pod trên nút 110 chỗ | 33 | 35 |

Hai TAM cùng ghi s4-candidate-1 nên cần dùng SHA-256 để phân biệt. Bản hiện tại bổ sung ts-delivery-service tới ts-delivery-mongo và ts-notification-service tới ts-notification-mongo qua TCP 27017. Cả hai là nguồn mới, mỗi nguồn có một bản sao. [Căn cứ tĩnh](../../benchmarks/applications/train-ticket/generated/connectivity.json) cần được xác nhận khi chạy. Cột hiện tại là phép tính lại trên dung lượng cũ. Không gán trạng thái đã thử cho bản 216 quan hệ.

## Đối chiếu CPU trên bản chụp nút cũ

Bước kiểm tra ban đầu chỉ xét số vị trí Pod và bộ nhớ. Khi tính lại từ [thông số nút](../../results/s4-train-ticket-20261020-01/raw/commands/000002.json) và [danh sách Pod](../../results/s4-train-ticket-20261020-01/raw/commands/000003.json), nút có 16000m CPU có thể cấp phát và các Pod đã yêu cầu 2715m. Phần còn lại theo khai báo là 13285m. Với TAM 216 quan hệ, ứng dụng và thành phần hỗ trợ cần 5515m, 40 Pod thăm dò cần 200m. Tổng yêu cầu mới là 5715m. Số liệu CPU của cả hai cột là phép tính lại, không phải mức sử dụng đo được.

Nếu giữ nguyên toàn bộ tải đã có trên nút này, để chứa cấu hình hiện tại cần tổng cộng ít nhất 145 vị trí Pod, 10.762 MiB bộ nhớ có thể cấp phát (đã gồm 1.024 MiB dự phòng) và 8430m CPU có thể cấp phát. Đây là ngưỡng tổng cho bản chụp cụ thể. Không dùng trực tiếp làm cấu hình máy ảo hoặc yêu cầu cho từng nút. Cụm mới cần tính lại phần tài nguyên nền của chính cụm đó.

Cách tính dựa trên [đơn vị CPU trong Kubernetes](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/#meaning-of-cpu) và [yêu cầu tài nguyên hiệu dụng của Pod](https://kubernetes.io/docs/concepts/resource-management/effective-pod-requests-limits/). Mã xét các giai đoạn khởi tạo, thành phần tiếp tục chạy cùng ứng dụng và chi phí bổ sung khai báo cho Pod. Với bộ thử hiện tại, bỏ qua nút chưa sẵn sàng, bị khóa lập lịch hoặc mang taint NoSchedule hay NoExecute. Vẫn trừ yêu cầu của Pod đang chờ phân bổ. Phép tính tổng chưa xác nhận khả năng bố trí trên từng nút, đặc biệt khi Pod thăm dò phải chạy cùng nút với nguồn. Chưa tính tải khởi động đồng thời, dung lượng đĩa hoặc thay đổi do chính sách cấp phát mặc định của cụm mới.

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

[Kiểm tra trước triển khai](../../src/netpolguard/experiments/runner.py) xét tổng yêu cầu CPU, bộ nhớ và vị trí Pod cho các Deployment. Trước khi sửa, bộ kiểm tra đếm mã nguồn duy nhất và dùng tên nguồn đối chứng cố định nên có thể bỏ sót bản sao. Thay đổi này chỉ ảnh hưởng dự toán cho lần chạy mới. Gói 180 cặp EC2 được giữ riêng. [Dữ liệu chi tiết](replica-demand.json) ghi số bản sao từng dịch vụ và mã băm TAM.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.audit_replica_demand demand-local.json
Compare-Object (Get-Content docs/experiments/replica-demand.json) (Get-Content demand-local.json) -SyncWindow 0
python -m unittest discover -s tests -p test_replica_demand.py
~~~

## Kiểm tra vị trí Pod sau triển khai

Trình chạy trong `netpolguard.experiments.runner` kiểm tra tổng tài nguyên trước khi tạo không gian tên. Sau khi các Deployment sẵn sàng và trước lần đo nền đầu tiên, trình chạy đọc lại danh sách nút và Pod. Với mỗi nguồn trong TAM và nguồn đối chứng, chương trình đếm các bản sao theo nhãn và không gian tên, rồi tính thêm một Pod thăm dò trên chính nút của mỗi bản sao. Một nguồn dùng chung được tính một lần. Cách đặt này theo trường `nodeName` trong [cấu hình Pod thăm dò](../../src/netpolguard/runtime/dedicated.py).

Kết quả `preflight-probe-placement.json` ghi số Pod hiện có, số Pod thăm dò và mức thiếu vị trí, CPU, bộ nhớ trên từng nút có nguồn. Nếu nguồn chưa được gán nút, trùng giữa các bộ chọn hoặc số bản sao khác cấu hình, bước kiểm tra dừng trước khi có bảng kết quả. Nút không đủ điều kiện hoặc thiếu tài nguyên sẽ chặn đo nền. Phép kiểm tra này áp dụng cho trình chạy thực nghiệm kể trên. Trình chạy các khối S2 và dữ liệu đã thu trước đây được giữ nguyên.

**Kiểm thử ngoại tuyến.** Dùng các Deployment Train Ticket hiện tại, giả lập hai nút trống có giới hạn 110 Pod, 8 CPU và 12 GiB mỗi nút. Khi 68 Pod ứng dụng và ba Pod hỗ trợ đều nằm trên nút thứ nhất, 40 Pod thăm dò nâng nhu cầu lên 111 vị trí. Tổng sức chứa hai nút đủ nhưng nút thứ nhất thiếu một vị trí. Khi gán xen kẽ các Pod theo thứ tự cấu hình giữa hai nút, cả hai đều đủ theo yêu cầu khai báo. Xem [kiểm thử vị trí](../../tests/test_replica_demand.py). Chưa có kết quả chạy Train Ticket trên cụm từ phép kiểm thử này.

Kết quả là ảnh chụp tại thời điểm kiểm tra. Pod chưa được phân nút vẫn tính trong dự toán tổng nhưng chưa thể gán chi phí cho một nút cụ thể. Thay đổi tải, cấp phát IP, giới hạn không gian tên và bộ nhớ sử dụng thực tế có thể làm quá trình tạo Pod thất bại dù dự toán đạt.

## Có cần giảm số Pod thăm dò khi chạy Train Ticket trên một nút?

[Thông số nút đã lưu](ticket-node-input.json) cho phép tính lại theo cấu hình của S2. Giả định Train Ticket chạy riêng sau khi đã dọn hai ứng dụng khác. Bộ hiện tại gồm 68 Pod ứng dụng, 3 Pod hỗ trợ và 40 Pod thăm dò. Cần thêm 111 vị trí, 5.715m CPU và 8.712 MiB kể cả dự phòng 1.024 MiB. Giữ nguyên cách đo toàn ma trận.

| Nút đã ghi nhận | CPU và vị trí Pod có thể cấp phát | CPU còn lại | Bộ nhớ còn lại | Vị trí còn lại |
|---|---|---:|---:|---:|
| Nhỏ, vòng 5 | 4 CPU, 110 Pod | −2.565m | 6.749 MiB | −13 |
| Vừa, các đợt 06–09, 10–13 và 14–17 | 8 CPU, 150 Pod | 1.435m | 22.600 MiB | 27 |

Ba cột cuối là **dự toán theo yêu cầu khai báo**. Số âm chỉ phần thiếu. Dung lượng lấy từ từng nodes.json. Phần hệ thống giả định 12 Pod, 850m CPU và 240 MiB theo capacity.json ngày 12/12 của nút nhỏ. Nhóm chưa có bản ghi đầy đủ các yêu cầu hệ thống tại thời điểm chuẩn bị chạy Train Ticket trên nút vừa. Dự toán không tính đồng thời TeaStore và Online Boutique.

Trên nút nhỏ, riêng ứng dụng và thành phần hỗ trợ đã yêu cầu 5.515m CPU. Chia nhỏ đợt thăm dò vẫn thiếu CPU. Trên nút vừa, có thể giữ cả 40 Pod thăm dò nếu tổng tải hiện hữu trước triển khai không vượt 2.285m CPU, 22.840 MiB và 39 vị trí Pod. Đây là ba điều kiện cần. Trong 71 Deployment, có 25 container không khai báo giới hạn bộ nhớ. Dung lượng còn lại theo yêu cầu khai báo không cho biết mức sử dụng khi các dịch vụ khởi động.

Trước khi đo cần đọc lại nút và Pod thực tế, kiểm tra dung lượng đĩa và khả năng cấp IP, chờ các dịch vụ sẵn sàng, xác nhận đường kết nối trước khi giới hạn rồi kiểm tra toàn bộ 216 quan hệ ở nền. Cả 70 NetworkPolicy đã qua bộ chuyển đổi của NetPolGuard trên máy cá nhân. Chưa có bằng chứng Cilium đã nhập các chính sách này trên cụm. Xem [kế hoạch thử ba ca](train-ticket-pilot.md).

### Tái lập

Lệnh đầu chỉ cần khi trích lại dữ liệu gốc. Tập lệnh lấy thông số từ s2-1712-small-r5 và s2-1812-m06, m10, m14 trong thư mục lưu các đợt đo cùng với reconcile-main/results/single-node-20261212-01/capacity.json. Lệnh sau dùng đầu vào rút gọn trong kho và tính lại [bảng dự toán](ticket-node-fit.json).

~~~sh
python -m scripts.ticket_node_fit input-new.json --extract /path/to/raw-parent
python -m scripts.ticket_node_fit fit-new.json
python -m unittest discover -s tests -p "test_ticket*.py"
~~~

## Kiến trúc và dung lượng ảnh Train Ticket

Ngày 18/12/2026, nhóm đọc danh sách lớp và cấu hình ảnh theo mã băm từ Docker Hub trên máy cá nhân. Nút của đợt s2-1812-m14 ghi linux/amd64. Cả 47 cấu hình ảnh đều xác nhận hệ điều hành Linux và kiến trúc amd64. Với danh sách nhiều kiến trúc, nhóm chọn bản linux/amd64 rồi xác minh lại mã băm của bản đó và tệp cấu hình. Yêu cầu đầu tiên cho ts-admin-user-service hết giờ. Lần sau dùng lại dữ liệu đã xác minh và lấy phần còn thiếu.

[Bảng tổng hợp](ticket-layer-summary.json) ghi 446 lượt tham chiếu lớp nén gzip. Nếu tính riêng từng ảnh, tổng dung lượng lớp là 7.626.827.436 byte (7,103 GiB). Khi chỉ tính một lần cho mỗi mã băm, 135 lớp riêng biệt chiếm 2.377.918.012 byte (2,215 GiB). Đây là dung lượng nén theo thông tin của kho ảnh. Chưa tải lớp ảnh hoặc đo lưu lượng thực tế.

Nút thử có dung lượng lưu trữ tạm có thể cấp phát 29.378.688 KiB (28,018 GiB). Đây không phải số byte trống khi triển khai. Cần kiểm tra dung lượng trống trên máy chủ và trong nút kind, phần ảnh sau giải nén, dữ liệu cơ sở dữ liệu và nhật ký. Không kết luận đủ đĩa chỉ từ kích thước nén.

Gói cục bộ NetPolGuard-Ticket-descriptors-1812.zip chứa dữ liệu gốc và hai lần đọc, SHA-256 `d00f483d3b7332fb30f6ede899bf8bb27be9372e064eb59137e8bb27bebb318b`. Từ thư mục gốc kho mã, dùng lệnh đầu với thư mục metadata đã giải nén để tính lại, không cần truy cập mạng. Lệnh thứ hai lấy lại thông tin công khai khi cần, có thể tiêu thụ hạn mức của Docker Hub. Không tải lớp ảnh. Giữ thông tin cấu hình ảnh thô ngoài Git.

~~~sh
python -m scripts.ticket_layers metadata replay-new.json --offline
python -m scripts.ticket_layers new-cache fetched-new.json
python -m unittest discover -s tests -p "test_ticket_layers.py"
~~~
