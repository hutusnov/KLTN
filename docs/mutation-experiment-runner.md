# Job 4.4 — Mutation injector và experiment runner

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Ngày thực hiện: 20–23/10/2026. Sprint tuần 7–8. Phạm vi: tự động điều phối baseline, mutation policy, phép đo NetPolGuard, khôi phục và lưu bằng chứng có thể tái lập.

## Yêu cầu và vị trí trong nghiên cứu

### Đối chiếu yêu cầu mục 4.4 ngày 16/11/2026

Pipeline đã được hiện thực và kiểm chứng end-to-end trên TeaStore và Online Boutique: kiểm tra baseline, áp mutation có guard, chạy bộ đo, đối chiếu, khôi phục có phép đo xác nhận và lưu raw riêng với summary. Mỗi ứng dụng đã chạy ba ca tích hợp (thiếu quyền, thừa quyền, tương đương); các hồ sơ và audit lịch sử được dẫn ở phần kết quả. Do đó, phần xây dựng injector/runner của mục 4.4 có bằng chứng hoàn thành trong phạm vi hai ứng dụng này.

Giới hạn nghiệm thu không thay đổi: chưa có lượt Train Ticket đầy đủ; nhãn ứng dụng chưa được review độc lập; kết quả diagnostic không phải accuracy chính thức. Điều kiện hoàn thành cả sprint trên ba ứng dụng vẫn phụ thuộc mục 4.3. Tài liệu này phân biệt phiên bản runner trong source snapshot của từng lượt với phần mở rộng local sau sprint, tránh suy rằng mọi tính năng mới đều có trong bản GitHub đã công bố.

Mục 4.4 yêu cầu tự động áp mutation, reset baseline, chạy NetPolGuard và thu output/metric. Raw evidence phải tách khỏi summary. Thành công của `kubectl apply` không được dùng làm tiêu chí kết luận mutation có tác động hay baseline đã khôi phục.

Runner sử dụng bundle của [Job 4.3](benchmark-applications.md) và tái sử dụng injector có guard, vocabulary phân loại cùng hàm scoring của [Job 3.3](mutation-operators.md) và [Job 3.4](ground-truth-cases.md). Nó bổ sung lifecycle thực nghiệm; không thay thế TAM/OAM, comparator hay CLI điều phối chính.

## Tổng hợp kiến thức và cơ sở phương pháp

Một ca thực nghiệm gồm bốn trạng thái cần phân biệt: baseline dự kiến, baseline đã quan sát, mutant đã được CNI hiện thực và baseline đã khôi phục. Nếu không kiểm tra trạng thái cuối, ca kế tiếp có thể thừa hưởng policy sai hoặc rollout chưa ổn định, làm mất tính độc lập giữa các ca.

Mutation đơn trường có thể tác động nhiều relation. Nhãn phải được viết trước khi đo và gắn với hash baseline/TAM; không sửa nhãn theo kết quả detector để làm tăng độ chính xác. Các case ứng dụng hiện có trạng thái `review=pending`, nên chỉ xuất metric diagnostic, `mainEvaluationEligible=false`.

Thời gian thực nghiệm bao gồm điều phối Kubernetes, tạo/xóa probe Pod, đợi readiness/revision, đo socket, control và truy vấn Hubble. Không được gọi toàn bộ thời gian này là latency ứng dụng. Cấu hình CPU của probe cũng ảnh hưởng chi phí điều phối; các lượt dùng cấu hình tài nguyên khác nhau không phải phép so sánh hiệu năng có kiểm soát.

## Nội dung đã thực hiện

| Thành phần | Hiện thực |
|---|---|
| Lifecycle, recorder và guard | [`src/netpolguard/experiments/runner.py`](../src/netpolguard/experiments/runner.py) |
| Lệnh thực nghiệm | [`scripts/run_s4_experiment.py`](../scripts/run_s4_experiment.py) |
| Phép chỉnh sửa có guard | [`mutations/corpus.py`](../src/netpolguard/mutations/corpus.py), hàm `apply_mutation` |
| Bộ đo chính | [`runtime/runner.py`](../src/netpolguard/runtime/runner.py), hàm `run`; backend dedicated probe/revision/control giữ nguyên |
| Đối chiếu và metric | [`diff/comparison.py`](../src/netpolguard/diff/comparison.py), [`mutations/scoring.py`](../src/netpolguard/mutations/scoring.py) |
| Unit test và fault injection trong test | [`tests/test_experiments.py`](../tests/test_experiments.py) |
| Kiểm chứng tĩnh và tái sinh | [`scripts/verify_s4.py`](../scripts/verify_s4.py) |

