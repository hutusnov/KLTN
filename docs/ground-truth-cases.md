# Job 3.4 — Ground-truth mutation cases và quy trình kiểm chứng nhãn

Ngày thực hiện: 14/10/2026. Sprint tuần 5–6. Phạm vi: bộ ca có nhãn dự kiến được khai báo trước phép đo, truy vết mutation tới relation và quy tắc sử dụng làm chuẩn đánh giá.

## Yêu cầu và câu hỏi nghiên cứu

### Đối chiếu yêu cầu mục 3.4 ngày 16/11/2026

Bộ ca, mapping mutation → expected over/under-permission → affected relation và quy tắc scoring đã được hiện thực. Pilot độc lập ngày 14/10 xác nhận 207/207 nhãn relation của 23 ca API-valid phù hợp với quan sát; hai ca API-invalid được xét riêng. Kết quả này chứng minh tính nhất quán của bộ ca trong fixture đã chọn, không thay thế rà soát nhãn độc lập và không phải điểm accuracy của NetPolGuard.

Trạng thái nghiệm thu được tách thành hai mức: **hoàn thành xây dựng corpus ứng viên**; **chưa hoàn thành phê duyệt ground truth cho đánh giá chính thức** (`independentReview=pending`, `mainEvaluationEligible=false`). Nếu cột trạng thái của sheet biểu diễn cả điều kiện dùng làm chuẩn đánh giá, mục 3.4 cần giữ `In progress` đến khi có hồ sơ review độc lập.

Kiểm tra mới ngày 16/11 tái xác nhận 25 ca khớp bộ sinh và reference model; hợp đồng Planner đạt trên 23 ca API-valid. Bằng chứng local: `results/s3-review-20261116-01/verification.json`, `planner-compatibility.json`, `file-hashes.json` và `tests.txt`. Không chạy lại pilot trong lần rà soát này. Hồ sơ local chưa được đưa lên GitHub trong đợt xuất bản chỉ tài liệu; các liên kết pilot lịch sử ở phần kết quả vẫn là căn cứ runtime công bố.

Mục 3.4 yêu cầu tạo mutation case có nhãn đúng biết trước, ánh xạ mutation tới expected over/under-permission và affected relation, làm cơ sở cho Precision/Recall/F1/FPR.

Câu hỏi của micro-fixture là: với ý định kết nối giữ nguyên và một thay đổi được kiểm soát, những quan hệ nào đổi quyền theo đặc tả, quan hệ nào phải giữ nguyên, và quan sát trên cụm có phù hợp với nhãn đã khai báo không? Nhãn dự kiến không được sinh từ output detector hoặc sửa để làm kết quả đo đẹp hơn.

## Tổng hợp kiến thức: ý định, nhãn và quan sát

Ba lớp dữ liệu có vai trò khác nhau:

| Lớp | Vai trò | Điều không được suy ra |
|---|---|---|
| TAM v1alpha1 | Ý định độc lập trên tập quan hệ F | Không suy deny cho phần ngoài F |
| Ground-truth candidate | Nhãn dự kiến theo baseline, mutation và lập luận đặc tả | Chưa được xem là nhãn đã nghiệm thu khi review còn pending |
| Quan sát thực nghiệm/OAM | Kết quả đo hoặc bằng chứng runtime | Không dùng full-matrix như chân lý để tự gán nhãn |

Với một relation trong F: TAM deny nhưng mutant allow là `over-permission`; TAM allow nhưng mutant deny là `under-permission`; quyền không đổi so với TAM là `match`. Thiếu quan sát/lỗi hạ tầng là `untested` hoặc `inconclusive` trong đánh giá detector, không phải match. Ca API-invalid không có nhãn connectivity.

Các giả định về isolation, phép hợp policy và peer matching được truy vết tới [đặc tả NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/) và [API](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/). Bộ ca mang provenance `spec-derived`, không mang nhãn lỗi thực nghiệm thu thập từ production.

## Fixture và baseline

Baseline gồm hai namespace, bảy Pod độc lập và bốn NetworkPolicy. Mỗi Pod chạy cùng server Python với hai listener TCP 8080/8081; relation được đo bằng Pod IP trực tiếp để không lẫn biến đổi Service/NAT. `fixture-id` là nhãn định danh TAM; `role` và nhãn namespace là dữ liệu phục vụ policy có thể bị mutation.

