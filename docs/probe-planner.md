# Job 3.2 — Probe Planner và dependency graph

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Ngày: 08/10/2026. Sprint tuần 5–6.

Cập nhật 14/11/2026: Planner đã được tích hợp vào CLI/runtime trên `main`; experiment runner hỗ trợ hai chiến lược trong bản bổ sung local, chưa được xuất bản cùng đợt docs này. Những mô tả “chưa tích hợp” bên dưới phản ánh thời điểm viết ban đầu. [Kết quả Sprint 6](sprint-6/README.md) ghi nhận sáu cặp ca thực nghiệm; heuristic chọn toàn bộ relation trong các ca này nên số probe giảm 0%. Demo tĩnh không thay thế kết quả runtime. Xem [hồ sơ đồng bộ](sprint-6/cap-nhat-main-20261114.md).

Tích hợp fixture tuần 5–6: [bộ mutation](mutation-operators.md) và [ground-truth cases](ground-truth-cases.md) dùng nguyên TAM v1alpha1 và manifest trước/sau. Kết quả đối chiếu từng kế hoạch được dẫn tại [hồ sơ Sprint 3](sprint-3/README.md); kiểm tra tĩnh không thay thế kết quả chạy detector.

## Đã hiện thực

`TAM + manifest trước/sau → Change Analyzer → graph → kế hoạch relation → bộ probe runtime (chưa tích hợp)`.

Lệnh `plan-probes` tạo `LogicalProbePlan` bằng JSON, gồm relation cần đo, lý do chọn, relation bị bỏ qua, hash TAM/manifest và graph để kiểm tra liên hệ giữa tài nguyên. Hai chế độ:

- `full-matrix`: chọn toàn bộ relation TAM, bao gồm cả expected deny và UDP.
- `change-aware`: heuristic `namespace-endpoints-v1`, kế thừa phạm vi rộng từ Job 3.1. Chọn relation nếu nguồn **hoặc** đích thuộc namespace bị ảnh hưởng. Không chỉ chọn các kết nối nội bộ cùng namespace.

Không cần cluster để chạy bước lập kế hoạch. Không thay đổi cách comparator đánh giá kết quả hiện tại.

## Cách chạy demo

Tại thư mục gốc KLTN:

```powershell
.\.venv\Scripts\python.exe -m netpolguard plan-probes --tam examples/planner/tam.yaml --strategy full-matrix
.\.venv\Scripts\python.exe -m netpolguard plan-probes --tam examples/planner/tam.yaml --strategy change-aware --baseline-tam examples/planner/tam.yaml --before examples/changes/before.yaml --after examples/changes/after.yaml
```

Fixture có bốn quan hệ. Policy trong namespace shop đổi cổng 8080 thành 8081:

| Quan hệ | Full | Change-aware | Giải thích |
|---|---|---|---|
| frontend → backend | Chọn | Chọn | Cả hai đầu ở shop |
| backend → database | Chọn | Chọn | Nguồn ở shop |
| database → frontend | Chọn | Chọn | Đích ở shop; expected deny vẫn phải thử |
| batch → database | Chọn | Bỏ qua | Không đầu nào ở shop |

Kế hoạch giảm từ 4 xuống 3 relation, tương ứng **25% số relation dự kiến** trong ví dụ tổng hợp. Đây không phải kết quả giảm thời gian chạy, số probe thực tế hoặc bằng chứng duy trì recall. Một relation có thể cần nhiều probe khi có nhiều Pod/replica.

## Quy tắc mở rộng và fallback

| Tình huống | Hành vi |
|---|---|
| Policy, workload, service thay đổi | Chọn mọi relation chạm namespace cũ/mới |
| Selector rỗng/rộng hoặc matchExpressions thay đổi | Vẫn giữ phạm vi toàn namespace, không thu hẹp theo nhãn |
| Namespace hoặc tài nguyên/API chưa hỗ trợ thay đổi | Chọn toàn bộ TAM; lý do xuất ở mỗi relation |
| Thiếu baseline TAM hoặc hash TAM khác baseline | Chọn toàn bộ; `fallbackReason` ghi nguyên nhân |
| Không có thay đổi, TAM không đổi | Danh sách chọn rỗng; mọi relation bị bỏ qua vẫn chưa được kiểm thử |
| TAM không hợp lệ hoặc thiếu một phía manifest | Exit 2, không xuất kế hoạch thành công |

`--baseline-tam` là bản TAM gắn với baseline trước đó. Truyền cùng file trong demo chỉ minh họa TAM không đổi; không chứng minh baseline đã được kiểm chứng. Trong thực nghiệm, phải giữ bản TAM cùng revision baseline thực sự. Ngay cả sửa mô tả hoặc đảo thứ tự mảng TAM cũng có thể đổi hash và dẫn đến chọn toàn bộ.

