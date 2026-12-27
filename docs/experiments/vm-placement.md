# Kiểm tra vị trí Pod trên bốn máy EC2

Đợt 21/12/2026 UTC đánh giá việc chuyển Pod đích sang máy ảo khác có làm thay đổi khả năng phát hiện lỗi thiếu quyền hay không. Mỗi ứng dụng có một lỗi đã định trước và hai bố trí. Sáu cặp đo tương ứng ba lỗi riêng biệt. Mỗi bố trí chạy một lần, luôn chạy toàn ma trận trước S2.

## Thiết lập

Một cụm kubeadm tại ap-southeast-2a, một nút điều khiển c7i-flex.large và ba nút thực thi m7i-flex.large, mỗi máy một ổ gp3 32 GiB. Ubuntu 24.04, Kubernetes v1.33.0, containerd 2.2.1, Cilium v1.18.3, IPAM Kubernetes, kube-proxy, Hubble Relay. Bốn máy ảo có mã máy và mã khởi động riêng. Không suy ra bốn máy chủ vật lý khác nhau.

Mã nền 7a982227, kèm các tệp điều phối riêng trong gói bằng chứng. Các ứng dụng chạy lần lượt. Mỗi Deployment có một bản sao. Số Pod cuối ca gồm ba Pod hỗ trợ, loại trừ Pod hệ thống và thăm dò. Train Ticket chỉ triển khai hai dịch vụ config và station cùng hai MongoDB. TeaStore có bảy Pod ứng dụng, Online Boutique có mười hai. Tên ảnh và phiên bản cụ thể nằm trong opened.json và final-pods.json của từng ca.

Mỗi kết nối thử một lần, thời hạn 1 giây, khoảng thử lại cấu hình 0,2 giây, thời gian chờ bổ sung 0 giây. Kiểm tra sẵn sàng mỗi 2 giây trong tối đa 240 giây. Giới hạn CPU mỗi Pod thăm dò 1000m.

## Kịch bản và kết quả

Xác minh kết nối mở và chính sách nền, áp dụng một thay đổi, chạy hai chiến lược trên cùng trạng thái rồi phục hồi và đo lại toàn ma trận. Kiểm tra UID, nút và danh tính Cilium của nguồn và Pod thăm dò, UID và vị trí đích, kết quả TCP và việc thu hồi Pod thăm dò. Giữ nguồn trên nút thứ nhất, chuyển riêng đích sang nút thứ hai ở lần đo khác nút.

| Ứng dụng | Nguồn đến đích | Quan hệ | Pod cuối ca | Phép thử toàn ma trận / S2 | Pod thăm dò toàn ma trận / S2 |
|---|---|---|---:|---:|---:|
| Train Ticket | ts-config-service → ts-config-mongo, TCP 27017 | r023 | 7 | 6 / 2 | 4 / 3 |
| TeaStore | teastore-webui → teastore-auth, TCP 8080 | r010 | 10 | 21 / 2 | 7 / 3 |
| Online Boutique | frontend → adservice, TCP 9555 | r008 | 15 | 27 / 2 | 7 / 3 |

Train Ticket thay nguồn được phép bằng ts-station-service. Hai ứng dụng còn lại dùng ca peer-mismatch, thay bộ chọn nguồn bằng nhãn không khớp. Cả hai chiến lược đều phát hiện đúng quan hệ thiếu quyền trong cả sáu cặp. Toàn ma trận không phát hiện sai lệch khác. Chính sách nền và sau phục hồi đều khớp TAM.

| Ứng dụng | Bố trí | Toàn ma trận (giây) | S2 (giây) | Giảm thời gian |
|---|---|---:|---:|---:|
| Train Ticket | Cùng nút | 41,89 | 27,00 | 35,54% |
| Train Ticket | Khác nút | 43,81 | 28,01 | 36,05% |
| TeaStore | Cùng nút | 89,37 | 29,98 | 66,46% |
| TeaStore | Khác nút | 90,31 | 29,38 | 67,47% |
| Online Boutique | Cùng nút | 117,67 | 35,95 | 69,45% |
| Online Boutique | Khác nút | 115,57 | 35,92 | 68,92% |

Tính từ khi gọi đến khi kết thúc lệnh probe, gồm cả dọn Pod. Tỷ lệ giảm bằng 100 × (1 − thời gian S2 / thời gian toàn ma trận), tính trước khi làm tròn. Không tính dựng cụm, triển khai hay phục hồi. Không dùng số liệu này để ước lượng độ trễ mạng, kết luận về lỗi thừa quyền hoặc khẳng định S2 không bỏ sót trong trường hợp khác. Không gộp với các đợt đơn nút hoặc kind. Nhãn vẫn sơ bộ.

