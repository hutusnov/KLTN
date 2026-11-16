# Job 4.3 — Chuẩn bị ứng dụng benchmark và baseline kết nối

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Ngày thực hiện: 20–23/10/2026. Sprint tuần 7–8. Phạm vi: TeaStore, Online Boutique và Train Ticket theo sheet của sprint; đây là phạm vi hiện hành, khác danh sách ứng dụng trong một số bản đề cương trước đó.

## Yêu cầu và vị trí trong nghiên cứu

### Đối chiếu yêu cầu mục 4.3 ngày 16/11/2026

| Điều kiện nghiệm thu | TeaStore | Online Boutique | Train Ticket |
|---|---|---|---|
| Khóa source/image, inventory và connectivity | Có bundle | Có bundle | Có bundle |
| TAM và baseline policy | 21 relation | 27 relation | 216 relation |
| Ba phép đo baseline đủ relation, OAM khớp TAM | Đạt trong hồ sơ 23/10 | Đạt trong hồ sơ 20/10 | Chưa đo đạt |
| Chấp nhận baseline runtime | Có, trong phạm vi TCP/Pod IP | Có, trong phạm vi TCP/Pod IP | Bị chặn tài nguyên |

Mục 4.3 **chưa hoàn tất cho cả ba ứng dụng**; trạng thái phù hợp là `In progress`. Hai baseline được xác nhận không được dùng thay cho baseline Train Ticket. Việc khóa phiên bản và kiểm tra cấu trúc bundle cũng không chứng minh ứng dụng đã chạy thành công.

Kiểm tra tài nguyên chỉ đọc ngày 15/11 trên lab local ghi nhận 7.590,1875 MiB allocatable, 2.050 MiB đã được request và nhu cầu bổ sung 8.712 MiB gồm ứng dụng, probe và headroom. Tổng Pod dự kiến là 145, vượt capacity 110. Hồ sơ: `results/train-ticket-capacity-20261115-01/capacity.json` (local, chưa xuất bản). Đây là trạng thái cụm mới, khác hồ sơ 20/10 bên dưới; không phải thực nghiệm kết nối mới và không sửa số liệu lịch sử. Cần testbed đủ tài nguyên, sau đó triển khai đầy đủ và đo baseline ba lần trước khi nghiệm thu.

Mục 4.3 yêu cầu cố định phiên bản ứng dụng, lập inventory Service/Pod/container/connectivity, xây TAM và baseline NetworkPolicy. Một manifest triển khai thành công chưa đủ chứng minh baseline đúng. Điều kiện xác nhận bằng phép đo là OAM hợp lệ, bao phủ toàn bộ quan hệ khai báo và khớp TAM; lỗi readiness, listener, policy revision hoặc thiếu mẫu không được coi là pass.

Ứng dụng benchmark tạo môi trường có kiến trúc và listener thực để kiểm tra detector. Nó khác micro-fixture của [Job 3.4](ground-truth-cases.md): micro-fixture giúp cô lập ngữ nghĩa mutation, còn ứng dụng bổ sung vấn đề ánh xạ Service, trạng thái workload, thời gian khởi động và khả năng tái lập image.

## Tổng hợp kiến thức và cơ sở phương pháp

### Phân biệt ý định, cấu hình và quan sát

TAM biểu diễn quan hệ mong muốn giữa danh tính workload, đích, cổng Pod và giao thức. Service có thể công bố cổng khác cổng container: Online Boutique dùng Service frontend:80 và emailservice:5000, nhưng cả hai chuyển đến cổng Pod 8080. Dùng trực tiếp cổng Service để probe Pod IP sẽ tạo phép đo sai. Việc ánh xạ được kiểm tra bằng [`test_experiments.py`](../tests/test_experiments.py).

Quan hệ allow được chuẩn bị từ địa chỉ dependency trong cấu hình và tham chiếu trong source đã khóa commit. Mỗi quan hệ giữ file, trường cấu hình hoặc dòng mã dẫn chứng trong `connectivity.json`. Đây là **ứng viên ý định từ phân tích tĩnh**, chưa chứng minh bao phủ mọi nhánh nghiệp vụ và chưa thay thế review độc lập. Quan hệ không khai báo trong TAM không bị suy thành deny.