Luồng thực hiện (bước kiểm tra `runtime.preflight.assess` là phần mở rộng local ngày 14/11; các lượt tháng 10 dùng kiểm tra tài nguyên và readiness của phiên bản đã đóng băng trong `source/`):

1. Kiểm tra hash bundle, schema TAM, namespace và phạm vi tài nguyên. Biên dịch mutant trong bộ nhớ bằng resource/path/old-value guard; không đổi TAM.
2. Tạo output mới, đóng băng input và source code, lưu cấu hình seed/thứ tự ca. Dùng `runtime.preflight.assess` kiểm tra phiên bản cụm, Node Ready và DaemonSet Cilium đã hội tụ trước khi tạo namespace; sau đó kiểm tra memory request và Pod capacity. Kết quả thu thập thành công được lưu tại `preflight-infrastructure.json`; lỗi truy vấn được ghi trong raw command và làm lượt chạy bị chặn. Kiểm tra hạ tầng không thay thế phép đo enforcement.
3. Tạo namespace mới có run ID; lưu UID. API dry-run manifest rồi triển khai app, baseline và control policy. Đợi rollout và lưu inventory thực.
4. Đo baseline ba lần. Chỉ tiếp tục mutation khi mỗi lần có OAM hợp lệ, đủ relation, khớp TAM và lifecycle probe hoàn tất.
5. Trước từng ca, đo baseline lại; đối chiếu live policy với snapshot dự kiến, API dry-run mutant, áp thay đổi và readback policy.
6. Gọi bộ đo NetPolGuard; backend đợi policy revision và endpoint realization, chứng thực listener/network, đo socket và tạo OAM. Comparator/scoring chạy sau phép đo, không nhận expected mutation label làm đầu vào quyết định kết nối.
7. Trong `finally`, khôi phục baseline có guard rồi đo OAM lại. Restore manifest thành công nhưng OAM không khớp vẫn là lỗi; không chạy tiếp trên baseline chưa đạt.
8. Thu trạng thái cuối, xóa namespace chỉ khi UID/run ID vẫn đúng, xác nhận đã xóa, ghi summary và hash artifact. Cleanup lỗi làm cả lượt thất bại.

### Guard và phạm vi injector

Bundle hiện cho phép tài nguyên namespaced thông thường của ứng dụng, từ chối tài nguyên cluster-scoped và namespace ngoài `kltn-s4-*`. Injector chỉ được thay đổi NetworkPolicy ứng dụng. Policy có tiền tố `npg-` phục vụ control bị loại khỏi mutation. Nếu có policy lạ hoặc nội dung live bị bên ngoài sửa, runner dừng thay vì ghi đè.

Sau timeout khi tạo namespace, runner kiểm tra lại marker riêng để phân biệt namespace đã tạo thành công với trạng thái chưa rõ. Nếu không xác minh được, không ghi cleanup thành công. Kết quả được giữ dù probe, apply hoặc restore lỗi.

Ba case cho mỗi bundle là peer mismatch gây under-permission, thêm outsider peer gây over-permission và lặp peer tương đương về ngữ nghĩa. Đây là tập ca tích hợp runner, không thay thế toàn bộ corpus 25 ca Sprint 3. Backend hiện chỉ hỗ trợ policy peer `podSelector` cùng namespace, cổng số; ca namespaceSelector, ipBlock, named port, mutation inventory và invalid-API không được giả vờ chạy thành công qua runner này.

### Hợp đồng tích hợp

Runner gọi `netpolguard.runtime.runner.run` với TAM gốc và cấu hình controls. OAM dùng `netpolguard/v1alpha1`, digest TAM gốc và strategy `full-matrix`. Báo cáo được replay bằng comparator để kiểm tra nhất quán. Thiếu dữ liệu, relation `untested`/`inconclusive`, khác biệt digest hoặc cleanup probe lỗi đều không đủ điều kiện công nhận baseline.

Tích hợp CLI/Planner/runtime đã có trên `main`, theo [hồ sơ tích hợp](runtime-planner-integration.md) cập nhật ngày 15/11. Các lượt Sprint 4 trong tài liệu này dùng full-matrix. Thực nghiệm change-aware giai đoạn sau được trình bày riêng tại [đánh giá trên hai ứng dụng](detection-accuracy-two-apps.md): bằng chứng mới còn ở local, gồm `results/s6-teastore-change-aware-20261112-02` và `results/s6-online-boutique-change-aware-20261112-01`. Trong tập ba ca tích hợp mỗi ứng dụng, Planner chọn toàn bộ relation nên mức giảm số probe là 0%; chưa có cơ sở kết luận lợi ích hiệu năng. Không tái sử dụng baseline để tự đổi relation chưa đo thành pass.