## Kiểm tra sau khôi phục

Trước khi xóa từng namespace, nhóm lưu cấu hình chính sách và trạng thái Pod. Ở cả sáu ca, tên và trường spec của toàn bộ NetworkPolicy trùng với cấu hình nền. Mỗi Deployment có đúng một Pod trên nút đã chỉ định. Tại thời điểm chụp, các container trong những Pod này đều sẵn sàng và có bộ đếm khởi động lại bằng 0. Ảnh chụp cuối ca không loại trừ khả năng một Pod khác đã bị thay thế trước đó.

Tính riêng hai bước so sánh sau khi thay đổi chính sách, toàn ma trận thử 2 × (6 + 21 + 27) = 108 lượt quan hệ. S2 thử 6 × 2 = 12 lượt, giảm 88,89%. Số này không bao gồm đối chứng, đo nền hoặc khôi phục và không phải số lỗi độc lập.

## Chi phí đối chứng và chi phí chung

Trong 30 lệnh đã thực hiện (sáu cặp × năm bước), dữ liệu ghi nhận 444 lần thử chính và 2.220 lần đối chứng. Trước mỗi lần thử, nhóm kiểm tra dịch vụ đích, đường kết nối được phép và đường bị chặn. Sau lần thử, nhóm kiểm tra lại dịch vụ đích và đường được phép. Cả năm đối chứng đều có kết quả hợp lệ ở từng lần thử. Trong riêng bước đánh giá thay đổi, toàn ma trận có 108 lần thử chính và 540 đối chứng. S2 có 12 lần thử chính và 60 đối chứng.

Nếu mỗi ca chỉ chạy một chiến lược sau thay đổi nhưng vẫn thực hiện đầy đủ ba lệnh đo kết nối mở, đo nền và khôi phục, mức giảm thời gian sẽ nhỏ hơn. Gọi C là tổng thời gian ba lệnh dùng chung, F và S là thời gian lệnh toàn ma trận và S2 sau thay đổi. Mức giảm ước tính bằng 100 × (F − S) / (C + F). Đây là phép tính lại từ cùng lượt chạy, giả định C giữ nguyên. Không tính cấp máy, triển khai tài nguyên, thời gian giữa các lệnh hoặc thu hồi cụm.

| Ứng dụng | Bố trí | C (giây) | Giảm riêng lệnh sau thay đổi | Giảm ước tính khi giữ ba lệnh chung |
|---|---|---:|---:|---:|
| Train Ticket | Cùng nút | 201,72 | 35,54% | 6,11% |
| Train Ticket | Khác nút | 185,52 | 36,05% | 6,89% |
| TeaStore | Cùng nút | 292,38 | 66,46% | 15,56% |
| TeaStore | Khác nút | 286,05 | 67,47% | 16,19% |
| Online Boutique | Cùng nút | 407,02 | 69,45% | 15,58% |
| Online Boutique | Khác nút | 378,85 | 68,92% | 16,11% |

Ví dụ với Online Boutique cùng nút, S2 tiết kiệm khoảng 81,72 giây. Khi giữ 407,02 giây dùng chung, tỷ lệ giảm còn 15,58%. Vì thế, không dùng tỷ lệ 69,45% để mô tả toàn bộ quy trình CI. [Dữ liệu thành phần](vm-probe-costs.csv) tách riêng cửa sổ thăm dò và dọn Pod, hai khoảng đã nằm trong thời gian lệnh.

## Tái lập

Gói NetPolGuard-EC2-4VM-7a982227.zip lưu riêng. Sau khi giải nén vào thư mục evidence, chạy từ gốc kho với Python 3.12 và thư viện trong requirements.lock.

~~~powershell
$env:PYTHONPATH='src;.'
python -m scripts.replay_vm_series evidence replay-vm.json
git diff --no-index --ignore-cr-at-eol docs/experiments/vm-series.json replay-vm.json
python -m scripts.vm_probe_costs evidence costs.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/vm-probe-costs.csv costs.csv
~~~

[Chỉ số từng giai đoạn và SHA-256](vm-series.json) cho phép kiểm tra lại sáu tệp tgz. Thư mục ob1 trong teasecond.tgz lưu lần triển khai dừng trước khi đo do thiếu xử lý ServiceAccount. Lần chạy lại tạo đúng 11 ServiceAccount trong cấu hình Online Boutique, giữ nguyên chính sách và TAM. Không tính ob1 vào mẫu. Các lệnh kubectl nằm trong commands.jsonl và lệnh thăm dò nằm trong command.json của từng giai đoạn.