Quan hệ deny được khai báo riêng: một workload `npg-outsider`, không thuộc danh tính ứng dụng, không được truy cập các listener Service trong phạm vi. Đây là yêu cầu bảo vệ do thiết kế benchmark đặt ra, không phải suy luận từ một lần timeout.

OAM được tạo bằng probe độc lập, không yêu cầu curl/netcat/Python trong container ứng dụng. Probe giữ namespace, label, node và danh tính Cilium tương ứng nguồn. Phép đo đi thẳng tới Pod IP; vì vậy kết quả không tự chứng minh DNS, Service VIP, HTTP/gRPC nghiệp vụ, xác thực hay tính đúng đắn của dữ liệu ứng dụng.

### Cố định phiên bản

| Ứng dụng | Nguồn manifest | Commit | Deployment ứng dụng | Quan hệ allow / deny |
|---|---|---|---:|---:|
| TeaStore | v1.4.2, `teastore-clusterip.yaml` | `14648b79406db9be0cbbbc1620dd6a688b74109c` | 7 | 14 / 7 |
| Online Boutique | v0.10.7, manifest release | `5b608cb1dfe317d05e4f1bb8c99b7618452fde87` | 12 | 16 / 11 |
| Train Ticket | v0.2.1, ba manifest quickstart-k8s | `350f62000e6658e0e543730580c599d8558253e7` | 68 | 148 / 68 |

Mỗi ứng dụng thêm ba Deployment phục vụ phép đo: witness, outsider và sentinel. Các con số Deployment ứng dụng trong bảng không tính ba thành phần này, không tính Pod probe tạm thời và không đồng nghĩa số Pod đã quan sát được.

`source-lock.json` lưu URL nguồn, commit và SHA-256 từng file; `image-lock.json` lưu image digest. TeaStore dùng image tag 1.4.2 thay vì tag ngầm định. Train Ticket giữ image ứng dụng 0.2.0 theo manifest upstream v0.2.1; Mongo được chốt 4.0.28 và RabbitMQ 3.8.34 thay cho tag trôi nổi. Đây là profile lịch sử có ghi rõ lựa chọn, không phải tuyên bố dùng phiên bản mới nhất. Image digest không chứng minh image được build tái lập từ commit source đã chọn.

Online Boutique tái sử dụng digest lock đã lưu ngày 22/09/2026; source manifest được tải lại từ commit chính thức. Cần phân biệt ngày lấy lock với ngày thực nghiệm mới. Không dùng kết quả chạy cũ để công nhận baseline mới.

## Nội dung đã thực hiện

Ba bundle nằm trong [`benchmarks/applications`](../benchmarks/applications/README.md), gồm:

| File | Nội dung và vai trò |
|---|---|
| `upstream/`, `source-lock.json`, `image-lock.json` | Nguồn chính thức, giấy phép, provenance và phiên bản bất biến |
| `generated/app.json` | Manifest triển khai ứng dụng cùng thành phần hỗ trợ |
| `generated/inventory.json` | Deployment, selector, container, image, port, env, tài nguyên và Service |
| `generated/connectivity.json` | Dependency ứng viên, dẫn chứng và tham chiếu chưa giải quyết |
| `generated/tam.json` | TAM `netpolguard/v1alpha1`, chỉ chứa quan hệ khai báo |
| `generated/baseline.json` | Baseline policy của ứng dụng |
| `generated/control-policies.json`, `controls.json` | Policy và cấu hình control độc lập với mutant |
| `generated/cases.json` | Ba ca thử runner có guard, hash và expected drift |
| `generated/profile.json`, `bundle-hashes.json` | Phạm vi, các điều chỉnh triển khai và hash bundle |

[`build_s4_profiles.py`](../scripts/build_s4_profiles.py) sinh bundle từ source/image đã khóa. Tất cả workload dùng một replica. Service NodePort/LoadBalancer được chuyển thành ClusterIP để không phụ thuộc cổng host hay cloud load balancer. Profile TeaStore sau sửa lỗi dùng `CATALINA_OPTS=-Xms64m -Xmx256m`, memory request/limit 256/768Mi cho sáu service Java; DB giữ 128/512Mi. Không dùng `JAVA_OPTS` để đặt heap vì startup script của image ghi đè biến này. Deployment thiếu readiness được bổ sung kiểm tra TCP; TCP ready không đồng nghĩa giao dịch nghiệp vụ đã thành công.

