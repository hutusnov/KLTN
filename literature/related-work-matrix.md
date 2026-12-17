# Ma trận công trình liên quan đến NetPolGuard

Rút gọn ngày 02/10/2026 từ lần rà soát 28/09/2026. Mục tiêu: xác định công trình đã làm gì và phần cần đánh giá ở NetPolGuard. **Trang là trang PDF tính từ 1.** Cột “Liên hệ” là diễn giải của nhóm; các mô tả công trình có vị trí nguồn đi kèm. “Chưa xác minh” không có nghĩa tính năng không tồn tại.

## 1. Phương pháp và phạm vi

| Công trình | Vấn đề, phương pháp và đầu vào | Tĩnh/runtime, oracle và probing |
|---|---|---|
| **P1 NPV** | Tăng tốc kiểm chứng policy/Pod/namespace bằng bitmask và ma trận. [§III–V, tr. 4–8] | Mô hình cấu hình, có cập nhật; oracle là thuộc tính/reachability. Chưa có bằng chứng probe kết nối trong phần dẫn. [§V, tr. 7–8; §VI.E, tr. 10] |
| **P2 Inside Job** | Phát hiện lỗi mạng từ YAML và trạng thái ứng dụng. [§3, tr. 5–9; §4.2, tr. 10] | Kết hợp tĩnh/runtime, khảo sát endpoint; oracle là luật lỗi và chênh lệch khai báo–thực tế. [§4.2–4.3, tr. 10–12] |
| **P3 KUBETEUS** | Sinh policy từ intent ngôn ngữ tự nhiên và thông tin cụm, dùng NLP/LLM. [§IV, tr. 4–6] | Kiểm tra cấu hình/trạng thái, có minh họa log mạng; chưa xác minh full-matrix probing. Oracle gồm intent và policy tham chiếu. [§IV.C, tr. 6; §V.C–D, tr. 7–9] |
| **P4 Configuration Defects** | Phân loại lỗi từ repository, đánh giá công cụ tĩnh. [§3–5, tr. 2–11] | Lỗi/nhãn thủ công làm chuẩn. Không đánh giá probe kết nối; “Probing” là health check. [§3.2.1, tr. 5; §5, tr. 7–8] |
| **P5 Intent-Driven Isolation** | Kiểm tra/hợp nhất intent nguồn–đích, selector, cổng rồi sinh NetworkPolicy. [§4–5, tr. 12–24] | Oracle là ràng buộc intent; controller triển khai policy. Chưa thấy ma trận đo kết nối chủ động trong đánh giá. [§6–7, tr. 24–36] |
| **P6 Helm + LLM** | LLM sửa YAML render từ Helm theo cảnh báo scanner, sau đó quét lại/review. [§4, tr. 8–16; §6–7, tr. 19–29] | Đánh giá tĩnh, không triển khai chart; oracle là scanner và review thủ công. [§6.3, tr. 20; §9, tr. 30] |
| **P7 Kubesonde** | Phân tích kết nối microservice; probe trong network namespace Pod nguồn. [§2.3, tr. 3] | Runtime, hỗ trợ kỳ vọng allow/deny và tái thăm dò. [§2.4–2.5, tr. 4] |
| **P8a Kano / P9 Verikube** | Kiểm chứng policy container bằng mô hình và cập nhật; Verikube dùng graph/SMT cho policy Cilium. [P8a §IV–V, tr. 4–7; P9 §3, tr. 2–3] | Kiểm chứng cấu hình/constraints; chưa xác minh runtime probing trong phần dẫn. [Cùng vị trí nguồn] |
| **L1 illuminatio** | Sinh test từ NetworkPolicy, đề xuất tập đại diện; executor nhận test YAML riêng. [§3.1–3.4, tr. 30–35] | Runtime trong network namespace nguồn; có reachability/non-reachability. Không đồng nhất mọi test với oracle nghiệp vụ độc lập. [§3.3.2, tr. 33–34; §4.4, tr. 41–45] |
| **P10 ATPG** | Mô hình cấu hình/topology mạng; chọn gói đại diện và giảm tập bằng greedy set cover. [§4.1, tr. 4–5; §6.1, tr. 7] | Gửi gói thực, kiểm tra forwarding/drop; đối chiếu hành vi với cấu hình. [Hình 1, tr. 2; §5.1, §6.2, tr. 7] |

## 2. Đánh giá, CI/CD và liên hệ với NetPolGuard