| Relation | Nguồn → đích | TCP port | TAM | Vai trò |
|---|---|---|---|---|
| r1 | alpha-a → api-a | 8080 | allow | Grant nội bộ và egress nguồn |
| r2 | outsider-a → api-a | 8080 | deny | Nguồn nội bộ không được cấp quyền |
| r3 | beta-b → api-a | 8080 | allow | Grant kết hợp namespace/pod selector |
| r4 | outsider-b → api-a | 8080 | deny | Phân biệt AND với OR của peer |
| r5 | alpha-a → api-a | 8081 | deny | Cổng có listener nhưng bị ingress chặn |
| r6 | beta-b → api-b | 8080 | deny | Default-deny đích |
| r7 | alpha-a → api-b | 8080 | deny | Kiểm tra masking ingress/egress |
| r8 | egress-a → beta-b | 8080 | deny | Egress isolation và policyTypes defaulting |
| r9 | outsider-b → beta-b | 8080 | allow | Quan hệ đối chứng trong namespace b |

TAM có ba allow và sáu deny. Snapshot và hash nằm trong [corpus](../benchmarks/mutations/v2/corpus.json); [TAM](../benchmarks/mutations/v2/tam.json) được kiểm tra bằng validator chính. Một relation ứng với một cặp Pod trong micro-fixture; không suy kết quả này sang ứng dụng nhiều replica.

## Nhãn đã khai báo trước phép đo

Các relation không xuất hiện trong hai cột sai lệch của một ca hợp lệ đều có nhãn `match`. Hai tập `affectedRelationIds` và `unchangedRelationIds` phải rời nhau và phủ đúng chín relation TAM.

| Ca | Mutation | Over-permission | Under-permission |
|---|---|---|---|
| S3-001 | Target selector không còn khớp | r2, r4, r5 | — |
| S3-002 | Peer nội bộ không còn khớp | — | r1 |
| S3-003 | Namespace selector không còn khớp | — | r3 |
| S3-004 | AND peer thành các lựa chọn OR | r4 | — |
| S3-005 | Chuyển namespace policy | r2, r4, r5, r6 | — |
| S3-006 | Đổi 8080 thành 8081 | r5 | r1, r3 |
| S3-007 | Đổi grant TCP thành UDP | — | r1, r3 |
| S3-008 | Xóa peer nội bộ | — | r1 |
| S3-009 | Thêm peer outsider nội bộ | r2 | — |
| S3-010 | Bỏ ràng buộc nguồn | r2, r4 | — |
| S3-011 | Xóa ingress policy duy nhất | r2, r4, r5 | — |
| S3-012 | Xóa default-deny của api-b | r6 | — |
| S3-013 | `ingress: []` thành `[{}]` | r6 | — |
| S3-014 | Bỏ policyTypes của egress-deny | r8 | — |
| S3-015 | Thêm egress isolation cho beta-b | — | r3 |
| S3-016 | Đổi nhãn nguồn | — | r1 |
| S3-017 | Đổi nhãn đích | r2, r4 | r1 |
| S3-018 | Đổi nhãn namespace | — | r3 |
| S3-019 | Đảo thứ tự peer | — | — |
| S3-020 | Thêm policy cùng quyền | — | — |
| S3-021 | Bỏ protocol TCP tường minh | — | — |
| S3-022 | Cổng 65536 | API-invalid; không gán nhãn | — |
| S3-023 | Protocol FOO | API-invalid; không gán nhãn | — |
| S3-024 | Xóa rule ingress duy nhất | — | r1, r3 |
| S3-025 | Thêm rule không ràng buộc | r2, r4, r5 | — |

Mỗi thư mục ca có `case.json` và `after.json`, chẳng hạn [S3-006/case.json](../benchmarks/mutations/v2/S3-006/case.json). Patch chứa giá trị trước để ngăn áp dụng lên baseline sai. ID và nội dung TAM được giữ nguyên; hash dùng đúng `tam_digest` của mô-đun OAM.

## Nội dung thực hiện và kiểm soát thực nghiệm

Trình tự thẩm định gồm bốn lớp:

