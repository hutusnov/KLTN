> Cập nhật 13/10/2026: đã bổ sung producer runtime trong KLTN; xem [hồ sơ Sprint 2](sprint-2/README.md). Các mô tả giới hạn triển khai bên dưới phản ánh thời điểm viết đặc tả offline; hợp đồng dữ liệu vẫn được giữ.

# OAM và TAM/OAM diff — Job 2.2

Đã có hợp đồng OAM, validator, chuẩn hóa kết quả lần thử, phân loại quan hệ và báo cáo offline. Chưa tạo Pod hay thu kết quả từ cụm; `examples/oam/match.json` là dữ liệu minh họa tổng hợp, không phải kết quả thực nghiệm.

## Đầu vào và ràng buộc

Schema: `src/netpolguard/oam/oam-v1alpha1.schema.json`. OAM dùng `apiVersion: netpolguard/v1alpha1`, `kind: ObservedAccessMatrix` và các trường bắt buộc:

| Trường | Nội dung |
|---|---|
| metadata.runId | ID lượt chạy. |
| metadata.tamSha256 | SHA-256 của JSON TAM đã parse, sort mapping keys, ensure_ascii, separators không có khoảng trắng. Thứ tự array vẫn có ý nghĩa. Không chỉ đối chiếu revision do tác giả đặt. |
| strategy | full-matrix hoặc change-aware; khai báo mode không tự chứng minh đủ coverage. |
| config | attempts (1–100), timeoutSeconds > 0, retryIntervalSeconds và settleSeconds >= 0. Đây là cấu hình producer ghi lại, validator chưa chứng minh được producer thực thi đúng. |
| plan | Danh sách phép thử dự kiến, ID duy nhất, relationId, port/protocol và hai danh tính source/destination. |
| source/destination | namespace, pod, uid, ip, node, labels thực tế producer dùng. Source là Pod probe; destination là Pod endpoint. UID là chuỗi opaque. |
| attempts | probeId, number (1-based), startedAt/finishedAt có timezone, outcome, reason, checks. Kết quả thiếu có thể lưu lại, không được tính match. |

`outcome` là `connected` (TCP handshake), `response` (UDP có phản hồi), `timeout`, `refused`, hoặc `error`. `reason` bắt buộc để giữ nguyên nhân. `checks` gồm bốn boolean: workloadsReady, listenerVerified, controlsHealthy, policySettled. Producer Job 2.3/2.4 phải thu bằng chứng cho các điều kiện này; không điền true mặc định chỉ để diff pass.

Validator kiểm tra TAM trước, sau đó OAM, hash, ID/tham chiếu, IP, namespace, port/protocol, trùng phép thử/lần thử, số lần thử và thứ tự thời gian. Các timestamp không có timezone hoặc sai ngày bị từ chối. Không cho observation ngoài plan và không ghép OAM từ TAM khác.

Label được bảo tồn như bằng chứng, không ép khớp label baseline: manifest sau mutation có thể đổi label. Việc xác minh probe đại diện đúng workload thuộc resolver/identity checks sắp triển khai. Namespace phải khớp TAM v1alpha1; di chuyển workload sang namespace mới phải cập nhật hợp đồng/resolution, chưa hỗ trợ ngầm.

## Chuẩn hóa phép đo

Một probe cần đủ `config.attempts` lần thử, số thứ tự không trùng và không vượt phạm vi:

- Mọi lần thử đủ checks và thành công transport → allow.
- Mọi lần thử đủ checks và timeout TCP → deny theo quy ước đo có điều kiện.
- Thiếu lần thử, checks không đạt, outcome lẫn lộn, refused hoặc error → indeterminate.
- UDP timeout → indeterminate; im lặng không chứng minh deny. Hiện chưa có cơ chế kết luận UDP deny, nên quan hệ UDP kỳ vọng deny có thể báo inconclusive.

HTTP 5xx sau TCP handshake không làm TCP thành deny: producer phải ghi transport connected, không đổi thành policy failure. Lỗi DNS/app/listener/probe phải phân biệt bằng outcome/reason/checks. Nếu producer cung cấp sai bằng chứng, module offline không tự phát hiện được nguyên nhân thật.

## Phân loại và exit code

| TAM | Quan sát đủ điều kiện | Phân loại |
|---|---|---|
| allow | allow | match |
| deny | deny | match |
| deny | allow | over-permission |
| allow | deny | under-permission |

Một quan hệ có thể mở rộng thành nhiều probe endpoint/node. Drift rõ ở một probe được giữ dù probe khác indeterminate. Nếu không có drift nhưng còn probe indeterminate thì quan hệ inconclusive. Không có probe trong plan cho quan hệ thì untested. Không dùng majority vote để che kết quả lẫn lộn giữa các lần thử của cùng probe.

| Exit | Status | Quyết định |
|---|---|---|
| 0 | pass | Tất cả quan hệ TAM match và đủ phép thử **theo plan được cung cấp**. |
| 1 | drift | Có over/under-permission; báo cả các phần thiếu coverage. |
| 2 | invalid | Lỗi file/schema/hash/tham chiếu; không thực hiện kết luận drift. |
| 3 | inconclusive | Chưa thấy drift nhưng có untested hoặc inconclusive; không pass. |

Ưu tiên tổng hợp: invalid → drift → inconclusive → pass. CLI không có tùy chọn biến scope chưa đo thành pass. Job CI sau này muốn scope gate phải công bố semantics riêng, không gọi là kiểm tra toàn TAM.

JSON gồm status, exitCode, runId, tamSha256, strategy, validationScope, summary, relations. Mỗi relation giữ endpoint/source identity, observed, reason và raw attempts. `coverage` là tỷ lệ quan hệ có mọi probe dự kiến đủ quan sát; một quan hệ đã phát hiện drift nhưng còn probe thiếu vẫn chưa fully observed. Không phải recall hay độ phủ mọi backend trong cluster.

Markdown là summary cho người đọc; JSON/OAM mới chứa toàn bộ bằng chứng. Module chưa có inventory để xác minh plan có liệt kê đủ mọi endpoint/node thực tế; vì vậy report ghi `validationScope: declared-plan-offline`. Hash bảo vệ khỏi ghép nhầm nội dung, không phải chữ ký xác thực người tạo dữ liệu.

## Chạy thử

Sau khi cài package theo `docs/tam-v1alpha1.md`:

```powershell
.\.venv\Scripts\python.exe -m netpolguard tam-digest examples/tam/minimal.yaml
.\.venv\Scripts\python.exe -m netpolguard validate-oam --tam examples/tam/minimal.yaml --oam examples/oam/match.json
.\.venv\Scripts\python.exe -m netpolguard diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json
.\.venv\Scripts\python.exe -m netpolguard diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json --format markdown
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Giao diện: `load_oam(path)`, `tam_digest(tam)`, `validate_oam(oam, tam)`, `compare(tam, oam)`, `render_markdown(report)`. `compare` tự validate, không yêu cầu caller bỏ qua lỗi trước khi gọi. Đọc JSON/YAML dùng chung parser với TAM; API `load_tam` và `TamInputError` cũ vẫn được giữ. Giới hạn input hiện là 1 MiB/document; cần đánh giá kích thước raw OAM ở pilot trước tăng giới hạn hoặc thiết kế lưu theo từng run/shard.

Không có dependency mới. Bước tiếp: Job 2.3 tạo producer/probe Pod theo hợp đồng này; Job 2.4 cung cấp kiểm tra readiness, convergence và control thực tế. Chưa tuyên bố CI hoặc runtime verification đã hoàn thành.