Init container kiểm tra frontend của Online Boutique được loại khỏi profile vì backend hiện tại từ chối nguồn có init container. Runner đợi rollout của toàn bộ Deployment trước phép đo; phần loadgenerator vẫn là image ứng dụng gốc. Thay đổi này được ghi trong profile, không áp dụng ngầm lên bản upstream đã lưu.

### Thiết kế baseline và control

Baseline là **ingress-only, cho phép các danh tính nội bộ ứng dụng tới các cổng Service khai báo**, đồng thời chặn outsider ở các cổng này. Đây là baseline rộng để kiểm chứng đường đo; chưa phải policy nghiệp vụ tối thiểu quyền cho từng cặp dependency. Egress và DNS không bị hạn chế bởi bundle này.

Witness được cấp quyền riêng tới listener ứng dụng. Sentinel có cổng TCP 8090 được phép và 8091 bị chặn. Policy của witness/sentinel không thuộc tập mutation; do đó mutant có thể chặn nguồn nghiệp vụ mà vẫn chứng minh listener hoạt động. Tính cộng gộp của NetworkPolicy được xét trên cả policy ứng dụng lẫn policy control.

Inventory manifest chỉ mô tả template. Inventory thực được lưu trong `live-inventory.json` của mỗi lượt triển khai, gồm UID/IP, trạng thái Pod, imageID, Service, Deployment và EndpointSlice; bằng chứng probe bổ sung danh tính và revision Cilium trước/sau.

## Cách tái lập

Chạy từ thư mục gốc KLTN. Mọi thư mục `results/...` bên dưới phải là tên mới:

```powershell
.\.venv\Scripts\python.exe scripts/verify_s4.py --output results/s4-verification-new
.\.venv\Scripts\python.exe scripts/build_s4_profiles.py --output results/s4-profile-regeneration-new
.\.venv\Scripts\python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/online-boutique/generated --output results/s4-boutique-baseline-new --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-only --baseline-repeats 3 --attempts 1 --wait-timeout 420
```

Thay tên bundle thành `teastore` hoặc `train-ticket` để kiểm tra ứng dụng tương ứng. Runner chỉ tạo namespace riêng `kltn-s4-<application>`, từ chối namespace đã tồn tại và kiểm tra ownership trước thay đổi/cleanup. Chạy lần lượt các ứng dụng: barrier hiện xét policy và namespace trên toàn cụm, nên thay đổi môi trường trong khi đo có thể làm mất tính ổn định.

Mỗi lần probe có control trước/sau và kiểm tra revision. Ba lần baseline trong runner là ba lần đo độc lập về Pod probe và snapshot, **không phải ba lần cài lại ứng dụng hay ba cụm độc lập**. `baselineAccepted` là cổng kiểm chứng runtime của profile, không đồng nghĩa TAM đã được hội đồng hoặc người review độc lập phê duyệt.

## Kết quả và dẫn chứng

Kết quả mới và trạng thái từng ứng dụng được cập nhật tại [báo cáo Sprint 4](sprint-4/README.md). Không lấy kết quả kiểm tra tĩnh thay cho thực nghiệm.

- [Online Boutique](../results/s4-online-boutique-20261020-03/summary/summary.json): ba baseline 27/27 match; ba mutation và các bước khôi phục đều đạt. [Audit ngày 23/10](../results/s4-boutique-acceptance-20261023-01/acceptance.json) đã kiểm tra hash/replay hồ sơ ngày 20/10.
- [TeaStore — kiểm tra heap thực](../results/s4-teastore-jvm-diagnostic-20261023-01/verification.json): cả sáu JVM đúng giới hạn 256MiB sau điều chỉnh profile. Lượt lỗi trước đó được giữ tại [`s4-teastore-20261023-01`](../results/s4-teastore-20261023-01/summary/summary.json), không được tính là baseline đạt.
- [TeaStore — baseline sau sửa](../results/s4-teastore-20261023-02/summary/summary.json): ba lần đều 21/21 match, tổng 63 main attempts và 315 control; cleanup thành công. [Audit](../results/s4-teastore-acceptance-20261023-01/acceptance.json) kiểm tra hash và replay. Đây là lượt baseline-only lịch sử.
- [TeaStore — mutation đầy đủ](../results/s4-teastore-20261023-03/summary/summary.json): ba baseline ban đầu và ba ca tích hợp under-permission, over-permission, tương đương đều đạt; mỗi lần restore trở về 21/21 match. Tổng 12 lượt đo, 252 main attempts, 1.260 control, cleanup thành công. [Audit riêng](../results/s4-teastore-mutation-acceptance-20261023-01/acceptance.json) kiểm tra hash, OAM và metric. Nhãn vẫn chỉ dùng cho diagnostic trước review độc lập.
- [Kiểm chứng bản cuối](../results/s4-verification-20261023-02/verification.json): 62 kiểm tra và 147 unit test đạt; [kiểm tra tương thích](../results/s4-compatibility-20261023-01/verification.json) gồm 147 test hồi quy và 6 test Planner/runtime trên overlay riêng.