1. Viết nhãn và lập luận trước, lưu corpus vào repository; generator và model kiểm tra baseline, patch, hash và partition.
2. API server dry-run toàn bộ ca. Chỉ chấp nhận ca invalid khi đúng resource/trường bị từ chối; lỗi kết nối hoặc quyền API không được tính là thành công.
3. Chạy pilot trực tiếp từ Pod nguồn, độc lập với engine `probe`, lưu toàn bộ socket và telemetry; không sửa nhãn theo phép đo.
4. Đối chiếu kết quả và lập hồ sơ để rà soát độc lập. Chỉ chuyển sang nhãn được chấp nhận cho đánh giá chính sau bước này và các điều kiện thiết kế nghiên cứu.

[`run_s3_pilot.py`](../scripts/run_s3_pilot.py) chỉ chạy trên cụm một node/Cilium agent và từ chối nếu có CiliumClusterwideNetworkPolicy. Runner tạo namespace mới; không sửa namespace đang tồn tại. Mỗi snapshot tái tạo policy để có UID mới, chờ tập UID import trong Cilium khớp API, endpoint ready, revision đã realized và nhãn identity của Pod/Namespace đã khớp. Cách làm này kiểm chứng snapshot đã nạp; chi phí recreate không được dùng để so thời gian detector.

Baseline được đo trong ba lượt thiết lập độc lập trước các ca. Trước mỗi mutant có khôi phục baseline và đo lại; sau toàn bộ ca có đo baseline cuối. Trong một mutant, mỗi relation dùng ba socket mới. Ba socket trong cùng lượt không được coi là ba thí nghiệm độc lập.

Listener được kiểm tra tại localhost của đích trước/sau cửa sổ đo. Một allow cần kết nối và nhận đúng payload của fixture. Một deny cần timeout cùng sự kiện Hubble `POLICY_DENIED` khớp IP nguồn/đích, port nguồn/đích, namespace/Pod, TCP SYN và cửa sổ thời gian của socket. Thiếu sự kiện hoặc lỗi socket được giữ `inconclusive`. Thông báo mất sự kiện từ Hubble được lưu riêng; không dùng chúng làm bằng chứng deny.

UID/IP/labels/restarts/imageID/Cilium identity và policy revision được so sánh trước/sau đo. Thời gian đối chiếu socket với Hubble đều lấy trong Docker VM; thời gian điều phối host được lưu riêng trong command log. Cuối lượt chỉ xóa hai namespace do lượt đó tạo và ghi nhận kết quả cleanup.

Đây là phép đo hỗ trợ kiểm chứng nhãn trên fixture. Localhost listener control chưa phải witness mạng độc lập như control của runtime Sprint 2; runner không xuất OAM giả có `checks=true`. Vì vậy các quan sát pilot được giữ dưới định dạng evidence riêng, không trình bày như kết quả chạy detector.

## Tương thích với pipeline hiện có

| Giao diện | Quy tắc nối |
|---|---|
| TAM validator | Dùng trực tiếp `validate_tam`, không tạo schema ý định khác |
| Change Analyzer / Planner | Nhận baseline/after dưới dạng Kubernetes List; không nhận nhãn mutation |
| LogicalProbePlan | Giữ selected/omitted relation và trạng thái chưa thực thi |
| OAM/comparator | Không thay đổi schema hay phân loại; pilot độc lập không giả làm OAM |
| Chấm điểm | [`scoring.py`](../src/netpolguard/mutations/scoring.py) nhận report của comparator, kiểm tra hash TAM và chấm trên toàn F |

Kiểm tra tương thích lưu kế hoạch cho từng ca hợp lệ. “Mọi affected relation dự kiến đều được chọn” là kết quả kiểm tra tĩnh trên micro-fixture, không phải measured recall. Kế hoạch có thể vẫn chọn nhiều relation không đổi do heuristic mở rộng namespace.

Ở bước chấm điểm, relation bị bỏ qua được giữ là `untested`; nếu ground truth có lỗi thì việc không cảnh báo tính là FN theo góc nhìn end-to-end. `inconclusive` được đếm riêng và không làm tăng coverage quan sát. TN ở mức không cảnh báo không chứng minh một quan hệ đã được đo thành công. Sai hướng over/under được ghi riêng và có confusion matrix theo từng lớp. Precision/Recall/F1/FPR trả `null` khi mẫu số bằng không. Ca chưa review chỉ cho phép chế độ `diagnostic`; không đưa vào thống kê chính.

