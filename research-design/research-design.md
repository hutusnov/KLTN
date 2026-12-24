# Thiết kế nghiên cứu NetPolGuard

Cập nhật trình bày: 02/10/2026. Đây là phương pháp và tiêu chí đánh giá, chưa phải kết quả thực nghiệm. [Bản chi tiết](research-design-details-2026-09-28.md) giữ quy trình, cỡ mẫu và cách phân tích đã đề xuất; bản rút gọn không thay đổi các quyết định đó.

Xem [đối chiếu kế hoạch và bằng chứng thực nghiệm](evidence-scope.md) để phân biệt các ngưỡng ban đầu với kết quả sơ bộ.

## 1. Bài toán và trọng tâm

**TAM → kiểm tra đầu vào → triển khai/chờ sẵn sàng → thăm dò → OAM → so sánh → báo cáo/CI.** TAM là kỳ vọng do nhà phát triển khai báo; OAM là quan sát. Full-matrix là chiến lược tham chiếu, không phải ground truth. [Phân tích bổ sung RQ1](../docs/experiments/intent-reference.md) giữ nguyên OAM và thay chuẩn đối chiếu giữa TAM, quyền theo chính sách nền và quyền theo chính sách sau thay đổi. Kết quả này không dùng để xác lập nhãn.

**Khoảng trống trong phạm vi khảo sát.** illuminatio sinh ca từ các chính sách hiện hành [L1, §3.3, tr. 32]. Kubesonde cho phép khai báo kỳ vọng và thăm dò lại điểm cuối [P7, Hình 2b và §2.4, tr. 4]. NPV cập nhật mô hình [P1, §VI.E, tr. 10]. ATPG xem xét cả giảm số gói kiểm thử và nguy cơ bỏ sót [P10, §4.1.1, tr. 5 và §8.2, tr. 11]. Trong các nguồn đã rà soát, nhóm chưa xác định được đánh giá trực tiếp câu hỏi sau. Khi một cấu hình Kubernetes thay đổi, việc chỉ thăm dò các quan hệ TAM được dự đoán chịu ảnh hưởng tiết kiệm bao nhiêu thời gian và bỏ sót những sai lệch nào so với kiểm tra toàn ma trận? Đây là câu hỏi của RQ2. RQ1 đánh giá riêng độ chính xác so với nhãn độc lập. Xem [ma trận công trình và nguồn gốc](../literature/related-work-matrix.md).

Đóng góp dự kiến: nguyên mẫu có thể tái lập; bằng chứng đánh đổi chi phí–khả năng phát hiện của heuristic; đánh giá bản vá sau kiểm chứng runtime. Chưa coi các đóng góp này là tính mới đã được chứng minh.

## 2. RQ, giả thuyết và mục tiêu đề cương

| RQ | Câu hỏi | Đánh giá |
|---|---|---|
| **RQ1 — Độ chính xác** | Phát hiện và phân loại sai lệch chính xác đến đâu so với nhãn độc lập? | Precision, Recall, F1, FPR; match/over/under theo nhóm mutation và ứng dụng |
| **RQ2 — Chi phí và bỏ sót** | Change-aware giảm chi phí bao nhiêu và mất khả năng phát hiện nào so với full-matrix? | Số lần kết nối, thời gian, tỷ lệ giảm, chênh lệch recall, fallback; cùng case và cấu hình |
| **RQ3 — Khắc phục** | AI tạo bản vá hợp lệ, khôi phục TAM và không thêm sai lệch hiệu quả đến đâu so với rule-based? | YAML hợp lệ → API chấp nhận → sửa lỗi mục tiêu → toàn TAM khớp; tỷ lệ đạt đủ các bước |

RQ1/RQ2 là cốt lõi; RQ3 hỗ trợ. Chất lượng lời giải thích được minh họa riêng, không suy ra từ tỷ lệ sửa lỗi.

**Giả thuyết định trước của nhóm:** H1 precision/recall ≥ 0,95 và FPR ≤ 0,05; H2 median số probe giảm ≥ 30%, median thời gian tổng giảm, recall giảm không quá 5 điểm phần trăm; H3 AI có tỷ lệ bản vá được xác minh thành công cao hơn rule-based trên tập chung. Đây là mục tiêu kiểm chứng, không phải kết quả hoặc ngưỡng lấy từ paper. Giữ cách xét khoảng tin cậy/bác bỏ tại bản chi tiết §3, §9; không đổi ngưỡng sau khi thấy kết quả.

| Mục tiêu đề cương | Vai trò |
|---|---|
| MT1: TAM/OAM | Nền tảng dữ liệu cho RQ1/RQ2 |
| MT2: phát hiện, hai chiến lược, CI/CD | RQ1/RQ2; CI/CD được nghiệm thu chức năng riêng |
| MT3: bộ chuẩn đột biến có nhãn | Cung cấp ca và ground truth độc lập |
| MT4: AI giải thích/đề xuất bản vá được kiểm chứng | RQ3 |

## 3. Phạm vi và nguyên tắc

