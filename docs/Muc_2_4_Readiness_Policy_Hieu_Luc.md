> Bản nghiên cứu lịch sử trước tích hợp. Trạng thái hợp nhất và kiểm chứng mới ngày 13/10/2026 xem [hồ sơ Sprint 2](sprint-2/2.4-readiness.md). Các số liệu 23/09 và 02/10 dưới đây giữ nguyên phạm vi lịch sử.

# Readiness và thời điểm policy có hiệu lực — mục 2.4

Báo cáo nghiên cứu, hiện thực và kiểm chứng — Sprint S2.

## Mục lục

- [1. Mục tiêu và phạm vi nghiên cứu](#1-mục-tiêu-và-phạm-vi-nghiên-cứu)
- [2. Đặc tả TAM/OAM và phạm vi tương thích](#2-đặc-tả-tamoam-và-phạm-vi-tương-thích)
- [3. Điều kiện bắt đầu phép đo](#3-điều-kiện-bắt-đầu-phép-đo)
- [4. Timeout, retry và repeated trials](#4-timeout-retry-và-repeated-trials)
- [5. Hiện thực và mã nguồn](#5-hiện-thực-và-mã-nguồn)
- [6. Quy trình thực hiện và cấu hình kiểm thử](#6-quy-trình-thực-hiện-và-cấu-hình-kiểm-thử)
- [7. Kết quả kiểm thử và dữ liệu đầu ra](#7-kết-quả-kiểm-thử-và-dữ-liệu-đầu-ra)
- [8. Ca kiểm thử và đối chiếu yêu cầu Sprint 2.4](#8-ca-kiểm-thử-và-đối-chiếu-yêu-cầu-sprint-24)
- [9. Giới hạn và hướng phát triển](#9-giới-hạn-và-hướng-phát-triển)
- [10. Tài liệu tham khảo và nguồn dữ liệu](#10-tài-liệu-tham-khảo-và-nguồn-dữ-liệu)

## 1. Mục tiêu và phạm vi nghiên cứu

Nghiên cứu điều kiện bắt đầu phép đo kết nối khi workload và chính sách mạng đã sẵn sàng. Hiện thực kết hợp kiểm tra trạng thái workload, revision chính sách tại Cilium, retry có giới hạn và nhiều lần thử trên socket mới.

Kiểm thử ngày **02/10/2026** ghi nhận **84 tests đạt** trong toàn bộ bộ kiểm thử của dự án. Thực nghiệm lưu ngày **23/09/2026** gồm **78 mẫu socket** trên kind/Kubernetes 1.33.0 và Cilium 1.18.3, một node. Mục 7 trình bày dữ liệu và đường dẫn bằng chứng; mục 8 đối chiếu kết quả với yêu cầu kỹ thuật.

Phạm vi giao tiếp được đối chiếu với đặc tả TAM và OAM v1alpha1. Phiên bản thực nghiệm sử dụng định dạng TAM/OAM riêng; việc tích hợp với schema và bộ phân loại v1alpha1 chưa được kiểm chứng end-to-end. Các thiết kế mở rộng và ca kiểm thử chưa thực hiện được ghi riêng tại mục 8.1–9.

## 2. Đặc tả TAM/OAM và phạm vi tương thích

| Nội dung | TAM v1alpha1 | Phiên bản thực nghiệm hiện tại | Yêu cầu tích hợp |
|---|---|---|---|
| Danh tính workload | id, namespace/kind/name, matchLabels | id, namespace, podSelector, endpoints | Giữ ID, resolve đúng controller/Pod; đổi tên field thôi chưa đủ |
| Quan hệ | relations[].id và source/destination/port/protocol | Sinh tập cặp từ endpoints, rồi tra allow | Chỉ lập probe cho relations khai báo |
| Kỳ vọng | expected: allow hoặc deny | allowed/denied suy từ allow | Không suy deny cho quan hệ ngoài relations |
| Quan hệ không khai báo | untested | deny trong tập endpoint đã sinh | Không dùng planner cũ trực tiếp cho TAM v1alpha1 |
| Giao thức | TCP/UDP | TCP/UDP/SCTP trong core | Giữ phạm vi TCP/UDP của đặc tả v1alpha1 |
| Tham chiếu OAM | relation ID phải được giữ | OAM hiện chưa có relation ID | Cần adapter và test round-trip với mục 2.2 |
| Phiên bản | netpolguard/v1alpha1 | Cùng chuỗi version nhưng cấu trúc khác | Version giống nhau không chứng minh tương thích |
| Runtime Python | Đặc tả yêu cầu 3.11+ | Bộ test đã lưu chạy 3.10.11 | Chưa kiểm tra package hợp nhất trên Python 3.11+ |

CLI của phiên bản thực nghiệm sử dụng fixture TAM riêng và từ chối các trường ngoài định dạng hỗ trợ. Tích hợp TAM v1alpha1 yêu cầu thay đổi planner/resolver, bảo toàn expected và tập quan hệ được khai báo.

mục 2.1 chịu trách nhiệm validation offline. mục 2.3/2.4 phải kiểm tra tài nguyên thật, ownership/selector, inventory và trạng thái runtime. mục 2.2 sở hữu schema OAM, phân loại và exit code CI; hai mục này cung cấp dữ liệu đo, không tự định nghĩa lại mục 2.2.
### 2.1. Chuẩn hóa và phân loại theo mục 2.2

| Kết quả của một probe | Quan sát mục 2.2 |
|---|---|
| Đủ số lần thử, mọi checks true, mọi TCP connected / UDP response | allow |
| Đủ số lần thử, mọi checks true, mọi lần TCP timeout | deny theo quy ước đo có điều kiện |
| Thiếu lần thử, checks false, outcome lẫn lộn, refused hoặc error | indeterminate |
| UDP timeout, kể cả có nhiều lần im lặng | indeterminate; hợp đồng hiện chưa có cách kết luận UDP deny |

Mức **probe** và mức **relation** khác nhau: một probe có connected + timeout là indeterminate theo mục 2.2, không tự rút một lần connected thành allow. Nhưng một probe đã có kết luận drift vẫn làm relation drift dù probe khác của relation indeterminate. Không có probe trong plan cho một relation đã khai báo → untested. Quan hệ không khai báo trong TAM nằm ngoài phép thử, không được sinh deny.

| TAM / quan sát | Phân loại chuẩn |
|---|---|
| allow / allow hoặc deny / deny | match |
| deny / allow | over-permission |
| allow / deny | under-permission |

| Exit code | Status | Điều kiện |
|---|---|---|
| 0 | pass | Mọi relation match và đủ phép thử theo plan |
| 1 | drift | Có over/under-permission, vẫn báo thiếu coverage |
| 2 | invalid | Lỗi input/schema/hash/tham chiếu |
| 3 | inconclusive | Chưa có drift nhưng còn untested/inconclusive |

Ưu tiên **invalid → drift → inconclusive → pass**. Coverage chỉ tính relation có mọi probe dự kiến đủ quan sát, không phải độ phủ mọi endpoint thực tế hay recall. Báo cáo offline dùng `validationScope: declared-plan-offline`; producer vẫn phải chứng minh plan đã liệt kê đủ phạm vi endpoint/node muốn đo.

**Khác phiên bản thực nghiệm:** phiên bản thực nghiệm yêu cầu verdict policy-deny để kết luận chặn, trong khi mục 2.2 cho phép TCP timeout có đủ checks. Phiên bản thực nghiệm có thể kết luận mở thừa từ một connected trong các mẫu lẫn lộn; mục 2.2 giữ probe đó indeterminate. Phiên bản thực nghiệm ưu tiên Inconclusive/exit 2 trước drift; nhóm dùng thứ tự và exit code trên. Sự khác biệt về ngữ nghĩa yêu cầu đánh giá lại raw attempts bằng bộ phân loại v1alpha1; đổi tên nhãn hoặc exit code không tạo ra báo cáo tương đương.

## 3. Điều kiện bắt đầu phép đo

**Điều kiện thực thi của bộ thăm dò:** chỉ gọi socket khi workload nguồn/đích, container probe và backend policy đều đạt; không chờ cho kết quả kết nối khớp expected. Dùng TAM làm điều kiện chờ kết nối sẽ che chính lỗi cần phát hiện.

| Lớp | Điều kiện | Không được đánh đồng |
|---|---|---|
| Workload | Pod Running, IP, Ready, không terminating; rollout hoàn tất theo controller | Có Pod Running chưa đủ |
| Probe | Container sẵn sàng nhận exec, IP hợp lệ, danh tính đại diện đã kiểm tra | Probe Pod Ready=False có chủ đích vẫn có thể đo |
| Policy | Đúng nội dung mong muốn tại agent, endpoint thực thi revision tương ứng | kubectl apply thành công không đủ |
| Ổn định | Inventory/policy/identity không đổi trong các lần kiểm tra trước/sau | Barrier không phải khóa nguyên tử cả cụm |

 Workload readiness hiện kiểm tra Pod và rollout Deployment. Kiểm tra rollout riêng StatefulSet/DaemonSet chưa được bổ sung; phạm vi hỗ trợ runtime vì vậy hẹp hơn danh mục workload trong TAM v1alpha1.

### 3.1. Barrier Cilium đã hiện thực

1. Chụp NetworkPolicy và labels namespace, kiểm tra translator hỗ trợ.
2. Tại mỗi agent chứa nguồn/đích: kiểm tra UID **và nội dung** policy với snapshot; policy sửa tại chỗ vẫn giữ UID.
3. Endpoint đúng IP, state ready, audit mode Disabled; realized revision >= repository revision trên cùng agent.
4. Đọc lại repository để phát hiện revision/nội dung đổi trong lúc kiểm tra.
5. So identity nguồn thật với probe; kiểm tra inventory trước đo.
6. Đo rồi kiểm tra lại workload, probe, policy, agent và revision. Thay đổi làm quan sát bị vô hiệu/error trong phiên bản thực nghiệm.

Revision là cục bộ agent, không so số của hai node như đồng hồ toàn cụm. Backend hỗ trợ Cilium 1.18.3, KNP matchLabels, podSelector peer cùng namespace và cổng số. namespaceSelector, matchExpressions, ipBlock, named/range ports, custom Cilium policies bị từ chối. Chưa có backend khác hoặc bằng chứng hội tụ identity xuyên nhiều node.

## 4. Timeout, retry và repeated trials

| Tham số phiên bản thực nghiệm | Giá trị tái lập | Đơn vị/phạm vi |
|---|---|---|
| --wait-timeout | 180 | Giây cho mỗi giai đoạn workload/probe/policy |
| --poll-interval | 2 | Giây nghỉ giữa kiểm tra điều kiện |
| --timeout | 1.5 | Giây timeout mỗi socket |
| --attempts | 3 | Mẫu mới mỗi cặp replica; hỗ trợ 1–5 |
| --trial-interval | 1 | Giây nghỉ giữa mẫu cùng cặp |
| Kubectl.run timeout | 30 mặc định | Giây mỗi lời gọi API/exec thông thường |

Đây là cấu hình chọn cho lab, không phải bảo đảm hay mặc định chuẩn Kubernetes. CLI hiện dùng chung wait-timeout cho ba giai đoạn; chưa có T_ready/T_policy độc lập. Một lời gọi API đang chạy có thể làm thời gian thực vượt ngưỡng polling; 180 giây không phải hard deadline toàn lệnh.

**Retry readiness:** kiểm tra lại điều kiện trước đo, ghi reason và elapsed; chưa tạo mẫu OAM. **Repeated trials:** mở socket mới sau barrier, giữ từng lần kể cả lỗi, không ghi đè bằng lần cuối. Không áp dụng biểu quyết đa số để bỏ qua kết nối trái phép. Chuyển mọi connected/response/timeout và checks sang mục 2.2. Theo đặc tả v1alpha1, các outcome lẫn lộn trong cùng probe là indeterminate; drift đã xác định ở một probe khác vẫn được giữ ở mức relation. TCP timeout đủ checks có thể thành deny theo quy ước nhóm; UDP timeout không được kết luận deny.

 Output của gate cần giữ stage, trạng thái, lý do, số lần/elapsed, cấu hình timeout/poll, policy snapshot hash và revision từng agent. Hết hạn phải giữ relation bị ảnh hưởng và lý do chưa đo; không phát sinh denied giả. Nếu môi trường đổi sau đo, giữ raw sample nhưng đánh dấu không đủ điều kiện diễn giải. Tên field OAM đã có trong đặc tả; nhật ký gate, snapshot/revision và cleanup lưu ở evidence sidecar nếu schema không khai báo chúng.

### 4.1. Bốn checks bắt buộc theo OAM v1alpha1

| Field trong attempts[].checks | Bằng chứng producer cần thu | Hiện trạng phiên bản thực nghiệm |
|---|---|---|
| workloadsReady | Workload nguồn/đích đã resolve, Pod/rollout sẵn sàng và inventory ổn định; probe container có thể chạy | Có Pod/Deployment gate; thiếu rollout riêng StatefulSet/DaemonSet và resolver nhóm |
| listenerVerified | Đích đang nghe đúng protocol/port trong cửa sổ đo; xác minh độc lập với luồng có thể bị policy chặn | Chưa có pipeline thu bằng chứng listener đầy đủ để điền check chuẩn |
| controlsHealthy | Phép kiểm tra đối chứng của bộ đo/đường đo đạt trong cửa sổ liên quan; ghi control nào, lúc nào, kết quả gì | Chưa hiện thực bộ control chuẩn; unit test pass hay cleanup tốt không thay cho check này |
| policySettled | Snapshot mong muốn khớp repository và endpoint thực thi; scope/identity ổn định | Có barrier Cilium trong phạm vi hỗ trợ, chưa có mapper sang OAM v1alpha1 |

Mô tả OAM quy định tên và yêu cầu bằng chứng; cách thiết kế listener/control ở bảng là đề xuất producer, chưa được hiện thực và kiểm chứng trong pipeline tích hợp. Không xác nhận listener bằng chính timeout của luồng đang thử; không dùng kết quả expected để đợi cho control trở thành pass.

Thiếu bằng chứng → false và reason giải thích. Gate thất bại trước đo thì không bịa attempt đã gửi; giữ plan đã resolve cùng nhật ký lỗi ở sidecar, để thiếu attempts không thành match. Nếu resolve thất bại nên không có probe hợp lệ trong plan, relation là untested theo mục 2.2; giữ lý do resolve ở báo cáo vận hành. Nếu môi trường đổi sau đo, giữ transport/timestamp gốc, phản ánh check không còn được xác nhận và lưu lý do invalidation; không biến transport thành deny.

### 4.2. Ánh xạ cấu hình OAM và cấu hình runner

| Field config của nhóm | Quy tắc tích hợp |
|---|---|
| attempts | 1–100 ở schema v1alpha1; phiên bản thực nghiệm chỉ thực thi 1–5. Adapter phải từ chối cấu hình vượt năng lực, không âm thầm giảm số mẫu |
| timeoutSeconds | >0; ghi timeout socket thực dùng |
| retryIntervalSeconds | >=0; cần chốt thời gian nghỉ giữa các lần thử với producer. Không tự đồng nhất với poll-interval của readiness |
| settleSeconds | >=0; ghi thời gian settle thực sự áp dụng. Chờ revision thích ứng không tự bằng settleSeconds=180 |

Wait-timeout, poll-interval, API timeout và elapsed của barrier giữ trong sidecar khi schema chưa có field tương ứng. Chỉ ghi settleSeconds=0 nếu producer thật sự không thêm fixed settle delay và đã thống nhất ý nghĩa này; không dùng 0 để khẳng định không cần convergence check. Config không phải bằng chứng rằng runner thực thi đúng.

## 5. Hiện thực và mã nguồn

Hàm wait_for thực trong dedicated.py; time/ValidationError được cung cấp bởi module gốc:

```python
def wait_for(check, seconds, interval, log, stage):
    start = time.monotonic()
    while True:
        try:
            value = check()
            log.append({"stage": stage, "ready": True, "elapsedSeconds": round(time.monotonic()-start, 3)})
            return value
        except ValidationError as exc:
            elapsed = time.monotonic()-start
            log.append({"stage": stage, "ready": False, "elapsedSeconds": round(elapsed, 3), "reason": str(exc)})
            if elapsed >= seconds:
                raise ValidationError(f"{stage} timed out: {exc}") from exc
            time.sleep(min(interval, seconds-elapsed))
```

Các hàm liên quan: workload_inventory kiểm tra workload; imported_matches kiểm tra nội dung; barrier kiểm tra Cilium; dedicated_probe điều phối trước/sau và finally cleanup. Tests mục 8 đối chiếu các nhánh này. `wait_for` không nhận expected từ TAM, nên không retry đến khi policy trông đúng ý định.
## 6. Quy trình thực hiện và cấu hình kiểm thử

Từ root repository, khi kind/Cilium và fixture demo đã được triển khai:

```powershell
.\.venv\Scripts\python.exe -m netpolguard probe `
  --tam examples/kubernetes/tam.yaml `
  --context kind-netpolguard --kubeconfig .kube/netpolguard.config `
  --mode dedicated --wait-timeout 180 --poll-interval 2 `
  --attempts 3 --trial-interval 1 --timeout 1.5 `
  --output reports/s2-new/oam.json

.\.venv\Scripts\python.exe -m netpolguard compare `
  --tam examples/kubernetes/tam.yaml `
  --oam reports/s2-new/oam.json `
  --output reports/s2-new/report.json

.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Dùng thư mục output mới mỗi lượt. Lệnh sử dụng CLI và fixture của phiên bản thực nghiệm. Không cần curl/nc/Python trong container ứng dụng khi dùng `--mode dedicated`; Python chạy trong container probe do runner tạo. Runner cần quyền đọc inventory/policy, tạo/xóa Pod và exec probe/Cilium agent. Không cần cấp Kubernetes token cho Pod probe.

CLI hiện tại: `probe` trả 0 khi đủ kết luận, 2 khi lỗi/chưa kết luận hoặc cleanup thất bại; `compare` trả 0 khi khớp, 1 khi regression, 2 khi chưa kết luận. Đây là quy ước phiên bản thực nghiệm; exit code chuẩn mục 2.2 ở mục 2.1 khác, nhất là inconclusive=3 và ưu tiên drift trước inconclusive.
## 7. Kết quả kiểm thử và dữ liệu đầu ra

### 7.1. Artifact thực tế

| Artifact | Nội dung | Nguồn |
|---|---|---|
| oam.json | Quan sát tổng hợp theo luồng phiên bản thực nghiệm | Archive từng ca |
| report.json | Match / Over-Permissive / Over-Restrictive / Inconclusive | Archive từng ca |
| evidence.json | Mapping, inventory, policy snapshot, waits, barrier, raw samples, cleanup | Archive từng ca |
| unittest.txt | Log 84 tests đạt ngày 02/10/2026 | evidence/tasks-2.3-2.4-20261002 |
| verification.json | Lệnh, Python, commit và exit code | Cùng thư mục log |

Bộ kiểm thử được thực thi ngày 02/10/2026; đây là kiểm thử tự động cục bộ, tách biệt với dữ liệu thực nghiệm CNI ngày 23/09/2026. Phần cuối log:

```text
----------------------------------------------------------------------
Ran 84 tests in 3.934s

OK
```

Có 12 tests trong test_dedicated.py và 16 tests trong test_probe.py; 84 là tổng toàn dự án. Kiểm tra readiness/Cilium dùng mock; TCP listener và UDP echo có socket loopback thật. Không gọi unit test là bằng chứng cluster.

### 7.2. Kết quả lab lịch sử ngày 23/09/2026

| Ca | Mẫu socket | Match | Thiếu quyền | Thừa quyền | Inconclusive |
|---|---|---|---|---|---|
| TCP baseline | 24 | 3 | 0 | 0 | 0 |
| TCP chặn frontend | 24 | 2 | 1 | 0 | 0 |
| TCP mở mọi nguồn | 24 | 2 | 0 | 1 | 0 |
| UDP echo | 6 | 2 | 0 | 0 | 0 |

Môi trường hồ sơ gốc: kind/Kubernetes 1.33.0, Cilium 1.18.3, một node. Tổng 78 mẫu là các socket trong bốn ca, không phải 78 lượt độc lập. TCP: 8 cặp replica × 3 mẫu/ca; UDP: 2 cặp × 3 mẫu. Các ca lưu đạt đều đã cleanup và có barrier trước/sau bằng nhau.

Nguồn: [archive ngày 23/09](evidence/dedicated-probes-20260923.zip), [bảng phân tích và hash archive](evidence/tasks-2.3-2.4-20261002/archive-analysis.json), [log tests](evidence/tasks-2.3-2.4-20261002/unittest.txt), [thông tin lần kiểm tra](evidence/tasks-2.3-2.4-20261002/verification.json).

Lần kiểm tra API server ngày 02/10/2026 trả lỗi kết nối bị từ chối: [log cluster](evidence/tasks-2.3-2.4-20261002/cluster-check.txt). Do đó, số liệu Kubernetes trong báo cáo thuộc lượt thực nghiệm ngày 23/09/2026.

### 7.3. Output chờ và revision nguyên bản

Trích waits của TCP baseline; elapsed là thời gian từng giai đoạn, không phải thời gian từ lúc apply policy:

```json
[
  {
    "stage": "workload-readiness",
    "ready": true,
    "elapsedSeconds": 0.39
  },
  {
    "stage": "probe-container-readiness",
    "ready": false,
    "elapsedSeconds": 0.094,
    "reason": "Probe Pod not running"
  },
  {
    "stage": "probe-container-readiness",
    "ready": true,
    "elapsedSeconds": 2.516
  },
  {
    "stage": "cilium-policy-realization",
    "ready": true,
    "elapsedSeconds": 1.234
  }
]
```

Cặp nguồn frontend/probe trong barrierBefore (bản đầy đủ còn có đích):

```json
{
  "node": "netpolguard-control-plane",
  "repositoryRevision": 14,
  "endpoints": [
    {
      "podUID": "be099cc2-1aa0-490c-ba7e-1bb9b4df6dc9",
      "endpointId": 282,
      "revision": 14,
      "identity": 61208
    },
    {
      "podUID": "f6be37bc-26c4-41ba-8a3e-6b7c5cc552d2",
      "endpointId": 269,
      "revision": 14,
      "identity": 61208
    }
  ]
}
```
## 8. Ca kiểm thử và đối chiếu yêu cầu Sprint 2.4

| Yêu cầu kỹ thuật | Test/artifact | Trạng thái trong phiên bản thực nghiệm |
|---|---|---|
| Workload sẵn sàng trước probe | test_readiness_retries_and_records_failures; waits | Test đạt; lịch sử có lần container chưa chạy |
| CNI nhận đúng policy | test_updated_policy_with_same_uid_must_be_imported | Nội dung cũ bị từ chối dù UID không đổi |
| Endpoint thực thi revision | test_endpoint_must_realize_imported_revision | Revision chưa đạt bị từ chối |
| Timeout hữu hạn | test_readiness_timeout_never_returns_success | Không trả thành công giả |
| Retry/repeated trials | test_all_replica_pairs_and_attempts; 3 mẫu/cặp trong archive | Giữ đủ các mẫu |
| Không che phép mở thừa | test_mixed_attempts_expose_forbidden_success | Logic phiên bản thực nghiệm; khác quy tắc mixed attempts mục 2.2, cần test tích hợp riêng |
| Phát hiện môi trường đổi | test_rollout_invalidates_observations | Invalidate theo điều kiện kiểm tra |
| Ghi cấu hình timeout/retry | Bảng mục 4; attempts/timeout/trialInterval trong evidence | Cấu hình tái lập rõ; archive chưa lưu toàn bộ config gate |

### 8.1. Thiết kế kiểm thử điều kiện đo — chưa thực hiện

- Lần lượt đặt từng check false: attempt/probe không được chuẩn hóa allow/deny dù transport có kết quả.
- Gate hết hạn: không gọi socket và không tạo timestamp/attempt giả; thiếu phép thử không pass.
- Listener không được xác minh hoặc control lỗi: không dùng TCP timeout để kết luận thiếu quyền.
- Revision thay đổi sau phép đo: raw transport còn nguyên, condition bị ảnh hưởng không được giữ true vô căn cứ.
- attempts=6 khi dùng runner chỉ hỗ trợ tới 5: báo không hỗ trợ, không cắt số mẫu; retryIntervalSeconds không bị hiểu nhầm thành poll readiness.
- Một probe drift đủ điều kiện cùng probe khác thiếu checks: giữ drift và thiếu coverage theo mục 2.2, không trả exit 2 của comparator cũ.

## 9. Giới hạn và hướng phát triển

- Tích hợp bốn checks và ánh xạ outcome theo mục 2.1/4; chạy schema/validator v1alpha1. Cơ chế lưu gate failure trước đo và invalidation phải giữ plan, raw transport và lý do mà không bịa mẫu.
- Bổ sung readiness controller cho StatefulSet/DaemonSet phù hợp registry TAM; chứng minh socket không được gọi trước gate bằng test orchestration khi nối package nhóm.
- Lưu đầy đủ effective config của từng giai đoạn, timeout mỗi lời gọi, phiên bản môi trường trong artifact mới. Không bổ sung hồi tố các field không có trong archive.
- Chưa có đối chứng chạy ngay/sleep cố định/Ready-only/barrier; chưa định lượng mức giảm nhiễu hoặc thời gian hội tụ từ lúc apply. Cần thiết kế nhiều lượt với cùng topology, thứ tự cân bằng, giữ thất bại và raw samples.
- Ba mẫu cùng một lượt không độc lập thống kê; không suy mức tin cậy 95% hoặc kết luận không có transient lỗi. Barrier trước/sau không ngăn mọi thay đổi thoáng qua.

**Kết luận:** có code gate/retry/repeated trials, tests và evidence một node. Chưa xác nhận đầy đủ tích hợp TAM/OAM v1alpha1 hay lợi ích giảm nhiễu định lượng.
## 10. Tài liệu tham khảo và nguồn dữ liệu

- `oam-v1alpha1.md`: Đầu vào và ràng buộc; Chuẩn hóa phép đo; Phân loại và exit code; Chạy thử. Nguồn đặc tả giao tiếp; kiểm thử tích hợp schema thuộc phạm vi chưa hoàn tất.
- `tam-v1alpha1.md`: Hợp đồng đầu vào; Chạy và kiểm tra; Giới hạn và bước tiếp theo. Đây là căn cứ cho relation ID, allow/deny, untested và phân chia validation offline/runtime.
- `related-work-matrix.md`: §7.1 về nghĩa vụ kiểm tra danh tính probe; §7.2 về độc lập công cụ trong container ứng dụng và sai số; §8.1 về thời điểm enforcement; §9 về giới hạn tuyên bố tính mới. Các nhận định từ công trình liên quan được sử dụng qua bản tổng hợp này, không được xem là kết quả thực nghiệm của hệ thống.
- [Kubernetes Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), mục Pod lifecycle; [Cilium Endpoint Lifecycle](https://docs.cilium.io/en/stable/security/policy/lifecycle/). Đã đọc lại trong lần rà soát trước ngày 02/10; trang stable không thay version pin của lab.
- Code đối chiếu: [dedicated.py](../src/netpolguard/runtime/dedicated.py), [probe.py](../src/netpolguard/runtime/probe.py), [core.py](../src/netpolguard/runtime/core.py); tests: [test_dedicated.py](../tests/test_runtime_dedicated.py), `test_probe.py` (project nguồn; xem provenance trong hồ sơ Sprint 2).

Dấu vết ba file đầu vào (SHA-256; tại thời điểm đọc, không phải hash code nhóm):

```json
{
  "oam-v1alpha1.md": "56b6ecd2f8319d91a7c550815dd3b837b0de65039ea5b6d6541c1a6207a53c0a",
  "related-work-matrix.md": "81ecaca31f1d13fd5a8b275b9ef1dead39765427cba8e1d73ca1d1480f4af49c",
  "tam-v1alpha1.md": "65c92c864d47de2c153a76f577487014ca540d738f889782efb2bf5314e56173"
}
```
