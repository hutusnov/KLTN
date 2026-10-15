> Bản nghiên cứu lịch sử trước tích hợp. Trạng thái hợp nhất và kiểm chứng mới ngày 13/10/2026 xem [hồ sơ Sprint 2](sprint-2/2.3-probe-pod.md). Các số liệu 23/09 và 02/10 dưới đây giữ nguyên phạm vi lịch sử.

# Probe Pod chuyên dụng — mục 2.3

Báo cáo nghiên cứu, hiện thực và kiểm chứng — Sprint S2.

## Mục lục

- [1. Mục tiêu và phạm vi nghiên cứu](#1-mục-tiêu-và-phạm-vi-nghiên-cứu)
- [2. Đặc tả TAM/OAM và phạm vi tương thích](#2-đặc-tả-tamoam-và-phạm-vi-tương-thích)
- [3. Hợp đồng probe Pod và phép đo](#3-hợp-đồng-probe-pod-và-phép-đo)
- [4. Đặc tả dữ liệu đầu ra OAM](#4-đặc-tả-dữ-liệu-đầu-ra-oam)
- [5. Hiện thực và mã nguồn](#5-hiện-thực-và-mã-nguồn)
- [6. Quy trình thực hiện và cấu hình kiểm thử](#6-quy-trình-thực-hiện-và-cấu-hình-kiểm-thử)
- [7. Kết quả kiểm thử và dữ liệu đầu ra](#7-kết-quả-kiểm-thử-và-dữ-liệu-đầu-ra)
- [8. Ca kiểm thử và đối chiếu yêu cầu Sprint 2.3](#8-ca-kiểm-thử-và-đối-chiếu-yêu-cầu-sprint-23)
- [9. Giới hạn và hướng phát triển](#9-giới-hạn-và-hướng-phát-triển)
- [10. Tài liệu tham khảo và nguồn dữ liệu](#10-tài-liệu-tham-khảo-và-nguồn-dữ-liệu)

## 1. Mục tiêu và phạm vi nghiên cứu

Nghiên cứu xây dựng nguồn thăm dò độc lập với container ứng dụng, bảo toàn danh tính mạng của workload và thu kết quả kết nối theo cổng/giao thức trong TAM. Hiện thực sử dụng Pod chuyên dụng, socket TCP/UDP và cơ chế lưu bằng chứng từng lần thử.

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

## 3. Hợp đồng probe Pod và phép đo

### 3.1. Đầu vào từ mục 2.1

Nhận TAM sau khi `validate_tam(document)` không còn Issue. Không gọi lại expected từ NetworkPolicy: policy dùng làm ngữ cảnh thực thi, TAM giữ vai trò intent độc lập. Với mỗi relation, giữ nguyên ID cùng source/destination/port/protocol; resolve workload bằng namespace/kind/name và đối chiếu matchLabels.

Resolver cho Deployment/StatefulSet/DaemonSet phải kiểm tra owner chain, không chỉ lấy mọi Pod trùng label. Namespace/kind/name đúng nhưng không có Pod, selector chồng lấn, Pod bị thay UID hoặc identity không phù hợp phải thành lỗi resolve/chưa kết luận, không tự tạo workload đích giả.

**Thiết kế luồng tích hợp** (mã giả; chưa hiện thực API tích hợp):

```text
validate TAM using mục 2.1
for relation in TAM.relations:
    sourcePods = resolveExactWorkload(relation.source)
    targetPods = resolveExactWorkload(relation.destination)
    create representative probes for sourcePods
    wait for mục 2.4 readiness barrier
    for each sourceProbe, targetPod, trial:
        record relation.id + transport result + runtime evidence
pass records through the agreed mục 2.2 OAM adapter
# No relation declaration -> no probe and no inferred deny
```

### 3.2. Pod đại diện

Cùng namespace, labels, node và ServiceAccount nguồn; kiểm tra Cilium identity nguồn/probe trước đo. Marker đặt trong annotation, không thêm label làm đổi selector. Có owner reference để tránh ReplicaSet nhận nuôi probe. Container non-root, read-only filesystem, bỏ capabilities; không mount API token. Readiness gate riêng giữ Pod Ready=False nhưng container vẫn có thể exec.

Service bình thường không đưa probe vào backend Ready; Service khớp label có publishNotReadyAddresses=true làm runner dừng trước khi tạo probe tương ứng. Inventory ứng dụng loại probe bằng annotation. Cleanup theo tên và run ID, không xóa theo labels ứng dụng. Kill cứng có thể bỏ qua finally; activeDeadlineSeconds chỉ dừng container, không bảo đảm xóa Pod.

### 3.3. Port/protocol và mã kết quả

| Giao thức | Phép đo | Giới hạn |
|---|---|---|
| TCP | Socket mới connect(IP, port) có timeout | Thành công L4, chưa chứng minh HTTP/gRPC |
| UDP | Gửi nonce tới echo endpoint, kiểm tra phản hồi đúng | send thành công không đủ; không thay phép kiểm tra DNS |

Đích là IP Pod ứng dụng thật, không phải ClusterIP hay probe đích giả. Mỗi cặp replica có các trial riêng. Cùng workload vẫn có thể có nhiều replica; không được đánh đồng Pod nguồn tự kết nối với probe đại diện kết nối Pod nguồn.

| resultCode phiên bản thực nghiệm | Ý nghĩa |
|---|---|
| 0 | Kết nối/echo thành công |
| 1 | Có Hubble POLICY_DENIED khớp Pod, socket, protocol và thời gian |
| 2 | Timeout, chưa đủ bằng chứng deny |
| 3 | Refused/lỗi socket/protocol/echo sai |
| 4 | Lỗi thực thi hoặc thu bằng chứng |

Trong phiên bản thực nghiệm, mã 2–4 không được tự đổi thành deny. Với OAM v1alpha1, giữ timeout/refused/error gốc để mục 2.2 chuẩn hóa theo checks và protocol; không lấy resultCode làm kết luận trực tiếp. mục 2.3 giữ dữ liệu đo; classification theo intent do mục 2.2 đảm nhiệm. SCTP ngoài phạm vi TAM v1alpha1 dù phiên bản thực nghiệm có nhánh thử socket.

## 4. Đặc tả dữ liệu đầu ra OAM

Cấu trúc đầu ra dưới đây được xác định theo đặc tả OAM v1alpha1. Phép xác thực bằng schema JSON và lệnh validate-oam của mô-đun 2.2 chưa được thực hiện trong phiên bản khảo sát.

| Trường OAM | Trách nhiệm producer 2.3/2.4 |
|---|---|
| apiVersion / kind | netpolguard/v1alpha1 / ObservedAccessMatrix |
| metadata.runId | ID ổn định của lượt chạy |
| metadata.tamSha256 | Hash nội dung TAM đã parse bằng quy tắc của mục 2.2 |
| strategy | full-matrix hoặc change-aware; tên strategy không tự chứng minh coverage |
| config | attempts, timeoutSeconds, retryIntervalSeconds, settleSeconds thực đã dùng |
| plan[].id / relationId | ID phép thử duy nhất, tham chiếu đúng relations[].id |
| plan[].port / protocol | Đúng quan hệ TAM, TCP hoặc UDP |
| plan[].source / destination | namespace, pod, uid, ip, node, labels runtime; source là probe Pod, destination là Pod endpoint |
| attempts[].probeId / number | Tham chiếu plan; number bắt đầu từ 1, không trùng/vượt config.attempts |
| attempts[].startedAt / finishedAt | Timestamp hợp lệ có timezone, đúng thứ tự thời gian |
| attempts[].outcome / reason | Outcome transport gốc và lý do bắt buộc |
| attempts[].checks | Bốn boolean có bằng chứng, do mục 2.4 cung cấp |

### 4.1. Quy tắc chuyển dữ liệu transport

| Dữ liệu phiên bản thực nghiệm | Outcome OAM v1alpha1 | Điều kiện |
|---|---|---|
| TCP connected | connected | Handshake thành công; HTTP 5xx không đổi thành policy failure |
| UDP connected trong nhánh echo nonce | response | Đã nhận và kiểm tra nonce, không chỉ gửi được datagram |
| Timeout socket | timeout | Giữ nguyên transport; không sửa thành denied |
| socket-error xác nhận connection refused | refused | Phân biệt bằng lỗi hệ điều hành; không ánh xạ mọi socket-error thành refused |
| Các lỗi socket/exec/parse khác | error | Giữ reason, không làm mất nguyên nhân |

`resultCode`, `sourcePort`, `durationMs`, mapping nguồn thật/probe, verdict Hubble và cleanup chưa được mô tả là field hợp lệ của OAM v1alpha1. Giữ chúng trong evidence sidecar; không tự thêm field vào OAM khi chưa đối chiếu schema. Verdict POLICY_DENIED của phiên bản thực nghiệm không phải outcome OAM hợp lệ. Không dùng verdict đó để gán UDP deny vì mục 2.2 hiện chưa hỗ trợ kết luận này.

Không dùng label baseline để ghi đè labels runtime: mutation có thể thay label; resolver phải xác minh tính đại diện riêng. Namespace phải khớp TAM. Khi đổi namespace, cần cập nhật hợp đồng/resolution thay vì sửa âm thầm record.

### 4.2. Hash TAM và giới hạn dữ liệu

Giao diện tính hash được đặc tả là `tam_digest(tam)`. Công thức dưới minh họa quy tắc được tài liệu mô tả, áp dụng cho TAM JSON-compatible đã validate, không hash YAML thô hay riêng metadata.revision:

```python
import hashlib
import json

def illustrative_tam_digest(tam):
    payload = json.dumps(
        tam, sort_keys=True, ensure_ascii=True,
        separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
```

Không sắp xếp array. Hash giúp tránh ghép nhầm TAM, không xác thực chữ ký người tạo. OAM/JSON input hiện giới hạn 1 MiB/document; cần kiểm tra kích thước raw attempts ở pilot, không cắt mất mẫu để đủ giới hạn. Sharding/tăng giới hạn cần hợp đồng riêng.

### 4.3. Fragment đầu ra minh họa

Đoạn sau chỉ minh họa một attempt, **dữ liệu tổng hợp, không phải output cluster hay một OAM hoàn chỉnh đã qua schema**. `probeId` phải có trong plan; số attempts và metadata/hash phải được bổ sung ở tài liệu đầy đủ. Các checks false thể hiện chưa có bằng chứng, không được điền true chỉ để pass:

```json
{
  "probeId": "probe-demo-1",
  "number": 1,
  "startedAt": "2026-10-02T09:00:00+07:00",
  "finishedAt": "2026-10-02T09:00:01.500+07:00",
  "outcome": "timeout",
  "reason": "Illustrative timeout; listener and control evidence unavailable",
  "checks": {
    "workloadsReady": true,
    "listenerVerified": false,
    "controlsHealthy": false,
    "policySettled": true
  }
}
```

Ngay cả TCP timeout này cũng indeterminate vì checks chưa đủ. Producer tích hợp chưa hiện thực; phiên bản thực nghiệm chưa giữ relation ID, chưa resolve kind/name/owner chain của TAM v1alpha1, chưa thu đầy đủ listener/control evidence. Không chuyển artifact lịch sử bằng cách mặc định mọi checks=true.

## 5. Hiện thực và mã nguồn

Hàm tạo Pod thực trong dedicated.py; IMAGE, MARKER và deepcopy được định nghĩa/import tại module gốc. Đoạn trích cần ngữ cảnh module, không phải script tự chạy:

```python
def pod_manifest(source, raw, run_id, name):
    return {"apiVersion": "v1", "kind": "Pod", "metadata": {
        "name": name, "namespace": source["namespace"], "labels": deepcopy(source["labels"]),
        "annotations": {MARKER: run_id},
        # Prevent a ReplicaSet with matching labels from adopting this Pod.
        "ownerReferences": [{"apiVersion": "v1", "kind": "Pod", "name": source["name"],
                             "uid": source["uid"], "controller": True, "blockOwnerDeletion": False}]},
        "spec": {"nodeName": source["node"], "serviceAccountName": raw["spec"].get("serviceAccountName", "default"),
                 "automountServiceAccountToken": False, "restartPolicy": "Never", "activeDeadlineSeconds": 3600,
                 "terminationGracePeriodSeconds": 1,
                 # Container is usable but the Pod never joins ready Service endpoints.
                 "readinessGates": [{"conditionType": "netpolguard.io/not-a-service-backend"}],
                 "securityContext": {"runAsNonRoot": True, "runAsUser": 65532, "seccompProfile": {"type": "RuntimeDefault"}},
                 "containers": [{"name": "probe", "image": IMAGE, "command": ["python3", "-c", "import time; time.sleep(3600)"],
                     "securityContext": {"allowPrivilegeEscalation": False, "readOnlyRootFilesystem": True, "capabilities": {"drop": ["ALL"]}},
                     "resources": {"requests": {"cpu": "5m", "memory": "16Mi"}, "limits": {"cpu": "100m", "memory": "64Mi"}}}]}}
```

TCP_SCRIPT thực được exec trong container probe; lớp runner bổ sung resultCode/bằng chứng khi tổng hợp:

```python
import socket,sys,json,time,datetime
started=time.monotonic()
start_time=datetime.datetime.now(datetime.timezone.utc).isoformat()
sock=socket.socket(socket.AF_INET6 if ':' in sys.argv[1] else socket.AF_INET,socket.SOCK_STREAM)
sock.settimeout(float(sys.argv[3]))
sock.bind(('::' if ':' in sys.argv[1] else '0.0.0.0',0))
source_port=sock.getsockname()[1]
try:
    sock.connect((sys.argv[1],int(sys.argv[2])))
    result={'outcome':'connected'}
except socket.timeout:
    result={'outcome':'timeout'}
except OSError as exc:
    result={'outcome':'socket-error','errno':exc.errno,'message':str(exc)}
finally:
    sock.close()
result.update(sourcePort=source_port,startedAt=start_time,endedAt=datetime.datetime.now(datetime.timezone.utc).isoformat())
result['durationMs']=round((time.monotonic()-started)*1000,3)
print(json.dumps(result))
```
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

### 7.3. Mẫu socket nguyên bản

Trích baseline/baseline.evidence.json; đây là record phiên bản thực nghiệm chưa có relation ID:

```json
{
  "source": "api",
  "destination": "api",
  "port": 8080,
  "protocol": "TCP",
  "sourcePod": "e1e74d3a-b1a8-4d8b-bf71-1a36cb9c2a14",
  "destinationPod": "10a7c407-5326-4e09-a31d-468cfcd49481",
  "container": "probe",
  "attempt": 1,
  "outcome": "connected",
  "sourcePort": 33191,
  "startedAt": "2026-09-23T01:26:38.344923+00:00",
  "endedAt": "2026-09-23T01:26:38.345563+00:00",
  "durationMs": 0.66,
  "resultCode": 0
}
```
## 8. Ca kiểm thử và đối chiếu yêu cầu Sprint 2.3

| Yêu cầu kỹ thuật | Test/artifact | Trạng thái trong phiên bản thực nghiệm |
|---|---|---|
| Pod probe độc lập | pod_manifest; sourceMapping/sourceInventory | Có code và artifact khác UID Pod nguồn |
| Namespace/labels tương ứng nguồn | test_probe_preserves_labels_without_becoming_service_backend | Test đạt; identity được kiểm tra ở runtime |
| Port/protocol trong TAM | test_all_replica_pairs_and_attempts; TCP/UDP archive | Đạt với TAM phiên bản thực nghiệm, chưa TAM v1alpha1 |
| Thu mã kết quả | samples/resultCode; test_udp_requires_actual_echo_response | Có raw samples và socket loopback test |
| Không cần curl/nc trong ứng dụng | TCP_SCRIPT chạy container probe | Đã hiện thực, không dùng container app |
| Không ảnh hưởng Service | test_unready_publishing_service_rejected_before_creation | Từ chối trường hợp nguy hiểm đã thử |
| Dọn tài nguyên khi lỗi | test_failure_after_creation_cleans_only_owned_probe | Test đạt, archive các ca đạt có cleanup |

### 8.1. Thiết kế kiểm thử tích hợp OAM — chưa thực hiện

| Ca | Kết quả chuẩn cần kiểm tra |
|---|---|
| TCP mọi mẫu timeout, mọi checks true | deny; intent allow → under-permission |
| TCP timeout nhưng listener/control false | indeterminate, không under-permission |
| UDP mọi mẫu timeout | indeterminate, không match với intent deny |
| Một probe có connected + timeout | indeterminate, không over-permission riêng từ mẫu connected |
| Probe A có drift rõ, probe B indeterminate | Relation drift, coverage còn thiếu; exit 1 nếu input hợp lệ |
| Sai tamSha256 / probeId không có trong plan | invalid, exit 2 |
| Relation khai báo nhưng không có probe | untested; exit 3 nếu không có drift/invalid |
| Đổi thứ tự array TAM | Tính lại tamSha256; không dùng hash cũ |

Các ca này là yêu cầu test của adapter tương lai, không nằm trong tuyên bố 84 tests phiên bản thực nghiệm đã đạt.

## 9. Giới hạn và hướng phát triển

- Triển khai theo mô tả OAM 2.2 đã nhận; lấy schema/code để kiểm tra wire format và giữ relation ID xuyên planner → sample → OAM → report.
- Resolve namespace/kind/name và owner chain; ánh xạ matchLabels mà không làm mất identity.
- Bổ sung planner theo relations tường minh; không dùng allow/closed-world như hiện tại. Bắt buộc test: bỏ một relation phải thành untested, không thêm deny; ID khác nhưng cùng flow vẫn bị kiểm tra duplicate/conflict ở 2.1.
- Test adapter trên Python 3.11+ cùng schema/validator v1alpha1; kiểm tra TCP/UDP, relation lỗi resolve, Pod thay UID, nhiều replica.
- Kiểm chứng trên cluster sau khi môi trường hoạt động; mở rộng nhiều node/CNI chỉ khi có bằng chứng.

**Kết luận:** cơ chế probe Pod có hiện thực và bằng chứng lab trong phạm vi phiên bản thực nghiệm. Chưa xác nhận tích hợp end-to-end với 2.1/2.2 v1alpha1. Kết quả 84 tests xác nhận phạm vi kiểm thử của phiên bản thực nghiệm, chưa bao gồm tích hợp v1alpha1.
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
