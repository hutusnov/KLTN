# Job 4.1 — Bước đầu điều phối CLI bằng dữ liệu offline

> Cập nhật tích hợp 14/10/2026: mã và 10 test `run-offline` đã được đưa từ `DOCS FROM HUU TU` vào KLTN, cùng tồn tại với lệnh `probe`. Phần kết quả 75 test phía dưới là mốc của bản bàn giao, không phải lần chạy mới. Xem hồ sơ [Sprint 2](sprint-2/README.md) và [control/lifecycle](runtime-controls.md) cho runtime hiện tại.

## Phạm vi đã làm

Lệnh `run-offline` nối các mô-đun hiện có trong một lần chạy:

`TAM → kiểm tra/lập LogicalProbePlan → kiểm tra OAM có sẵn → kiểm tra phạm vi kế hoạch → so sánh TAM/OAM → lưu JSON/Markdown`.

Đây là chạy lại dữ liệu đầu vào (offline replay), không triển khai ứng dụng, không tạo Pod probe và không sinh quan sát mới. Chưa hoàn thành Job 4.1 end-to-end trên Kubernetes.

## Chạy demo

Từ thư mục project `C:\Users\Admin\Desktop\KLTN`:

```powershell
.\.venv\Scripts\python.exe -m netpolguard run-offline --tam examples/tam/minimal.yaml --oam examples/oam/match.json --output-dir results/offline-runs
```

CLI trả JSON gồm status, exitCode, outputDirectory và tóm tắt kế hoạch. Với fixture này, exit 0 chỉ có nghĩa dữ liệu OAM tổng hợp khớp TAM theo quy tắc comparator; không chứng minh kết nối trên cluster.

Chế độ change-aware dùng thêm `--strategy change-aware --baseline-tam <TAM-baseline> --before <snapshot-trước> --after <snapshot-sau>`. OAM đầu vào phải có strategy tương ứng và chỉ chứa probe của các relation được chọn. Nếu dùng một OAM full-matrix cho kế hoạch chỉ chọn một phần, lệnh từ chối; không lọc bớt kết quả rồi trình bày như lần chạy change-aware.

## Artifact mỗi lượt

Mỗi lượt có thư mục UTC timestamp + UUID, không ghi đè lượt trước:

| File | Nội dung |
|---|---|
| `tam.json`, `oam.json` | Snapshot đầu vào đã parse; không phải bản sao nguyên byte của file gốc |
| `baseline-tam.json` | TAM baseline nếu được truyền vào |
| `logical-plan.json` | Quan hệ cần đo, graph, lý do, hash TAM và manifest |
| `report.json` | Kết quả đối chiếu chi tiết và phạm vi offline |
| `report.md` | Bảng báo cáo dễ đọc, ghi rõ không chạy probe runtime |
| `run.json` | Mã lượt chạy, UTC timestamp, strategy, exit code và SHA-256 của artifact |

`run.json` được ghi cuối. Nếu file thiếu, không đọc được JSON hoặc không có `complete: true`, không coi bộ artifact đã ghi xong. Nếu lỗi ghi, giữ phần đã ghi để kiểm tra; không tự xóa dữ liệu.

## Điều kiện kiểm tra và exit code

- Kiểm tra TAM, lập kế hoạch rồi validate OAM theo hợp đồng hiện có.
- OAM phải gắn đúng hash TAM và đúng strategy được yêu cầu.
- Relation có trong OAM nhưng ngoài LogicalProbePlan là lỗi đầu vào.
- Relation được chọn nhưng chưa có mẫu đo vẫn là untested/inconclusive theo comparator.
- Relation bị Planner bỏ qua không trở thành match. Vẫn so sánh trên toàn TAM, không âm thầm thu nhỏ mẫu số hoặc nới điều kiện pass.

| Exit | Ý nghĩa |
|---|---|
| 0 | Dữ liệu cung cấp khớp toàn TAM theo declared plan, phạm vi offline |
| 1 | Có over-permission hoặc under-permission |
| 2 | Đầu vào/hợp đồng không hợp lệ hoặc không ghi được artifact |
| 3 | Chưa đủ quan sát để kết luận và chưa phát hiện drift |

Kế hoạch rỗng với OAM rỗng trả exit 3. Nếu đã có drift nhưng còn relation thiếu dữ liệu, comparator vẫn trả exit 1 và ghi rõ độ phủ.

## Giới hạn cần xử lý trước khi nối runtime

1. OAM v1alpha1 ràng buộc TAM, chưa ràng buộc hash manifest hoặc digest LogicalProbePlan. Đúng relation/strategy không chứng minh mẫu đo được tạo từ đúng revision policy. Báo cáo nêu rõ giới hạn này.
2. Bộ probe phải tự giải UID/IP và danh tính nguồn thực tế, kiểm tra readiness/listener/policy, thu attempts và bằng chứng. Không tự điền checks để làm OAM hợp lệ.
3. Lệnh không xác minh chữ ký hoặc nguồn gốc OAM, không phân biệt được fixture với kết quả thật chỉ từ nội dung. Mọi lượt đều ghi `executionMode: offline-replay`, `runtimeExecuted: false`.
4. Manifest trước/sau không được sao chép vào artifact vì có thể chứa dữ liệu ngoài phạm vi báo cáo; chỉ giữ hash trong plan. Muốn tái lập phần lập kế hoạch phải giữ snapshot hoặc revision tương ứng bên ngoài thư mục lượt chạy.
5. Cần nối mã probe, hợp đồng revision và cơ chế cleanup trước khi coi đây là bộ điều phối runtime hoàn chỉnh. Việc này phụ thuộc đầu ra probe/readiness của Việt.

## Kiểm chứng

Đã chạy đạt 75 unit test, gồm 65 test trước đó và 10 test điều phối mới. Test bao phủ pass/drift/invalid/inconclusive, thiếu relation, OAM ngoài kế hoạch, sai strategy/hash TAM, hash artifact, giữ nguyên đầu vào, không ghi đè lượt cũ và lỗi đường dẫn.

Lỗi môi trường `desktop.ini` trong thư mục schema tái xuất hiện và đã được chuyển ra thư mục sao lưu trong `.venv`. Đây là xử lý tạm thời; nên chuyển môi trường Python ra ngoài thư mục đồng bộ khi chuẩn hóa môi trường phát triển.