| Công trình | Đánh giá và bằng chứng CI/CD | Liên hệ với NetPolGuard — diễn giải |
|---|---|---|
| **P1** | Đo thời gian/bộ nhớ trên mô hình sinh và cập nhật; chưa xác minh PR gate. [§VI, tr. 8–11] | Cập nhật mô hình nhanh không tự chứng minh giảm probe runtime mà giữ recall. |
| **P2** | 634 lỗi mạng trên 287 ứng dụng; tự động triển khai/phân tích, chưa xác minh PR gate theo TAM. [§4.2–4.3, tr. 10–12] | Gần bài toán runtime; cần oracle ứng dụng và ground truth độc lập. Không gọi toàn bộ lỗi mạng là lỗi NetworkPolicy. Giới hạn ground truth/UDP do tác giả nêu ở §6.2, tr. 16–17. |
| **P3** | Đánh giá trên ba ứng dụng, chất lượng sinh policy và ví dụ thực thi; chưa xác minh regression PR gate. [§V, tr. 6–9] | Sinh policy theo intent khác đánh giá hồi quy của policy đã thay đổi. |
| **P4** | Đánh giá tám công cụ tĩnh; không có đánh giá runtime trong phạm vi nghiên cứu. [§5, tr. 7–11] | Cơ sở xây nhóm lỗi, không dùng số liệu này làm độ chính xác runtime của NetPolGuard. |
| **P5** | Use case triển khai và đo thuật toán; chưa xác minh PR regression gate. [§7, tr. 28–36] | Intent tường minh đã có tiền lệ; cần làm rõ đánh giá runtime sau thay đổi. |
| **P6** | Quét lại và review kết quả sửa, không chạy chart trên cụm. [§6–7, tr. 19–29; §9, tr. 30] | Hết cảnh báo không chứng minh khôi phục kết nối; RQ3 cần kiểm chứng bằng TAM/OAM. |
| **P7** | Trình bày công cụ/use case runtime. [§3, tr. 5–6] Chưa xác minh PR gate trong phần dẫn. | Đối chứng gần về probing/kỳ vọng. Pod probe riêng của NetPolGuard phải kiểm tra tính đại diện nguồn. |
| **P8a/P9** | Đo hiệu năng kiểm chứng mô hình; chưa xác minh PR probing. [P8a §V, tr. 6–7; P9 §4, tr. 3–4] | Tham khảo phân tích thay đổi; không đồng nhất với phép đo hồi quy runtime. |
| **L1** | 12 kịch bản, 34 ca kiểm thử. Ở kịch bản 12, việc chặn lưu lượng đi ra làm lỗi phân giải tên. Tác giả đề xuất cải thiện độ ổn định để dùng trong CI. [§5.1, tr. 46–52, nhất là [tr. 52](papers/illuminatio-thesis-2018.pdf#page=52), §6, tr. 61] | NetPolGuard đo trực tiếp tới IP Pod nên không xác nhận DNS hay đường đi qua Service. [Thử nghiệm về điều kiện phân loại](../docs/experiments/rq1-replay.md#phân-loại-khi-bằng-chứng-thăm-dò-thay-đổi) chỉ kiểm tra cách xử lý kết quả TCP. |
| **P10** | So tập probe giảm với all-pairs; nêu lỗi có thể bỏ sót. Chưa xác minh PR gate. [§7.4, tr. 10; §8, tr. 11] | Giảm probe không tự thân là mới; cần đo đánh đổi chi phí/recall trong Kubernetes. |

**Nguồn công cụ cần đối chiếu thêm:** Cyclonus có test nhiều bước và CI; NetAssert có kỳ vọng khai báo riêng; KEP-1611 có ma trận expected/observed. Vì vậy không tuyên bố intent, TAM/OAM, probing hoặc CI tự thân là mới. Nguồn: [Cyclonus — Understanding a test case / truth tables](https://github.com/mattfenwick/cyclonus/blob/12f646fbd7d348dedb538e4bb7f076e4d927d7a6/docs/test-runs.md), [Kubernetes — Results](https://kubernetes.io/blog/2021/04/20/defining-networkpolicy-conformance-cni-providers/#results), [NetAssert — test-cases.yaml](https://github.com/controlplaneio/netassert/blob/b320654a469918bd326bbf0da09c02337f0a7915/e2e/manifests/test-cases.yaml), [KEP-1611 — Goals / Implementation History](https://www.kubernetes.dev/resources/keps/1611/). Đây là tài liệu upstream, không thay thế đánh giá độc lập.

**Đối chứng phần mềm bổ sung.** [NP-Guard netpol-analyzer v1.4.4](https://github.com/np-guard/netpol-analyzer/blob/v1.4.4/README.md#list-command) liệt kê kết nối được phép từ cấu hình (List command) và so sánh hai thư mục cấu hình (Diff command). Nhóm dùng list trên từng phiên bản, sau đó đối chiếu với TAM. Trong [18 ca đã đo](../docs/experiments/npguard-comparison.md), phân tích tĩnh và toàn ma trận cho cùng tập sai lệch trên 47/48 quan hệ có thể đối chiếu. Chưa có bằng chứng thăm dò phát hiện thêm lỗi trên tập này.

## 3. Trọng tâm phù hợp với NetPolGuard

1. **RQ1:** phát hiện đúng over/under-permission theo TAM, đánh giá bằng mutation có ground truth độc lập.
2. **RQ2:** chọn quan hệ cần probe từ thay đổi manifest/policy; đo số probe, thời gian và hồi quy bị bỏ sót so với full-matrix.
3. **RQ3:** kiểm chứng bản vá bằng runtime, so với phương pháp theo quy tắc; không chỉ kiểm tra YAML hoặc hết cảnh báo.

Trong các nguồn đã rà soát, chưa tìm thấy đánh giá trực tiếp toàn bộ đánh đổi ở RQ2 trong ngữ cảnh trên. Đây là kết luận giới hạn theo corpus, không phải bằng chứng rằng không tồn tại công trình tương tự. Khác biệt kiến trúc hoặc tích hợp nhiều chức năng không tự chứng minh tính mới.

**Cách diễn giải khi đối chiếu kết quả.** Kubesonde đã hỗ trợ kỳ vọng kết nối và thăm dò lại [P7, §2.4–2.5, tr. 4]. ATPG đã nghiên cứu giảm tập gói kiểm thử [P10, §4.1, tr. 4–5]. Vì vậy, câu hỏi thực nghiệm của nhóm là khi chính sách Kubernetes thay đổi, chọn một phần quan hệ trong TAM tiết kiệm bao nhiêu và bỏ sót sai lệch nào so với kiểm tra toàn TAM bằng cùng bộ thăm dò. [Bảng đối chiếu thiết kế và bằng chứng](../research-design/evidence-scope.md) phân biệt kết quả đã đo với phần còn phải kiểm chứng. Nhóm chưa so sánh hiệu năng trực tiếp với các công trình trên.

## 4. Thư mục nguồn và giới hạn

| ID | Công trình / nơi công bố / năm | DOI |
|---|---|---|
| P1 | NPV: Fast Network Policy Verification for Cloud-Native Networking — IEEE ICDCS 2024 | 10.1109/ICDCS60910.2024.00050 |
| P2 | Inside Job: Defending Kubernetes Clusters Against Network Misconfigurations — PACM Networking / CoNEXT 2025 | 10.1145/3749220 |
| P3 | KUBETEUS: An Intelligent Network Policy Generation Framework for Containers — IEEE INFOCOM 2025 | 10.1109/INFOCOM55648.2025.11044592 |
| P4 | Configuration Defects in Kubernetes — IEEE TSE 2026 | 10.1109/TSE.2026.3659785 |
| P5 | Intent-Driven Network Isolation for the Cloud Computing Continuum — JNSM 34:6, 2026; online 2025 | 10.1007/s10922-025-09986-1 |
| P6 | Analyzing and mitigating (with LLMs) the security misconfigurations of Helm charts from Artifact Hub — EMSE 30:132, 2025 | 10.1007/s10664-025-10688-0 |
| P7 | Analyzing Microservice Connectivity with Kubesonde — ESEC/FSE 2023 | 10.1145/3611643.3613899 |
| P8a | Kano: Efficient Container Network Policy Verification — IEEE HOTI 2020 | 10.1109/HOTI51249.2020.00024 |
| P9 | Verikube: Automatic and Efficient Verification for Container Network Policies — IEICE TIS 2022 | 10.1587/transinf.2022EDL8046 |
| P10 | Automatic Test Packet Generation — ACM CoNEXT 2012 | 10.1145/2413176.2413205 |
| L1 | Design and implementation of a framework for validating kubernetes policies through automatic test generation — M. Bischoff, luận văn thạc sĩ HdM Stuttgart 2018 | Chưa xác minh DOI |

Trích P4 dùng bản cục bộ 16 trang; bản tác giả P4b có số trang khác. P7 có một trang bìa repository. Kano TNSM 2023 (P8b) chỉ xác minh metadata, không dùng làm bằng chứng tính năng. Không gán kết quả giữa các phiên bản.

[Bằng chứng chi tiết và liên kết PDF](notes/related-work-evidence-2026-09-28.md) giữ tác giả, phiên bản nguồn, trích dẫn mở rộng, T1–T5 và đặc tả K1. [Nhật ký tìm kiếm](notes/search-log-2026-09-28.md) ghi truy vấn và giới hạn lựa chọn tài liệu. Khảo sát ban đầu không chạy lại các công cụ. Đối chứng NP-Guard được thực hiện riêng ngày 17/12/2026.
