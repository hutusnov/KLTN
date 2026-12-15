# E0 — Khả năng triển khai NetPolGuard trên EKS

Ngày 14/12/2026 · Nhánh feature/eks-validation · [Phiếu E0](runs/e0-20261214.md)

> Tài liệu ghi nhận thời điểm chuẩn bị E0. Xem [kết quả E1–E3 và chi phí thực nghiệm](runs/e1-20261214144050.md).

## Yêu cầu và kết quả

Kiểm tra khả năng tái hiện sáu ca full-matrix của [bảng đối chiếu](cases.csv) trên EKS độc lập. Không gộp với 180 cặp EC2/kind. Đã kiểm tra ngoại tuyến hai gói gốc, giữ nguyên SHA-256, nhãn pending và evaluationEligible=false. Chưa đo EKS. E1 đang chờ xác nhận danh tính và ngân sách. Kết quả STS của thesis-admin khác tài khoản được giao, default báo InvalidClientTokenId. Không dùng profile của dự án khác. Kết quả liệt kê cụm từ tài khoản khác không cho biết tình trạng cụm KLTN.

## Cơ sở và kiểm tra đầu vào

[e0.py](e0.py) gọi [validate_bundle và compile_mutant](../../src/netpolguard/experiments/runner.py) để kiểm tra tệp, TAM v1alpha1, băm nền và từng mutant. Đối chiếu toàn bộ nhãn, tập ID bị ảnh hưởng, hướng lỗi và operator với CSV, kể cả hai ca tương đương. Kiểm tra này phát hiện ghép nhầm dữ liệu, chưa xác nhận độc lập nhãn nghiệp vụ. Các ảnh ứng dụng khóa bằng digest. Khả năng tải ảnh trên node cần đo khi chạy.

| Gói | Pod ứng dụng + hỗ trợ + probe | Tổng | CPU request | RAM request | Quan hệ |
|---|---|---:|---:|---:|---:|
| TeaStore | 7 + 3 + 7 | 17 | 400m | 1824 MiB | 21 |
| Online Boutique | 12 + 3 + 7 | 22 | 1620m | 1528 MiB | 27 |

Chạy lần lượt. Đề xuất một m6i.xlarge x86_64, 4 vCPU và 16 GiB. Dự trù hệ thống 10 Pod, 1000m và 3072 MiB, dự phòng 5 Pod, 750m và 2048 MiB. Theo từng cực đại cần 37 chỗ Pod, 3370m và 6944 MiB. Đây là giả định lập kế hoạch. Kiểm tra allocatable thực, requests đã dùng, số IP trống trên subnet, ENI và giới hạn maxPods của kubelet trước rollout. Tính lại dựa trên số hệ thống thực tế, dừng khi không đủ cả IP và chỗ đặt Pod. Không lấy requests làm mức sử dụng thực. Chỉ dùng Service ClusterIP, không yêu cầu LB.

## Cách tái lập ngoại tuyến

Từ gốc bản sao sạch chạy các lệnh Python trong [kế hoạch](README.md) với Python 3.12.11. Trên máy chuẩn bị, Python 3.12 nằm trong môi trường gốc của project, launcher py mặc định chỉ thấy 3.10.

```powershell
.\.venv\Scripts\python.exe docs/eks/e0.py
Invoke-WebRequest -Uri https://raw.githubusercontent.com/eksctl-io/eksctl/v0.234.0/pkg/apis/eksctl.io/v1alpha5/assets/schema.json -OutFile .venv/eksctl-schema.json
.\.venv\Scripts\python.exe docs/eks/check_config.py .venv/eksctl-schema.json
```

Mỗi lượt E0 tạo results/eks/e0-<UTC> mới. [Kiểm thử](../../tests/test_eks_e0.py) bao phủ sai ID, trùng ca, drift ở ca đối chứng, đổi trạng thái đánh giá và tăng replica. [Phiếu JSON](runs/e0-20261214.json) lưu danh sách ảnh, hash và mã thoát. [check_config.py](check_config.py) xác nhận schema eksctl v0.234.0 và một số ràng buộc CNI, chưa kiểm tra API AWS hay render Helm.

## E1 — Cấu hình và điều kiện triển khai

