# Đối chiếu nguồn kỹ thuật – 27/12

Số trong ngoặc theo bản NT505-NetPolGuard-27-12-Doi-chieu. Các trang tài liệu có thể thay đổi theo thời gian. Trang stable của Cilium khi đối chiếu hiển thị 1.20.6, trong khi cụm thử nghiệm dùng 1.18.3. Các mục dưới đây giải thích khái niệm. Phiên bản chạy và số liệu thực nghiệm phải lấy từ nhật ký của nhóm.

## Tài liệu nền

- [8] [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) — The two sorts of pod isolation, quyền theo chiều vào và ra, hợp các quy tắc cho phép.
- [9] [Service](https://kubernetes.io/docs/concepts/services-networking/service/) — Defining a Service và EndpointSlices, cập nhật tập đích theo bộ chọn.
- [10] [Policy Enforcement Modes](https://docs.cilium.io/en/stable/security/policy/intro/) — Endpoint default policy, phân biệt default, always và never.
- [13] [Kubernetes Components](https://kubernetes.io/docs/concepts/overview/components/) — Control Plane Components và Node Components, phân công giữa mặt phẳng điều khiển và nút.
- [14] [Pods](https://kubernetes.io/docs/concepts/workloads/pods/) — Đoạn mở đầu, đơn vị triển khai và tài nguyên dùng chung.
- [15] [Labels and Selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) — Syntax and character set và Label selectors, nhãn khóa–giá trị và cơ chế chọn tập đối tượng.
- [16] [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) — Container probes, phân biệt trạng thái sẵn sàng với việc bộ chứa đang chạy.
- [17] [Introduction to Cilium & Hubble](https://docs.cilium.io/en/stable/overview/intro/) — What is Cilium? và What is Hubble?, thực thi dựa trên eBPF và quan sát mạng.
- [18] [Understanding GitHub Actions](https://docs.github.com/en/actions/get-started/understand-github-actions) — The components of GitHub Actions, sự kiện, công việc và máy chạy.

## Phiên bản phần mềm

Dùng git ls-remote cho thẻ phiên bản. Với thẻ có chú thích, lấy commit mà thẻ trỏ đến. Các liên kết sau cố định theo commit đã đọc.

- [21] TeaStore v1.4.2, [tệp triển khai](https://github.com/DescartesResearch/TeaStore/blob/14648b79406db9be0cbbbc1620dd6a688b74109c/examples/kubernetes/teastore-clusterip.yaml). Bảy Deployment bắt đầu tại dòng 2, 37, 72, 116, 156, 196 và 236. Số quan hệ trong TAM do nhóm chọn.
- [22] Online Boutique v0.10.7, [kiến trúc](https://github.com/GoogleCloudPlatform/microservices-demo/blob/5b608cb1dfe317d05e4f1bb8c99b7618452fde87/README.md#L15-L37) và [tệp triển khai](https://github.com/GoogleCloudPlatform/microservices-demo/blob/5b608cb1dfe317d05e4f1bb8c99b7618452fde87/release/kubernetes-manifests.yaml). Có 12 Deployment, gồm bộ sinh tải và Redis. Hình 4.3 gom nhóm để trình bày.
- [23] Train Ticket v0.2.1, [db.js dòng 8](https://github.com/FudanSELab/train-ticket/blob/350f62000e6658e0e543730580c599d8558253e7/ts-ticket-office-service/bin/db.js#L8) và [server.py dòng 29–30](https://github.com/FudanSELab/train-ticket/blob/350f62000e6658e0e543730580c599d8558253e7/ts-voucher-service/server.py#L29-L30). Đây là căn cứ cho đích MongoDB và MySQL của hai dịch vụ. Tác giả ứng dụng không cung cấp dự toán số Pod thăm dò.
- [24] NP-Guard v1.4.4, [List command](https://github.com/np-guard/netpol-analyzer/blob/49264ddb8ecaa2012f78fe56c55adeb509af3bb7/README.md#L47). Lệnh phân tích kết nối từ cấu hình. Số 47/48 quan hệ là [kết quả đối chiếu của nhóm](../../docs/experiments/npguard-comparison.md).

## Đối chiếu trang 48 của báo cáo

[Kiểm tra trước triển khai](../../results/s4-train-ticket-20261020-01/preflight-resources.json) cho thấy 110 − 34 = 76 chỗ trống. Bộ 214 quan hệ cần 109 chỗ, thiếu 33. [Nhật ký](../../results/s4-train-ticket-20261020-01/summary/summary.json) ghi dừng trước khi triển khai.

Với [bộ 216 quan hệ](../../benchmarks/applications/train-ticket/generated/tam.json), hai nguồn bổ sung làm tăng yêu cầu thêm 2 Pod và 32 MiB. Trên cùng bản chụp nút, dự tính thiếu 111 − 76 = 35 chỗ và 8.712 − (7.590,18359375 − 2.050) ≈ 3.172 MiB. Xem [cách tính theo bản sao](../../docs/experiments/replica-demand.md). Hai bộ dữ liệu không phải hai lần chạy toàn cụm.