## Graph có gì?

- Node: namespace, workload khai báo trong TAM, nhãn TAM, relation, tài nguyên manifest ở mỗi snapshot và selector.
- Cạnh `contains-workload → source-of/destination-of` được duyệt để tìm relation chạm namespace ảnh hưởng.
- Cạnh `manifest-for` nối tài nguyên cùng kind/namespace/name với workload TAM.
- Service selector, policy podSelector và namespaceSelector giữ nguyên biểu thức, vị trí và snapshot trước/sau. Các cạnh `candidate-*` chỉ biểu diễn phạm vi ứng viên, **không khẳng định selector khớp**.
- Peer podSelector có thể kết hợp namespaceSelector nên phạm vi ứng viên được mở rộng tới các namespace TAM. Đường dẫn giữ vị trí trong rule, không biến từng selector thành một luật allow độc lập.

Phiên bản này chưa đánh giá biểu thức selector để giảm sâu hơn trong cùng namespace, chưa giải Service thành endpoint và chưa dựng đồ thị luồng gọi nghiệp vụ. Đó là giới hạn rõ ràng của mức tối ưu hiện tại, không phải bảo đảm soundness.

## Đọc output và nối với OAM

| Trường | Ý nghĩa |
|---|---|
| `tamSha256`, `baselineTamSha256`, `manifestDigests` | Truy vết các đầu vào đã dùng |
| `selectedRelations` | Danh tính workload khai báo, cổng, giao thức, expected và lý do chọn |
| `omittedRelationIds` | Relation không được chọn, không phải match |
| `summary.plannedRelationReductionPercent` | Mức giảm relation trong kế hoạch |
| `graph` | Các node/cạnh có thứ tự ổn định |
| `executionStatus: not-run` | Chưa thực hiện thăm dò |
| `ciVerdict: not-evaluated` | Chưa đủ dữ liệu kết luận CI |

Exit 0 chỉ nghĩa lập kế hoạch thành công. Không lấy exit code này làm CI pass. Kế hoạch rỗng cũng không phải bằng chứng toàn TAM đúng.

Đây không phải `OAM.plan`: producer runtime còn phải giải quyết UID/IP thật của nguồn và đích, tạo Pod probe đúng ngữ cảnh, kiểm tra readiness/listener/policy, thu attempts rồi xuất OAM. Không tự điền UID/IP hoặc checks để làm dữ liệu giả trông như kết quả runtime. Bộ comparator hiện tại vẫn giữ relation không đo ở trạng thái untested; Job 3.2 không nới điều kiện CI.

## Kiểm chứng và giới hạn môi trường

Test bao phủ chọn cả hai hướng liên namespace, policy bị xóa/chuyển namespace, selector rộng, thay đổi nhãn/service, tài nguyên chưa hỗ trợ, đổi TAM, kế hoạch rỗng, tính toàn vẹn graph, bảo toàn đầu vào, đầu vào lỗi và CLI. Đã chạy đạt 65 test (50 test hiện có + 15 test Planner). JSON demo và biên bản kiểm chứng nằm trong `results/probe-planner-20261008-044518/`.

Môi trường `.venv` hiện nằm trong thư mục có metadata Google Drive. File `desktop.ini` đã tái xuất hiện trong thư mục schema của thư viện và gây lỗi import; lần này các file đó được chuyển vào thư mục sao lưu trong `.venv`. Để tránh lặp lại, nên dựng môi trường Python ngoài thư mục đồng bộ khi chuẩn hóa máy phát triển/CI. Không sửa thư viện hoặc đổi phiên bản dependency trong Job 3.2.

## Cơ sở thiết kế

[Kubernetes Network Policies — The NetworkPolicy resource; Behavior of to and from selectors](https://kubernetes.io/docs/concepts/services-networking/network-policies/) mô tả lựa chọn Pod/namespace và kết hợp selector. [Labels and Selectors — Label selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) mô tả cú pháp selector. Truy cập 08/10/2026. Đây là nguồn đặc tả; quy tắc mở rộng theo namespace là quyết định thiết kế của nhóm, chưa có số liệu thực nghiệm xác nhận mức đánh đổi.

## Câu cập nhật sync-up

Đã hiện thực Probe Planner offline với hai chế độ full-matrix/change-aware và graph giải thích quan hệ giữa TAM, namespace, workload và selector. Demo tổng hợp chọn 3/4 relation khi policy trong shop thay đổi; chưa nối probe runtime nên chưa có số liệu thời gian hoặc recall. Bước tiếp theo là thống nhất hợp đồng producer runtime, sau đó tích hợp CLI/điều phối và testbed theo sprint.