- [`s4-verification-20261020-01/verification.json`](../results/s4-verification-20261020-01/verification.json): 53 kiểm tra tĩnh/tái sinh/reference-model đạt ở phiên bản ghi trong `code-hashes.json`; log unit test của lần này ghi 143 test.
- [`s4-compatibility-20261020-01/verification.json`](../results/s4-compatibility-20261020-01/verification.json): overlay mã nhánh runtime-orchestration, 145 test hồi quy và 6 test Planner/runtime đạt. Đây là unit test, không phải merge nhánh hoặc thực nghiệm runtime mới.
- [`s4-train-ticket-20261020-01/preflight-resources.json`](../results/s4-train-ticket-20261020-01/preflight-resources.json): cần thêm 8.680 MiB kể cả probe/headroom, trong khi cụm có 7.590,18 MiB allocatable và đã request 2.050 MiB. Tổng Pod dự kiến 143 vượt capacity 110. Lượt chạy dừng trước triển khai, `baselineAccepted=false`.

## Giới hạn và công việc còn lại

Bổ sung ngày 27/10: đã tạo [hồ sơ rà soát TAM và nhãn cho cả ba ứng dụng](sprint-4/ra-soat-tam-va-nhan.md), kèm source/config, hash và hai bộ biểu mẫu trống. Chưa có reviewer hoàn tất; việc chuẩn bị hồ sơ không đổi trạng thái baseline hoặc điều kiện đánh giá chính thức.

1. Train Ticket chưa có baseline runtime đạt trên lab hiện tại. Cần testbed đủ RAM và Pod capacity; không giảm còn vài service rồi báo là đã xác nhận toàn bộ ứng dụng.
2. Source/config extraction chưa bao phủ dependency dựng động. Hai tham chiếu Mongo dạng `${mongohost:...}` của Train Ticket được giải theo giá trị mặc định vì manifest cố định không có override; dẫn chứng giữ cả biểu thức gốc và lý do giải giá trị. Online Boutique có địa chỉ shopping assistant không có workload trong release được chọn, được giữ ở `unresolved` trong `connectivity.json`, không tự gán deny.
3. Baseline rộng nội bộ phù hợp kiểm tra runner nhưng chưa đủ cho đánh giá least privilege. Cần review TAM, bổ sung dependency/negative intent theo threat model và xây policy chặt hơn trước đánh giá chính thức.
4. TCP tới Pod IP không thay thế smoke test giao dịch nghiệp vụ, UDP, DNS/Service routing, TLS hay service mesh. Quan hệ self-workload, nếu có, được đo giữa Pod probe riêng và Pod đích, không phải loopback trong cùng Pod.
5. Cluster local một node phục vụ tích hợp. Chưa có kết quả trên testbed NC Cloud của mục 4.2, chưa có phép so sánh hiệu năng giữa ứng dụng và chưa có kết luận về độ chính xác từ tập case đã review độc lập.

## Tài liệu tham khảo

- [TeaStore v1.4.2 — source cố định](https://github.com/DescartesResearch/TeaStore/tree/14648b79406db9be0cbbbc1620dd6a688b74109c).
- [Online Boutique v0.10.7 — manifest release](https://github.com/GoogleCloudPlatform/microservices-demo/blob/5b608cb1dfe317d05e4f1bb8c99b7618452fde87/release/kubernetes-manifests.yaml).
- [Train Ticket v0.2.1 — quickstart Kubernetes](https://github.com/FudanSELab/train-ticket/tree/350f62000e6658e0e543730580c599d8558253e7/deployment/kubernetes-manifests/quickstart-k8s).
- [Hợp đồng TAM](tam-v1alpha1.md), [hợp đồng OAM](oam-v1alpha1.md), [runtime controls](runtime-controls.md).