Với ba case hiện có của mỗi ứng dụng, Planner tĩnh mở phạm vi tới toàn namespace và chọn toàn bộ relation TAM. Đây là kiểm tra tương thích và tính bảo thủ của lựa chọn, không có bằng chứng giảm số probe từ tập ca này.

Adapter của runner có cấu hình riêng cho CPU limit của Pod probe: 100m, 500m hoặc 1000m, mặc định 1000m cho lượt mới. Request 5m và memory 16/64Mi giữ theo backend. Manifest probe thực gửi vào API được ghi nguyên dạng trong raw command. Tài nguyên, namespace, labels, owner, readiness gate và image có thể kiểm tra lại; adapter chỉ thay CPU limit, không thay danh tính mạng hay semantics control.

### Cấu trúc bằng chứng

```text
results/<run>/
  configuration.json           # context, seed, attempts, thứ tự ca, hash TAM
  probe-resources.json         # cấu hình tài nguyên probe của lượt mới
  environment.json            # Python và phiên bản thư viện
  inputs/                     # bundle đóng băng
  source/                     # source thực thi đóng băng
  source-hashes.json
  preflight-resources.json
  namespace-ownership.json
  live-inventory.json          # chỉ có nếu triển khai/rollout thành công
  raw/commands/               # argv, stdin, stdout, stderr, exit, UTC, duration
  raw/baseline-01/             # tam, oam, report, evidence
  raw/<case>/before.json
  raw/<case>/after.json
  raw/<case>/before/
  raw/<case>/mutant/
  raw/<case>/restored/
  summary/summary.json         # trạng thái, phân loại, metric diagnostic, cleanup
  artifact-hashes.json
```

Lượt bị chặn trước triển khai không có OAM hoặc live inventory; không tạo file giả để lấp khoảng trống. Lượt cũ có thể thiếu file được bổ sung ở phiên bản runner sau; source snapshot trong từng lượt là căn cứ xác định phiên bản thực chạy.

## Cách tái lập

```powershell
.\.venv\Scripts\python.exe scripts/verify_s4.py --output results/s4-verify-new
.\.venv\Scripts\python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/online-boutique/generated --output results/s4-boutique-runner-new --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261020 --probe-cpu-limit 1000m --wait-timeout 420
```

`--case peer-mismatch` chỉ chạy ca được chỉ định; có thể lặp `--case` để chọn nhiều ca. `--baseline-only` chỉ xác nhận baseline. `--attempts` là số socket attempt mỗi cặp Pod trong một lượt đo, còn `--baseline-repeats` là số lượt đo baseline ban đầu. Không gộp hai cấp lặp thành một cỡ mẫu thống kê.

Với TeaStore, chạy toàn bộ ba ca trên profile JVM đã sửa rồi kiểm tra lại hồ sơ sau khi runner kết thúc:

```powershell
.\.venv\Scripts\python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/teastore/generated --output results/s4-teastore-runner-new --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261020 --probe-cpu-limit 1000m --wait-timeout 600
.\.venv\Scripts\python.exe scripts/accept_s4.py --run results/s4-teastore-runner-new --output results/s4-teastore-audit-new
```

Audit kiểm tra hash artifact, TAM bất biến, replay OAM và metric, thứ tự ca và cleanup. `auditPassed` thể hiện hồ sơ nhất quán; cần đọc riêng `runtimeStatus` để biết thực nghiệm đạt, lỗi hay bị chặn. Audit không tạo thêm phép đo socket và không thay thế review độc lập cho nhãn.

Mọi output phải mới. Với các kiểm tra static/diagnostic, lỗi trả nonzero. Runner trả 0 chỉ khi baseline đã qua đủ ba lần, tất cả ca được yêu cầu đạt nhãn dự kiến và cleanup thành công. Lượt không đủ số lần hoặc bị chặn trả nonzero; `mainEvaluationEligible` vẫn false khi chưa review nhãn.

## Kết quả và dẫn chứng

Kết quả runtime mới, số lần đo, raw path và trạng thái cuối được tổng hợp tại [Sprint 4](sprint-4/README.md). Các kiểm tra unit bao gồm guard hash/old value, immutable baseline, targetPort, ownership namespace, policy ngoại lai, timeout giữ partial stdout, output không ghi đè, rollback khi phép đo mutant lỗi, cleanup chưa xác định và OAM thiếu mẫu không pass.

Thực nghiệm Train Ticket [`s4-train-ticket-20261020-01`](../results/s4-train-ticket-20261020-01/summary/summary.json) chứng minh nhánh chặn tài nguyên hoạt động trên trạng thái cụm thật; nó **không** chứng minh phép đo kết nối hoặc mutation trên Train Ticket.

