# Cụm đánh giá trên NC Cloud

Theo [đề cương](../../docs/DeCuong.txt), cụm chính gồm một nút điều khiển m1.large và ba nút làm việc m1.xlarge. Nếu cấu hình máy ảo đúng như đề cương, cụm cần 28 vCPU, 56 GB RAM và bốn ổ khởi động 100 GB. Hạn mức 32 GB RAM không đủ cho cụm này. Không tự thu nhỏ máy khi so sánh kết quả.

Máy CI m1.large dùng ổ 100 GB khi bật ci. Máy suy luận m1.xlarge chỉ được thêm khi inference_disk_gb lớn hơn 0. Đề cương chưa quy định dung lượng ổ này. Cả sáu máy cần 40 vCPU và 80 GB RAM. Giá trị 72 GB trong kiểm thử chỉ là dữ liệu giả lập.

## Kiểm tra ngoại tuyến

Tại thư mục này, sau khi tải provider đã khóa phiên bản, các bài thử dùng mock_provider và chỉ tạo kế hoạch. Không cần thông tin đăng nhập. Trên Linux có Terraform và Ansible, có thể dùng các lệnh sau trong môi trường thử riêng.

```bash
set -euo pipefail
terraform init -backend=false -input=false -lockfile=readonly
terraform fmt -check
terraform validate
terraform test
terraform test -json -verbose | python3 -c '
import json, sys
for line in sys.stdin:
    row = json.loads(line)
    if row.get("@testrun") in ("cluster","with_helpers") and "test_plan" in row:
        with open("inventory-" + row["@testrun"] + ".json", "x") as f:
            json.dump(row["test_plan"]["output_changes"]["inventory"]["after"], f)'
for name in cluster with_helpers; do
    ansible-playbook -i "inventory-$name.json" check-inventory.yml
done
```

Đã kiểm tra bằng Terraform 1.14.8 trên Windows, OpenStack provider 3.6.0 và Ansible 2.10.8 trên Ubuntu 22.04 qua WSL. Bốn kế hoạch thử đạt, bao gồm hai ca từ chối mạng công cộng và nguồn SSH dạng dải. Ansible chỉ chạy trên localhost, cả hai danh sách máy đều đạt. Chưa kiểm tra thông số thực của NC Cloud, chưa khởi tạo máy hoặc cài Kubernetes.

## Điều kiện trước khi triển khai thật

- Xác nhận dự án OpenStack, hạn mức, cấu hình flavor, ảnh hệ điều hành, cặp khóa SSH đã đăng ký, DNS và quyền gắn một mạng mới vào router đã có. Khai báo biến lab theo mẫu trong lab.tftest.hcl bằng dữ liệu riêng của dự án. Không sử dụng các địa chỉ minh họa để triển khai.
- Chọn mạng riêng /24 không chồng lấn với mạng hiện có, mạng Pod và mạng Service. Nút điều khiển dùng địa chỉ thứ 10, ba nút làm việc dùng 11–13, CI dùng 20 và suy luận dùng 21. Cần có đường định tuyến từ máy quản trị. Không cấp IP công cộng. Kiểm tra đường ra kho gói và kho ảnh.
- Cho phép SSH từ một địa chỉ quản trị. Nhóm bảo mật nội bộ cho phép lưu lượng IPv4 giữa bốn nút cụm, kể cả SSH. Hai máy phụ không tham gia nhóm này. Cấu hình dành cho cụm thử nghiệm riêng. Cần kiểm tra chính sách lưu lượng đi mặc định và MTU trước khi đo.
- Giữ thông tin xác thực, trạng thái Terraform và kế hoạch thật ngoài Git. Dùng thư mục trạng thái riêng. Ổ khởi động sẽ bị xóa khi máy bị hủy. Xuất và xác minh bằng chứng trước khi thay thế hoặc thu hồi máy. Không dùng cấu hình này để quản lý máy EC2.
- Sau khi cấp phát, xuất danh sách bằng `terraform output -json inventory > inventory-lab.json`. Chạy `ansible-playbook -i inventory-lab.json check-inventory.yml` để kiểm tra phân nhóm. Việc này chưa kiểm tra SSH hoặc trạng thái cụm.

## Kiểm tra Cilium trước khi có cụm

Từ thư mục gốc kho, dùng Helm 3.18.6 và Python có PyYAML. Gói cilium-1.18.3.tgz tải từ [kho Helm của Cilium](https://helm.cilium.io/cilium-1.18.3.tgz). Mã băm dưới đây nhận diện bản đã kiểm tra. Lệnh chỉ dựng tài nguyên trong bộ nhớ để đối chiếu.

```bash
set -euo pipefail
echo "ab93b9f4bb186374f87850b154f634568ec9baab4ada0d4077ecb2a710e83067  cilium-1.18.3.tgz" | sha256sum -c -
helm template cilium cilium-1.18.3.tgz --kube-version 1.33.0 --namespace kube-system \
  --set operator.replicas=1 --set ipam.mode=kubernetes --set kubeProxyReplacement=false \
  --set routingMode=tunnel --set tunnelProtocol=vxlan --set hubble.enabled=true \
  --set hubble.relay.enabled=true | python3 -m scripts.check_cilium_render
```

Kết quả ngoại tuyến ngày 20/12/2026 gồm hai DaemonSet cilium và cilium-envoy cùng hai Deployment cilium-operator và hubble-relay, mỗi Deployment một bản sao. Cả năm tham số trong ConfigMap đều khớp. Khi thay riêng IPAM thành cluster-pool, tăng số bản sao relay lên hai hoặc hạ số bản sao operator xuống không, chương trình phát hiện cả ba sai khác.

Chưa xác minh khả năng cấp địa chỉ Pod, MTU của đường hầm VXLAN, kết nối liên nút hoặc hiệu lực NetworkPolicy trên NC Cloud. Nếu chọn K3s, cần đối chiếu [hướng dẫn Cilium cho K3s](https://docs.cilium.io/en/stable/installation/k3s/) và [cấu hình mạng K3s](https://docs.k3s.io/networking/basic-network-options) trước khi triển khai. Chưa có bộ cài tự động trong thư mục này.