- NetworkPolicy chuẩn ở L3/L4; Cilium là CNI chính. TCP là trọng tâm; UDP chỉ với responder/đối chứng. Không suy rộng sang L7, mọi CNI hoặc mọi ngữ cảnh mạng.
- TeaStore, Online Boutique, Train Ticket; cấu hình thí nghiệm khoảng 10–15, 25–35, 50–80 Pod ứng dụng, không phải quy mô mặc định của dự án gốc.
- NC Cloud/OpenStack: cụm cố định 1 control-plane + 3 worker; runner riêng, cụm tạm cho PR. Tài nguyên đề cương là kế hoạch; phiên bản/cấu hình thực tế phải ghi khi triển khai. Không chạy benchmark lớn cho mọi PR.
- Pod probe chuyên dụng phải được kiểm tra danh tính nguồn và tác động tới endpoint ứng dụng. Chỉ đo khi readiness/listener/policy đủ điều kiện; ghi timeout/retry. HTTP 5xx, lỗi DNS/listener và dữ liệu thiếu không tự động thành lỗi policy.
- Change-aware là heuristic có thể bỏ sót; ghi lựa chọn và fallback full-matrix. Quan hệ chưa đo không được coi là match. AI không quyết định CI, tự merge hoặc sửa production.

## 4. Thí nghiệm

| Mã | Thực hiện | Bằng chứng cần thu |
|---|---|---|
| **E0 — Phép đo** | Fixture nhỏ; nguồn thật/probe; lỗi readiness/listener; cùng/khác node | Tính đại diện, lý do chưa kết luận, cấu hình đo được chốt |
| **E1 — RQ1** | Full-matrix trên mutation có nhãn độc lập; reset baseline | Confusion matrix, metric theo nhóm/app, raw OAM |
| **E2 — RQ2** | Full-matrix/change-aware cùng case; thêm heuristic tác động trực tiếp để đối chiếu | Probe count, thời gian, recall bị mất, fallback, ảnh hưởng quy mô |
| **E3 — CI/CD** | PR mẫu: không đổi hành vi, over, under, dữ liệu sai, lỗi hạ tầng | Exit code, trạng thái pipeline, artifact, cleanup; không pass khi chưa đủ kết luận |
| **E4 — RQ3** | AI/rule-based cùng thông tin; bản vá đầu tiên; kiểm chứng toàn TAM trong môi trường cô lập | Tỷ lệ đạt từng bước/toàn bộ, latency, thất bại; người dùng duyệt sau xác minh |

Baseline chỉ được nhận sau khi ứng dụng hoạt động, TAM/policy được review và full-matrix khớp TAM qua các lần xác nhận. Không tự sinh baseline policy từ TAM hoặc sửa TAM để ép đạt.

**Điều chỉnh RQ1 sau thu thập dữ liệu, ngày 24/12/2026.** Đề cương trang 7–9 yêu cầu nhãn biết trước và đối chứng. Với 18 ca EC2, dùng nhãn có trước phép đo, kiểm tra lại theo ngữ nghĩa chính sách và đối chiếu NP-Guard. Sự độc lập ở đây là độc lập với đầu ra của bộ phát hiện. Hai phiếu là bằng chứng bổ sung. Không dùng mức đồng thuận để suy ra độ đúng. Xem [đối chiếu và phần cần xác nhận](rq1-reference.md).

Mutation cần nguồn/rationale, điều kiện áp dụng, cấu hình trước/sau và quan hệ bị ảnh hưởng. Nhãn được xác lập trước khi chạy NetPolGuard, kiểm tra độc lập; không lấy output full-matrix làm ground truth của RQ1. Tách case gây thay đổi, không có tác động, bị API từ chối và chưa kết luận.

Kế hoạch mẫu/lặp giữ tại bản chi tiết §8: tách pilot và đánh giá chính; mục tiêu tối đa 270 case nền nếu khả thi; E1 ba lần/case; E2 tập con phân tầng với mười lần lặp cặp; E4 mục tiêu 30 case. Đây là kế hoạch, không phải số case đã có. Điều chỉnh phải có lý do trước đánh giá chính.

## 5. Cách phân tích và giới hạn

- Precision = TP/(TP+FP); Recall = TP/(TP+FN); F1 = 2TP/(2TP+FP+FN); FPR = FP/(FP+TN). Đánh giá ở mức quan hệ, báo riêng lỗi phân loại over/under.
- Recall change-aware xét cả quan hệ bị bỏ qua; drift bị bỏ qua tính là chưa phát hiện. Báo coverage, tỷ lệ chưa kết luận và mẫu số; không loại ca khó. Mẫu số 0 ghi N/A.
- Giảm chi phí = 100 × (chi phí full − chi phí change)/chi phí full. Đếm cả retry; tách planning/chờ/probe/toàn pipeline. Giảm probe không tự chứng minh giảm thời gian.
- Chấm bản vá trên toàn bộ case được giao, kể cả timeout/không có output. Không sửa TAM để né lỗi. Không thêm sai lệch chỉ được kết luận trong TAM đã kiểm chứng.
- Rủi ro chính: TAM thiếu/sai; nhãn vòng tròn; probe khác nguồn thật; nhiễu hội tụ; mutation chưa đại diện lỗi thực tế; giới hạn một CNI/cụm; khác biệt ứng dụng bị nhầm với ảnh hưởng quy mô.

Mỗi run lưu timestamp, commit, phiên bản/cấu hình, TAM/policy/mutation, chiến lược, timeout/retry, raw samples/OAM/report và log. Không ghi đè raw; kết quả tổng hợp phải tạo lại được. Chỉ đánh giá chính khi E0 đạt, baseline/ground truth được review và tập ca/cấu hình đã đóng băng.

[Đối chiếu hướng nghiên cứu, bằng chứng và điều kiện kết luận](dinh-huong-va-bang-chung.md)