[Online Boutique lần 03](../results/s4-online-boutique-20261020-03/summary/summary.json) đã chạy đủ ba mutation: một ca phát hiện under-permission, một ca phát hiện over-permission và một ca tương đương không báo drift. Cả ba lần khôi phục đều trở về 27/27 match. [Audit ngày 23/10](../results/s4-boutique-acceptance-20261023-01/acceptance.json) kiểm tra lại hash, replay OAM và metric, tổng 12 lượt đo với 324 main attempts. Đây là end-to-end runtime trên ứng dụng thật, nhưng nhãn vẫn chỉ đủ điều kiện diagnostic.

[TeaStore lần đầu](../results/s4-teastore-20261023-01/summary/summary.json) là bằng chứng thực tế cho cơ chế fail-closed khi workload restart: dù có socket kết nối được, inventory thay đổi khiến baseline bị từ chối và mutation không chạy. Không gộp lượt lỗi này với các lần baseline của profile đã sửa.

[TeaStore lần 03](../results/s4-teastore-20261023-03/summary/summary.json) chạy đầy đủ ngày 23/10 với 12 lượt đo, 252 main attempts và 1.260 control. `peer-mismatch` tạo đúng một under-permission tại r010; `extra-peer` tạo đúng một over-permission tại r015; `equivalent-peer` giữ 21/21 match. Ba lần khôi phục đều về 21/21 match, không có inconclusive/untested và cleanup thành công. [Audit](../results/s4-teastore-mutation-acceptance-20261023-01/acceptance.json) xác nhận hash, replay và lifecycle. Đây là bằng chứng tích hợp runner trên ứng dụng thứ hai, không mở rộng kết luận sang Train Ticket hoặc độ chính xác chính thức của RQ1.

## Giới hạn và công việc còn lại

Bổ sung ngày 27/10: [gói review độc lập](sprint-4/ra-soat-tam-va-nhan.md) tách patch/snapshot khỏi nhãn ứng viên và đầu ra detector. Có 9 ca ứng dụng để rà soát; tất cả vẫn pending. Hồ sơ kiểm tra tại thời điểm đó ghi 150 test và 62 kiểm tra tĩnh; API lab không kết nối được trong lần kiểm tra ngày 27/10. Đây là giới hạn của lần kiểm tra lịch sử, không mô tả trạng thái lab ở mọi thời điểm sau đó.

Ngày 16/11, kiểm tra lại workspace đạt 210 unit test và hợp đồng Planner trên 23 ca hợp lệ của corpus Sprint 3 (`results/s3-review-20261116-01`, local). Số test này thuộc workspace có phần mở rộng local, không được gán cho bản `main` chỉ cập nhật tài liệu; không có phép đo runtime mới trong lần rà soát bốn mục.

- Cần testbed đủ tài nguyên để chạy Train Ticket đầy đủ và xác nhận baseline trước mutation.
- Chưa có review độc lập cho TAM/nhãn ứng dụng; metric hiện là kiểm tra diagnostic, không phải kết quả độ chính xác chính thức của luận văn.
- Bằng chứng Sprint 4 chỉ xét full-matrix. Kết quả change-aware ở giai đoạn sau có phạm vi và hồ sơ riêng như phần hợp đồng tích hợp; không phải phép so sánh hiệu năng ghép cặp/ngẫu nhiên và không mở rộng hỗ trợ backend sang toàn bộ taxonomy.
- Chưa thu CPU/RAM sử dụng qua Metrics API; cụm local chưa cung cấp API này. Inventory/resource request và wall-clock không phải CPU profiling.
- Guard kiểm tra trạng thái trước và sau thao tác nhưng không phải distributed transaction chống một controller bên ngoài cùng lúc sửa policy. Cần dùng namespace/testbed thực nghiệm độc quyền.
- Không bắt được mọi tình huống tiến trình bị kill cưỡng bức hay máy mất điện. Khi đó raw còn lại và ownership marker phục vụ điều tra; không tự công nhận cleanup hay baseline.

## Tài liệu tham khảo

- [Thiết kế nghiên cứu hiện hành](../research-design/research-design-details-2026-09-28.md).
- [Runtime controls và điều kiện phép đo](runtime-controls.md).
- [Taxonomy/operator](mutation-operators.md), [ground truth và metric](ground-truth-cases.md).
- [TAM v1alpha1](tam-v1alpha1.md), [OAM v1alpha1](oam-v1alpha1.md), [Probe Planner](probe-planner.md).
