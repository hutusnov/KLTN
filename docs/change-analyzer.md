# Job 3.1 — Phân tích thay đổi manifest

Ngày thực hiện: 07/10/2026. Đây là mô-đun offline đầu tiên của sprint tuần 5–6, theo tab Task của [bảng công việc](https://docs.google.com/spreadsheets/d/1fk-ou0JC38lhn4w0OVgoc4p0VU2l3oGCf_p0x9kC1CA/edit?gid=0).

Tích hợp fixture tuần 5–6: [taxonomy/operator](mutation-operators.md) và [ground-truth cases](ground-truth-cases.md) cung cấp snapshot trước/sau theo giao diện hiện có. Nhãn mutation chỉ phục vụ đối chiếu đánh giá, không đi vào bước phân tích thay đổi.

## Chức năng và vị trí trong luồng

Hai snapshot manifest trước/sau → Change Analyzer → các tài nguyên/trường thay đổi và phạm vi ảnh hưởng dự kiến → Probe Planner (Job 3.2) → probe runtime → OAM → so sánh TAM/OAM.

Mô-đun này không tạo Pod, không sửa cluster, không quyết định allow/deny hoặc kết luận hồi quy. Nó cung cấp dữ liệu đầu vào cho bước chọn quan hệ cần đo. Chưa hiện thực graph hoặc lựa chọn relation TAM trong Job 3.1.

## Cách chạy

Từ thư mục gốc KLTN, dùng PowerShell:

```powershell
.\.venv\Scripts\python.exe -m netpolguard analyze-changes --before examples/changes/before.yaml --after examples/changes/after.yaml
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Ví dụ thay cổng ingress TCP 8080 thành 8081. Kết quả cần có một NetworkPolicy `modified`, `changedPaths: ["/spec/ingress"]`, ngữ cảnh policy trước/sau và `impact.mode: namespace`, namespace `shop`. Đây là dữ liệu mẫu tổng hợp, không phải kết quả runtime hoặc ground truth mutation đã xác minh.

## Hợp đồng đầu vào

- `--before` và `--after`: mỗi phía nhận một hoặc nhiều đường dẫn JSON/YAML. Hỗ trợ một object, mảng object, `apiVersion: v1 / kind: List`, YAML nhiều document ngăn bằng `---`.
- Hai phía phải bao quát cùng phạm vi tài nguyên dự kiến. Thiếu file ở phía sau sẽ được hiểu là xóa tài nguyên; công cụ không thể tự biết file bị quên hay thực sự bị xóa.
- Dùng manifest đã render từ Helm/Kustomize ở cả hai revision. Chưa đọc Git diff, chưa render template và chưa đọc cluster. Thay đổi tên file nhưng cùng danh tính/nội dung tài nguyên không tạo thay đổi.
- Tài nguyên namespaced đã hỗ trợ thiếu namespace được gán `--default-namespace` (mặc định `default`). Tài nguyên không hỗ trợ không được tự suy đoán scope.
- Mỗi tài nguyên phải có apiVersion, kind, metadata.name. Từ chối danh tính trùng, generateName không có name, YAML alias, khóa trùng và kiểu cấu trúc cơ bản sai. Giới hạn 1 MiB mỗi file; không thay Kubernetes API validation.
- Snapshot rỗng phải ghi rõ `[]` hoặc List có `items: []`. File YAML rỗng bị từ chối để tránh nhận nhầm xóa toàn bộ.

## Hợp đồng đầu ra

| Trường | Ý nghĩa |
|---|---|
| `beforeSha256`, `afterSha256` | Hash nội dung snapshot sau chuẩn hóa; không phải Git commit hoặc hash TAM |
| `changes[].resource` | API group, kind, namespace và name; API version đổi vẫn là sửa cùng tài nguyên |
| `action` | added, deleted hoặc modified; đổi name/namespace thành xóa cũ + thêm mới |
| `changedPaths` | JSON Pointer; mảng thay đổi được ghi ở mức toàn mảng, không phân tích chỉ số từng rule |
| `beforeContext`, `afterContext` | Labels, selector hoặc policy spec cần cho bước sau; giữ cả hai phía để không mất đối tượng do selector cũ chọn |
| `impact` | Gợi ý namespace hoặc toàn bộ; có lý do ở từng tài nguyên |
| `heuristic` | Luôn true; không có bảo đảm phát hiện mọi hồi quy |

Exit 0 chỉ có nghĩa phân tích đầu vào thành công, kể cả khi có thay đổi. Exit 2 nghĩa đầu vào không hợp lệ. Không sử dụng exit 0 của lệnh này làm CI pass cho kết nối ứng dụng.

## Quy tắc phạm vi ban đầu

| Thay đổi | Gợi ý phạm vi |
|---|---|
| NetworkPolicy `networking.k8s.io/v1` | Mọi quan hệ có ít nhất một đầu trong namespace của policy; chưa thu hẹp theo cổng hoặc selector |
| Pod/Service v1, Deployment/StatefulSet/DaemonSet/ReplicaSet apps/v1, Job/CronJob batch/v1 | Mọi quan hệ có ít nhất một đầu trong namespace tài nguyên |
| Namespace | Toàn bộ, vì nhãn namespace có thể được tham chiếu từ policy ở namespace khác |
| Loại tài nguyên hoặc API version chưa hỗ trợ, kể cả CiliumNetworkPolicy/ConfigMap/Secret | Toàn bộ; không bỏ qua thay đổi chưa hiểu |
| Chỉ đổi status hoặc metadata do server quản lý: uid, resourceVersion, generation, creationTimestamp, managedFields | Bỏ qua |

Các trường khác, gồm annotations và replica count, vẫn tạo thay đổi. Danh sách rule đảo thứ tự cũng có thể tạo thay đổi. Đây là lựa chọn ưu tiên phạm vi rộng trong phiên bản đầu, có thể chọn dư. Nếu mode là `all`, danh sách namespaces không giới hạn phạm vi.

## Cơ sở và giới hạn

Tài liệu Kubernetes [Network Policies — The NetworkPolicy resource; Behavior of to and from selectors](https://kubernetes.io/docs/concepts/services-networking/network-policies/) mô tả podSelector, namespaceSelector, ingress/egress và cổng. Tài liệu [Labels and Selectors — Label selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) mô tả selector theo nhãn. Truy cập 07/10/2026. Đây là nguồn đặc tả; không phải bằng chứng về độ chính xác của heuristic.

Quy tắc mở rộng phạm vi trong bảng trên là quyết định thiết kế của nhóm. Chưa đo mức giảm probe hoặc recall. Không phát hiện thay đổi ngoài snapshot, thay đổi CNI/hạ tầng không được khai báo, hoặc hành vi runtime không thể suy ra từ manifest. Không xuất nội dung Secret/ConfigMap; với loại tài nguyên không hỗ trợ chỉ có đường dẫn trường và dấu hiệu fallback.

## Việc tiếp theo của Tú

Job 3.2: nối TAM với danh tính workload, service và policy; xây dependency graph; biến phạm vi ảnh hưởng thành danh sách relation có lý do chọn; hỗ trợ full-matrix làm tham chiếu. Chỉ đánh giá tiết kiệm và bỏ sót sau khi nối được probe runtime cùng ground truth độc lập.

## Kết quả kiểm chứng ngày 07/10/2026

- 50 unit test đạt: 35 test TAM/OAM hiện có và 15 test Change Analyzer.
- Demo CLI nhận đúng một policy modified, đường dẫn `/spec/ingress`, phạm vi namespace `shop`.
- Artifact: `results/change-analyzer-20261007-205918/tests.txt`, `analysis.json`, `verification.json`. Đây là test offline và ví dụ tổng hợp, không phải thí nghiệm runtime.
- Đã sửa đường dẫn editable trong `.venv` sau khi repo chuyển vào thư mục `KLTN` con và chuyển các file `desktop.ini` gây lỗi đọc schema ra thư mục sao lưu trong `.venv`. Lệnh `python -m netpolguard` và unit test đã chạy được. Cài lại editable bằng pip chưa thành công do môi trường không import được `setuptools.build_meta`; cần dựng lại môi trường sạch trước khi kiểm chứng đóng gói/phân phối.
