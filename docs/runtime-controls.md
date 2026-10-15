# Hợp đồng control runtime và mã thoát điều phối

## Yêu cầu và tổng hợp kiến thức

Producer phải thu bằng chứng cho bốn checks OAM v1alpha1; không tự gán true hoặc suy listener từ `expected=allow`. Control phải độc lập với kỳ vọng TAM và gắn với đúng attempt. Kết luận connectivity của comparator phải tái lập được khi chạy `diff` offline; cleanup là trạng thái điều phối riêng.

## Nội dung hiện thực

[controls.py](../src/netpolguard/runtime/controls.py) thực hiện riêng các socket control, không lấy mẫu của relation khác để chứng minh listener. Cấu hình [controls.json](../examples/runtime/controls.json) chỉ rõ `listenerSource` và selector/port của sentinel. `listenerSource` là workload trong TAM; backend tạo Pod đại diện cho workload này ngay cả khi nó không phải nguồn của relation cần đo. Không dùng công cụ trong container ứng dụng.

Một attempt gồm:

1. Trước đo: witness → target UID/port/protocol phải thành công; source → sentinel allow phải thành công; source → sentinel deny phải timeout và có Hubble POLICY_DENIED khớp socket/thời gian.
2. Đo socket source → target thực tế, lưu nguyên outcome và timestamp.
3. Sau đo: kiểm tra lại listener và sentinel allow.

Control có ID, source/destination UID, port/protocol, thời gian trước/sau, transport result và verdict nếu có. Raw evidence nằm trong `samples[*].controlEvidence`, cũng được lưu ở `sourceControls`. Check được suy riêng cho từng attempt; sai target/protocol/timestamp, thiếu control hoặc control thất bại không đạt check. Cửa sổ control tối đa 120 giây trước/sau; đây là giới hạn kỹ thuật, không phải bằng chứng không có sự cố thoáng qua giữa hai phép đo.

Thứ tự/cửa sổ được kiểm tra bằng `time.monotonic()` của cùng tiến trình điều phối. Không so trực tiếp UTC Windows với UTC socket trong máy ảo Docker: lượt thử đầu ngày 14/10 đã bộc lộ lệch hai đồng hồ. UTC raw vẫn giữ để truy vết và khớp Hubble với socket trong cụm. Ba control trước đo có thể chạy đồng thời; tất cả phải hoàn thành trước socket chính, và hai control sau đo chỉ bắt đầu sau socket chính.

Listener không phụ thuộc `expected`: TAM toàn deny vẫn có thể phát hiện over-permission. Nếu witness bị chặn hoặc listener ngừng hoạt động, quan sát là inconclusive kể cả source socket thành công; đây là quy tắc checks hiện tại của comparator, không tự nới để tăng coverage.

Sentinel nằm ngoài tập workload đo; UID/IP/restarts/readiness được giữ ổn định trước/sau run và endpoint được đưa vào Cilium barrier. Policy của sentinel nằm trong snapshot/hash cùng policy ứng dụng. Trong fixture, sentinel lắng nghe TCP và UDP ở 8090/8091, policy chỉ cho vào 8090. Sentinel/policy là cấu hình lab cố định, không phải relation nghiệp vụ hoặc policy bị mutation.

`identitySafetyBefore/After` ghi so khớp owner, namespace/labels/node và EndpointSlice của probe. Probe phải không có endpoint ready; source có sidecar/init/ephemeral container và probe bị inject thêm container nằm ngoài phạm vi hỗ trợ. Cilium security identity nguồn/probe vẫn được đối chiếu riêng trong barrier. Những kiểm tra này không chứng minh mọi loại network context tương đương.

## Kết quả connectivity và lifecycle

`report.status`, `report.exitCode`, `summary`, `relations` giữ nguyên kết quả `compare(TAM,OAM)`. Trường `orchestration` chứa trạng thái backend và mã thoát tiến trình:

| Tình huống | Connectivity exit | Process exit |
|---|---:|---:|
| Khớp và lifecycle complete | 0 | 0 |
| Khớp nhưng cleanup/lifecycle thất bại | 0 | 3 |
| Có drift | 1 | 1, đồng thời ghi lifecycle nếu lỗi |
| Đầu vào không hợp lệ | 2 | 2 |
| Thiếu bằng chứng | 3 | 3 |

CLI `probe` trả `orchestration.exitCode`; `diff` trả connectivity exit. Sự khác nhau ở ca cleanup không còn là sửa ngầm kết luận compare. `run-offline` luôn ghi `runtimeExecuted: false`, kể cả replay OAM thật.

## Cách tái lập

Áp dụng fixture ứng dụng và control trên cụm lab, sau đó dùng thư mục output mới:

```powershell
kubectl --kubeconfig .kube/netpolguard.config --context kind-netpolguard apply -f examples/runtime/app.yaml
kubectl --kubeconfig .kube/netpolguard.config --context kind-netpolguard apply -f examples/runtime/controls-app.yaml
kubectl --kubeconfig .kube/netpolguard.config --context kind-netpolguard apply -f examples/runtime/baseline.yaml
.venv\Scripts\python.exe -m netpolguard probe --tam examples/runtime/tam.yaml --controls examples/runtime/controls.json --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/probe-NEW
```

Control fixture được giữ để demo, còn probe tạm được dọn theo run ID. Không apply fixture vào namespace chứa workload khác. `run_s2_lab.py` chạy baseline/blocked/open và khôi phục baseline; `run_s2_edges.py` chạy all-deny, UDP và hai ca control failure rồi khôi phục baseline.

## Kiểm thử, giới hạn và tài liệu

[Test controls](../tests/test_runtime_controls.py) kiểm tra thứ tự control, giữ raw outcome khi listener lỗi và yêu cầu verdict cho negative control. [Test adapter](../tests/test_runtime_integration.py) kiểm tra TAM toàn deny, thiếu/stale/sai control, listener mất sau đo và cleanup. [Hồ sơ sprint](sprint-2/README.md) dẫn kết quả cluster mới sau khi hoàn tất các lượt chạy.

Control cung cấp bằng chứng có điều kiện; sentinel thành công không chứng minh tất cả đường mạng tới mọi target khỏe. Thiết kế hiện tại cần witness thực sự được policy cho phép, UDP echo responder, Cilium/Hubble và policy subset backend hỗ trợ. Không sửa policy ứng dụng để mở đường cho control khi chạy probe; nếu cấu hình control không hoạt động, trả inconclusive. Mở rộng mesh/multi-node/CNI khác và đánh giá tỷ lệ sai cần thí nghiệm riêng.

Nguồn: [OAM v1alpha1](oam-v1alpha1.md), [thiết kế nghiên cứu §5](../research-design/research-design-details-2026-09-28.md), [đối chiếu ban đầu](sprint-2/doi-chieu-huu-tu.md), [bộ tài liệu Tú](sprint-2/doc-huu-tu-20261014.md).