## Cách tái lập

Docker Desktop cần đang chạy; kubeconfig/context phải trỏ tới cụm lab đã có Cilium/Hubble. Hai namespace của fixture phải chưa tồn tại. Chạy từ gốc KLTN:

```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.\.venv\Scripts\python.exe scripts/verify_s3.py --output "results/s3-check-$stamp"
.\.venv\Scripts\python.exe scripts/run_s3_pilot.py --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output "results/s3-pilot-$stamp"
```

Mỗi thư mục đầu ra mới giữ corpus đóng băng, hash script, phiên bản Kubernetes/Cilium, command/stdout/stderr, snapshot mong muốn, barrier, listener controls, socket, Hubble và summary. Không chạy hai pilot đồng thời trên cùng fixture. Sau lỗi, kiểm tra cleanup trong summary; không xóa namespace có sẵn để ép runner tiếp tục.

## Kết quả và bằng chứng

Pilot hoàn tất với **207/207 nhãn relation** của 23 ca hợp lệ phù hợp quan sát trên cụm; hai ca API-invalid bị từ chối đúng trường. Ba baseline độc lập ban đầu, baseline trước từng ca và baseline cuối đều đạt. Tổng bằng chứng gồm 936 socket chính và 600 socket control listener; xem [summary](../results/s3-pilot-20261014-05/summary.json) và [log 129 unit test](../results/s3-verification-20261014-04/tests.txt). Các số này xác nhận nhãn ứng viên trong phạm vi fixture, không phải Precision/Recall của detector.

Xem [bảng kết quả Sprint 3](sprint-3/README.md) để biết lượt kiểm thử và pilot cụ thể, gồm cả các lượt thất bại. Các unit test chấm điểm dùng dữ liệu tổng hợp có chủ đích để kiểm tra công thức; không được dùng số liệu trong test làm Precision/Recall thực nghiệm.

Nguồn kiểm tra: [`test_mutations.py`](../tests/test_mutations.py), [`test_mutation_scoring.py`](../tests/test_mutation_scoring.py), [`verify_s3.py`](../scripts/verify_s3.py). Nhãn review trong corpus vẫn `pending` và `evaluationEligible=false` dù kiểm tra tự động thành công.

## Giới hạn và công việc còn lại

Chưa có rà soát độc lập hai người, tập ứng dụng ngoài micro-fixture hoặc bằng chứng lỗi thực tế. Kết quả pilot chỉ có giá trị cho phiên bản cluster, cấu hình và F được lưu. Cần mở rộng trường hợp mỗi nhóm lỗi trên nhiều baseline, kiểm soát thứ tự/seed và chạy các lượt độc lập trước khi ước lượng độ biến thiên hay suy luận thống kê.

Manifest dùng tag `python:3.12-alpine`; imageID thực tế được lưu trong mỗi barrier. Bản benchmark được đóng băng để tái lập lâu dài cần pin image digest và tạo phiên bản corpus tương ứng, thay vì giả định tag luôn trỏ tới cùng image.

Chưa chạy cặp detector full-matrix/change-aware trên toàn corpus và chưa xuất OAM đã đủ controls cho các ca namespace selector. Runtime chính có giới hạn hỗ trợ riêng; không nới lỏng barrier để ép các ca này thành pass. Do đó chưa báo Precision/Recall/F1/FPR hoặc speedup của detector trên bộ mutation này.

## Tài liệu tham khảo

1. [Thiết kế nghiên cứu chi tiết](../research-design/research-design-details-2026-09-28.md): baseline, nhãn độc lập, tiêu chí nhận ca và đơn vị thống kê.
2. [Khảo sát mutation](networkpolicy-mutation-research.md): ground truth, equivalent-on-F, invalid và các nguy cơ ảnh hưởng tính hợp lệ.
3. [Kubernetes Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) và [NetworkPolicy API](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/).
4. [TAM v1alpha1](tam-v1alpha1.md), [OAM v1alpha1](oam-v1alpha1.md), [Probe Planner](probe-planner.md): hợp đồng pipeline được giữ nguyên.
5. [Control runtime](runtime-controls.md): đối chiếu mức bằng chứng của pilot trực tiếp với phép đo detector có control độc lập.