1. Xác nhận người chạy dùng profile riêng, STS Account 121378765151 và vùng ap-southeast-2 trước mọi thao tác cấp phát. Chốt ngân sách và giờ xóa. Kiểm tra quota, quyền CloudFormation/EKS/EC2/IAM cần thiết, phiên bản EKS 1.35 còn standard support, add-on tương thích trong vùng và AMI AL2023. Máy chuẩn bị chưa có eksctl và Helm trên PATH.
2. Dùng bản sao [cluster.yaml](cluster.yaml) cho run mới. Thay hậu tố tên và tag Run, thay địa chỉ tài liệu 192.0.2.1/32 bằng IP công khai của người vận hành /32. Kiểm tra VPC CIDR không chồng, hai AZ khả dụng, subnet public gán IPv4 cho node. Dùng VPC riêng, NAT tắt, endpoint private cho node, public giới hạn cho máy điều phối. Ghi lại bản render và chọn phiên bản add-on cụ thể trước triển khai. Dựng bằng eksctl create cluster -f trên bản cấu hình đã duyệt với kubeconfig riêng. Không dùng bootstrap EC2/kind. Tạo lại kubeconfig riêng bằng aws eks update-kubeconfig nếu context chưa là ARN.
3. Dùng [target.py](target.py) với --profile, --name và --kubeconfig để kiểm tra account, ARN, tag, API và CA. Đối chiếu profile trong cấu hình exec của kubectl với danh tính đã duyệt. Không lưu kubeconfig vào Git.
4. VPC CNI cấp IP, tắt tính năng NetworkPolicy của VPC CNI. Cài chart cilium/cilium phiên bản đề xuất 1.20.5 trong kube-system với [cilium.yaml](cilium.yaml) theo [hướng dẫn AWS chaining](https://docs.cilium.io/en/stable/installation/cni-chaining-aws-cni/). Giữ kube-proxy, không dùng hai engine policy. Kiểm tra lại tương thích chart, kernel, VPC CNI và phiên bản EKS trước khi chạy. Tạo Pod thử sau khi chaining sẵn sàng. Xác nhận Cilium quản lý endpoint, có cilium-dbg và Hubble CLI, socket cục bộ đọc được. Relay không thay thế socket [probe.py](../../src/netpolguard/runtime/probe.py) đang dùng.
5. Chạy preflight trong README và kiểm tra kubectl auth can-i theo context riêng. Cần đọc nodes, namespaces, workloads, pods, Services, EndpointSlices, NetworkPolicy và CRD policy Cilium toàn cụm theo [dedicated.py](../../src/netpolguard/runtime/dedicated.py). Cần tạo/xóa namespace lab, quản lý tài nguyên bundle và probe, đọc rollout, exec Pod đo và agent Cilium. Chỉ dùng cụm riêng đã duyệt quyền. Dừng nếu có custom policy Cilium không được backend hỗ trợ. Kiểm tra Pod probe không làm endpoint ready.
6. Trên fixture tách biệt, đo đường cho phép và đường chặn. Lưu IP/UID, socket, thời gian và Hubble POLICY_DENIED đúng luồng. Thiếu đối chứng hoặc chỉ timeout thì dừng. Preflight chỉ xác nhận tình trạng hạ tầng.

## E2 và E3

[Runner](../../src/netpolguard/experiments/runner.py) áp policy trước workload. Vì vậy kiểm tra trước policy phải là lượt riêng, triển khai app.json trong namespace mới đúng bundle, chờ rollout, thử các đường allow bằng nguồn đại diện trước khi áp policy ứng dụng, lưu bằng chứng, kiểm tra UID và dọn namespace đó. Không thay TAM hay ghi kết quả này thành baseline. Xác nhận namespace trống trước khi chạy đúng lệnh E2 ở README.

Mỗi ứng dụng có 3 lần nền và 3 ca × 3 cửa sổ trước/lỗi/khôi phục, tổng 12 cửa sổ dự kiến. Giữ seed 20261020, attempts 1, wait 240 giây, CPU limit probe 1000m. Dừng khi nền không khớp, quan sát thiếu hoặc lỗi khôi phục. Giữ cả sai lệch ngoài dự kiến. Mỗi lượt lưu OAM, report, raw, summary, artifact hashes và phiếu riêng theo [mẫu](run-template.md).

## Dự toán và thu hồi

Đề xuất cửa sổ 4 giờ kể cả tạo và xóa. Nếu bắt đầu 08:00 UTC+7 ngày được duyệt, ngừng tạo ca mới lúc 10:30, bắt đầu thu hồi chậm nhất 11:00, kiểm kê lúc 12:00. Người thu hồi là Quốc Việt. Đây là lịch tương đối, chưa đặt lịch hoặc khởi tạo tài nguyên.

| Khoản | Giả định cho 4 giờ | USD |
|---|---|---:|
| EKS standard support | 0,10 USD/giờ | 0,40 |
| EC2 Linux On-Demand | dự phòng 0,40 USD/giờ | 1,60 |
| EBS gp3 40 GiB | dự phòng 0,15 USD/GiB-tháng × 40 × 4/730 | 0,033 |
| IPv4 công khai | 1 × 0,005 USD/giờ | 0,02 |
| NAT, LB | không tạo | 0 |
| Lưu lượng và log | dự phòng 0,50 + 0,50 | 1,00 |
| Tổng dự kiến | trước thuế, làm tròn lên | 3,06 |

Đề xuất trần 5 USD cho một lượt, chưa duyệt và chưa có cơ chế cắt phí tự động. EC2, EBS, log và mạng là giả định ngân sách, cần báo giá Sydney thực trước E1. Không suy thời gian từ tiến độ EC2. Ghi giờ và ID khi tạo. Nếu sắp hết giờ, dừng và lưu lượt chưa hoàn thành.

Xuất raw vào kho riêng, kiểm tra SHA-256 trước khi dọn. Xác minh tài khoản, tag Run và UID. Kiểm kê Service LoadBalancer, Ingress, PVC/PV và tài nguyên gắn kèm của lab trước khi xóa namespace. Sau khi dọn ứng dụng, dùng eksctl delete cluster với tên cụm riêng, đúng region/profile và --wait. Kiểm tra node group, cụm, stack CloudFormation, EC2/ASG, EBS, ENI, IP, LB, NAT, VPC và log còn lại theo tag và ID đã ghi. Lưu biên nhận ngay cả khi triển khai dở dang. Không xóa theo tag Project chung. Đối chiếu hóa đơn sau khi dữ liệu chi phí cập nhật.

## Nguồn đối chiếu

[Phiên bản EKS](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html) · [Giá EKS](https://aws.amazon.com/eks/pricing/) · [IPv4 và NAT](https://aws.amazon.com/vpc/pricing/) · [EC2](https://aws.amazon.com/ec2/pricing/on-demand/) · [EBS](https://aws.amazon.com/ebs/pricing/) · [Thu hồi cụm](https://docs.aws.amazon.com/eks/latest/userguide/delete-cluster.html).
