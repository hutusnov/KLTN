# Chạy NetPolGuard với Amazon VPC CNI

Đây là tùy chọn cho cụm thử nghiệm EKS dùng NetworkPolicy tiêu chuẩn. Cilium vẫn là mặc định. Dùng cùng TAM, quy tắc lập kế hoạch, ngân sách thăm dò, đối chứng và phân loại TAM/OAM. Không diễn giải thời gian chờ như một quyết định từ chối.

## Chuẩn bị cụm riêng

- Quản trị viên bật NetworkPolicy và nhật ký quyết định trên VPC CNI. Cấu hình add-on đã thử dùng {"enableNetworkPolicy":"true","nodeAgent":{"enablePolicyEventLogs":"true"}}. Xem [hướng dẫn AWS về PolicyEndpoint và nhật ký](https://docs.aws.amazon.com/eks/latest/userguide/network-policies-troubleshooting.html).
- Xem xét events.yaml trước khi cài. DaemonSet trong kube-system chạy UID 0 để đọc tệp nhật ký bị giới hạn quyền trên nút. Chỉ gắn một tệp hostPath ở chế độ đọc, bỏ mọi capability, tắt nâng quyền, tắt token, dùng hệ thống tệp gốc chỉ đọc. Bộ đọc có thể thấy lưu lượng bị từ chối của các ứng dụng khác. Chỉ cấp quyền đọc nhật ký cho người vận hành tin cậy. Không triển khai cấu hình này trên cụm sản xuất dùng chung. Khi tệp bị xoay vòng, khởi động lại bộ đọc và chạy lại phép thử.
- Ngoài quyền thông thường của NetPolGuard, người chạy cần đọc DaemonSet, Pod và logs của bộ đọc trong kube-system, cùng policyendpoints.networking.k8s.aws trên cụm. Pod thăm dò không gắn tệp của nút hay token. Không sửa PolicyEndpoint thủ công.
- Xác nhận đúng context, cài bộ đọc trước khi chạy và chờ rollout hoàn tất. Dùng cùng context trong tệp cấu hình. Chỉ gỡ DaemonSet nếu do mình cài cho lab.

~~~sh
kubectl --context "$CTX" apply --server-side -f infra/eks-vpc/events.yaml
kubectl --context "$CTX" -n kube-system rollout status ds/netpolguard-events
~~~

## CLI

Thêm dòng sau vào cấu hình dự án đã có TAM, manifests, namespaces, controls và context. Với lệnh probe trực tiếp, dùng cờ --cni aws-vpc.

~~~yaml
cni: aws-vpc
~~~

~~~sh
python -m netpolguard doctor --live -c netpolguard.yaml
python -m netpolguard test --live -c netpolguard.yaml
~~~

Doctor kiểm tra sơ bộ. Khi đo, CLI kiểm tra tiến trình cập nhật aws-node, các Pod đọc nhật ký, UID chính sách và danh sách địa chỉ Pod được chọn. Trước và sau lượt đo, CLI đối chiếu phiên bản PolicyEndpoint, danh tính Pod và trạng thái bộ đọc. Đây là bằng chứng từ bộ điều khiển, không chứng minh phiên bản eBPF đã cài trên từng nút. Các đối chứng kết nối vẫn bắt buộc. Chỉ chấp nhận DENY trùng IP hai đầu, hai cổng, giao thức và khoảng thời gian của lần thử. Dữ liệu thiếu hoặc không khớp không đủ để xác nhận bị chặn. Xem evidence.json, oam.json và report.json trong thư mục kết quả.

Bộ đọc chỉ chuyển tiếp sự kiện DENY mới. Mỗi lần tra cứu tối đa 5.000 dòng trong 90 giây gần nhất. Đồng hồ các nút cần đồng bộ. Chưa xác nhận các cấu hình nhiều nút, chính sách mở rộng, IPv6 hay các phiên bản ghi nhật ký khác. Tùy chọn áp dụng cho doctor/test và probe. Tiện ích preflight chuyên Cilium vẫn chỉ dành cho Cilium.

~~~sh
kubectl --context "$CTX" delete -f infra/eks-vpc/events.yaml
~~~
