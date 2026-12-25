# Ma trận công trình liên quan đến NetPolGuard

Rút gọn ngày 02/10/2026 từ lần rà soát 28/09/2026. Mục tiêu: xác định công trình đã làm gì và phần cần đánh giá ở NetPolGuard. **Trang là trang PDF tính từ 1.** Cột “Liên hệ” là diễn giải của nhóm; các mô tả công trình có vị trí nguồn đi kèm. “Chưa xác minh” không có nghĩa tính năng không tồn tại.

## 1. Phương pháp và phạm vi

| Công trình | Vấn đề, phương pháp và đầu vào | Tĩnh/runtime, oracle và probing |
|---|---|---|
| **P1 NPV** | Tăng tốc kiểm chứng policy/Pod/namespace bằng bitmask và ma trận. [§III–V, tr. 4–8] | Mô hình cấu hình, có cập nhật; oracle là thuộc tính/reachability. Chưa có bằng chứng probe kết nối trong phần dẫn. [§V, tr. 7–8; §VI.E, tr. 10] |
| **P2 Inside Job** | Phát hiện lỗi mạng từ YAML và trạng thái ứng dụng. [§3, tr. 5–9; §4.2, tr. 10] | Kết hợp tĩnh/runtime, khảo sát endpoint; oracle là luật lỗi và chênh lệch khai báo–thực tế. [§4.2–4.3, tr. 10–12] |
| **P3 KUBETEUS** | Sinh policy từ intent ngôn ngữ tự nhiên và thông tin cụm, dùng NLP/LLM. [§IV, tr. 4–6] | Kiểm tra cấu hình/trạng thái, có minh họa log mạng; chưa xác minh full-matrix probing. Oracle gồm intent và policy tham chiếu. [§IV.C, tr. 6; §V.C–D, tr. 7–9] |
| **P4 Configuration Defects** | Phân loại lỗi cấu hình từ các dự án nguồn mở và đánh giá công cụ phân tích tĩnh. [P4b, §3.1–3.2, tr. 2–7 và §5.1, tr. 9–12] | “Probing” chỉ việc kiểm tra tình trạng hoạt động và mức sẵn sàng của bộ chứa. Không dùng nhóm này làm bằng chứng về lỗi kết nối giữa các Pod. [P4b, §3.2.1, tr. 6] |
| **P5 Intent-Driven Isolation** | Kiểm tra/hợp nhất intent nguồn–đích, selector, cổng rồi sinh NetworkPolicy. [§4–5, tr. 12–24] | Oracle là ràng buộc intent; controller triển khai policy. Chưa thấy ma trận đo kết nối chủ động trong đánh giá. [§6–7, tr. 24–36] |
| **P6 Helm + LLM** | LLM sửa YAML render từ Helm theo cảnh báo scanner, sau đó quét lại/review. [§4, tr. 8–16; §6–7, tr. 19–29] | Đánh giá tĩnh, không triển khai chart; oracle là scanner và review thủ công. [§6.3, tr. 20; §9, tr. 30] |
| **P7 Kubesonde** | Thăm dò từ không gian mạng của Pod nguồn. Theo dõi sự kiện Kubernetes và thay đổi cổng đang lắng nghe. [§2.3–2.4, tr. 3–4](papers/kubesonde-2023.pdf#page=3) | Có kỳ vọng cho phép hoặc từ chối. Thăm dò lại để phát hiện thay đổi khả năng kết nối và tránh kết luận sớm khi dịch vụ chưa sẵn sàng. [Hình 2b và §2.4–2.5, tr. 4](papers/kubesonde-2023.pdf#page=4) |
| **P8a Kano** | Tính ma trận khả năng kết nối. Ánh xạ hai chiều giữa chính sách và bộ chứa hỗ trợ cập nhật từng phần khi chính sách thay đổi. [Tr. 2](papers/kano-hoti-2020.pdf#page=2), [tr. 6](papers/kano-hoti-2020.pdf#page=6) | Người vận hành có thể khai báo ý định ngoài các ràng buộc định sẵn. Phạm vi kiểm chứng được thu hẹp theo phần cấu hình bị ảnh hưởng. [Tr. 2](papers/kano-hoti-2020.pdf#page=2) |
| **P9 Verikube** | Phân tích xung đột giữa các chính sách mạng Cilium. [Tr. 1–2](papers/verikube-2022.pdf#page=1) | Kiểm chứng mô hình bằng bộ giải SMT Yices2. [Tr. 1](papers/verikube-2022.pdf#page=1), [§3, tr. 2–3](papers/verikube-2022.pdf#page=2) |
| **L1 illuminatio** | Đề xuất chọn ca đại diện cho các quy tắc. Bản hiện thực đọc trực tiếp NetworkPolicy để sinh ca. [§3.1–3.3, tr. 30–32](papers/illuminatio-thesis-2018.pdf#page=30) | Tệp YAML biểu diễn cả kết nối được phép và bị cấm. Bộ thực thi kiểm tra từ không gian mạng nguồn. [§3.3.2–3.4, tr. 33–35](papers/illuminatio-thesis-2018.pdf#page=33), [§4.4, tr. 41–45](papers/illuminatio-thesis-2018.pdf#page=41) |
| **P10 ATPG** | Từ cấu hình và cấu trúc liên kết, chọn tập gói nhỏ để kiểm tra các quy tắc chuyển tiếp có thể đi qua, với ràng buộc về cổng và tiêu đề gói. Dùng thuật toán tham lam cho bài toán phủ tập. [§4.1.1, tr. 4–5](papers/atpg-conext-2012.pdf#page=4) | Gửi gói thực và đối chiếu hành vi chuyển tiếp hoặc loại bỏ với cấu hình. [Hình 1, tr. 2](papers/atpg-conext-2012.pdf#page=2), [§5.1 và §6.2, tr. 7](papers/atpg-conext-2012.pdf#page=7) |
| **P11 Yoo và Harman** | Khảo sát ba bài toán gồm rút gọn bộ thử, lựa chọn ca liên quan đến thay đổi và sắp thứ tự chạy. [Định nghĩa 1–3, PDF 3–4](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf#page=3) | Đơn vị phân tích là ca kiểm thử phần mềm. Khi lựa chọn theo thay đổi, tập con được xác định cho phiên bản đang xét. [PDF 4](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf#page=4) |
| **P11 Aayan và Ahmed** | Đề xuất bốn lớp kiểm tra trong GitOps gồm kiểm tra cấu hình, phân tích ngữ nghĩa ngoại tuyến, thử kết nối trên cụm và xác minh liên tục. [§7.1–7.4](https://www.preprints.org/manuscript/202611.1454) | Sau triển khai, tạo lưu lượng để đối chiếu kết nối thực tế với kết quả cho phép hoặc từ chối mong đợi [§7.3]. |
| **P12 Kim và cộng sự** | Đánh giá việc thực thi chính sách của các CNI trên cụm Kubernetes 1.30 gồm một nút điều khiển và hai nút làm việc. [§V.A, tr. 9–10](https://cclab.info/papers/2025_kim_access_cni.pdf#page=9) | Dùng netperf cho L3/L4, kiểm tra cả kết nối cùng nút và khác nút [§V.A, tr. 10]. |

## 2. Đánh giá, CI/CD và liên hệ với NetPolGuard

| Công trình | Đánh giá và bằng chứng CI/CD | Liên hệ với NetPolGuard — diễn giải |
|---|---|---|
| **P1** | Đo thời gian/bộ nhớ trên mô hình sinh và cập nhật; chưa xác minh PR gate. [§VI, tr. 8–11] | Cập nhật mô hình nhanh không tự chứng minh giảm probe runtime mà giữ recall. |
| **P2** | 634 lỗi mạng trên 287 ứng dụng; tự động triển khai/phân tích, chưa xác minh PR gate theo TAM. [§4.2–4.3, tr. 10–12] | Gần bài toán runtime; cần oracle ứng dụng và ground truth độc lập. Không gọi toàn bộ lỗi mạng là lỗi NetworkPolicy. Giới hạn ground truth/UDP do tác giả nêu ở §6.2, tr. 16–17. |
| **P3** | Đánh giá trên ba ứng dụng, chất lượng sinh policy và ví dụ thực thi; chưa xác minh regression PR gate. [§V, tr. 6–9] | Sinh policy theo intent khác đánh giá hồi quy của policy đã thay đổi. |
| **P4** | Nhóm tác giả chọn tám công cụ phân tích tĩnh. Cảnh báo Checkov về Pod thiếu NetworkPolicy nằm ngoài tập lỗi quan sát trực tiếp. [P4b, §5.1.1, tr. 9 và §5.1.2.3, tr. 12] | Phân biệt cảnh báo thực hành cấu hình với sai lệch kết nối đã đo. Xem [căn cứ của 18 ca RQ1](../docs/experiments/rq1-selector-transfer.md). |
| **P5** | Use case triển khai và đo thuật toán; chưa xác minh PR regression gate. [§7, tr. 28–36] | Intent tường minh đã có tiền lệ; cần làm rõ đánh giá runtime sau thay đổi. |
| **P6** | Quét lại và review kết quả sửa, không chạy chart trên cụm. [§6–7, tr. 19–29; §9, tr. 30] | Hết cảnh báo không chứng minh khôi phục kết nối; RQ3 cần kiểm chứng bằng TAM/OAM. |
| **P7** | Tác giả đo tài nguyên của các thành phần Kubesonde và so sánh với WordPress, Istio [Bảng 1, tr. 5](papers/kubesonde-2023.pdf#page=5). | Khi so sánh chi phí, cần phân biệt tài nguyên của thành phần giám sát với thời gian chạy một lượt kiểm thử. NetPolGuard dùng Pod thăm dò riêng nên phải kiểm tra khả năng đại diện cho nguồn. |
| **P8a** | Đo thời gian kiểm chứng khi thay đổi số Pod và số chính sách. [§VI, tr. 7](papers/kano-hoti-2020.pdf#page=7) | Cần phân biệt thời gian cập nhật mô hình với thời gian tạo Pod thăm dò và thử kết nối. |
| **P9** | So sánh hiệu năng với phần logic Kano do nhóm tác giả Verikube hiện thực lại từ bài báo. [§4, tr. 3–4](papers/verikube-2022.pdf#page=3) | Không dùng số đo này làm mốc thời gian cho kiểm thử trên cụm hoặc cho quy trình tích hợp liên tục. |
| **L1** | 12 kịch bản, 34 ca kiểm thử. Ở kịch bản 12, việc chặn lưu lượng đi ra làm lỗi phân giải tên. Tác giả đề xuất cải thiện độ ổn định để dùng trong CI. [§5.1, tr. 46–52, nhất là [tr. 52](papers/illuminatio-thesis-2018.pdf#page=52), §6, tr. 61] | NetPolGuard đo trực tiếp tới IP Pod nên không xác nhận DNS hay đường đi qua Service. [Thử nghiệm về điều kiện phân loại](../docs/experiments/rq1-replay.md#phân-loại-khi-bằng-chứng-thăm-dò-thay-đổi) chỉ kiểm tra cách xử lý kết quả TCP. |
| **P10** | So tập probe giảm với all-pairs; nêu lỗi có thể bỏ sót. Chưa xác minh PR gate. [§7.4, tr. 10; §8, tr. 11] | Giảm probe không tự thân là mới; cần đo đánh đổi chi phí/recall trong Kubernetes. |
| **P11** | Tổng quan phương pháp, gồm giả định giữ ổn định các yếu tố khác trong phép thử hồi quy có kiểm soát. [PDF 12](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf#page=12) | S2 chọn quan hệ cho từng thay đổi, vẫn giữ toàn bộ TAM. Cần kiểm tra cả thời gian và sai lệch bị bỏ sót. Không suy ra bảo đảm cho Kubernetes từ lý thuyết về thay đổi mã nguồn. |
| **P11** | Mô tả vị trí kiểm tra sau triển khai trong GitOps. Tác giả chưa hiện thực hoặc đánh giá thực nghiệm khung này [§7.3, §9]. | Đã có đề xuất kiểm tra kết nối trong GitOps. RQ1 cần bằng chứng từ các lỗi biết trước, RQ2 cần so sánh hai chiến lược trên cùng ca. |
| **P12** | So sánh thông lượng và độ trễ trước và sau khi áp dụng chính sách L3 [Hình 9, tr. 10]. Chưa xác minh tích hợp CI/CD. | Độ trễ mạng và thời gian chạy bộ kiểm thử là hai đại lượng khác nhau. Khi diễn giải RQ2 cần ghi rõ CNI và cách bố trí nút. |

**Nguồn công cụ cần đối chiếu thêm:** Cyclonus có test nhiều bước và CI; NetAssert có kỳ vọng khai báo riêng; KEP-1611 có ma trận expected/observed. Vì vậy không tuyên bố intent, TAM/OAM, probing hoặc CI tự thân là mới. Nguồn: [Cyclonus — Understanding a test case / truth tables](https://github.com/mattfenwick/cyclonus/blob/12f646fbd7d348dedb538e4bb7f076e4d927d7a6/docs/test-runs.md), [Kubernetes — Results](https://kubernetes.io/blog/2021/04/20/defining-networkpolicy-conformance-cni-providers/#results), [NetAssert — test-cases.yaml](https://github.com/controlplaneio/netassert/blob/b320654a469918bd326bbf0da09c02337f0a7915/e2e/manifests/test-cases.yaml), [KEP-1611 — Goals / Implementation History](https://www.kubernetes.dev/resources/keps/1611/). Đây là tài liệu upstream, không thay thế đánh giá độc lập.

**Đối chứng phần mềm bổ sung.** [NP-Guard netpol-analyzer v1.4.4](https://github.com/np-guard/netpol-analyzer/blob/v1.4.4/README.md#list-command) liệt kê kết nối được phép từ cấu hình (List command) và so sánh hai thư mục cấu hình (Diff command). Nhóm dùng list trên từng phiên bản, sau đó đối chiếu với TAM. Trong [năm vòng đo cùng 18 ca](../docs/experiments/npguard-comparison.md), dự đoán tĩnh và toàn ma trận trùng cả tập và chiều sai lệch trên 47/48 quan hệ. Chỉ loại kết nối nội bộ TeaStore r008 khỏi đối chiếu. Chưa có bằng chứng thăm dò phát hiện thêm lỗi trên tập này.

## 3. Trọng tâm phù hợp với NetPolGuard

1. **RQ1.** illuminatio tổng hợp các kết nối được phép từ nhiều chính sách [L1, §3.3, tr. 32](papers/illuminatio-thesis-2018.pdf#page=32). NetPolGuard nhận kỳ vọng riêng từ TAM. Khi gán nhãn vẫn phải xét toàn bộ chính sách đang có hiệu lực. Trong [bốn ca ghép cặp](../docs/experiments/rq1-replay.md#so-sánh-ghép-cặp-trên-cùng-các-pod), cách đặt quy tắc đối chứng làm thay đổi chiều sai lệch. [Nhãn của 18 ca](../docs/experiments/rq1-replay.md) vẫn sơ bộ.
2. **RQ2.** Kano đã thu hẹp phạm vi kiểm chứng theo thay đổi cấu hình [P8a, tr. 2](papers/kano-hoti-2020.pdf#page=2). Kubesonde thăm dò lại các điểm cuối đã biết để theo dõi biến động kết nối [P7, §2.4, tr. 4](papers/kubesonde-2023.pdf#page=4). ATPG chọn gói theo độ bao phủ quy tắc [P10, §4.1.1, tr. 5](papers/atpg-conext-2012.pdf#page=5) và nêu nguy cơ bỏ sót khi lấy mẫu [§8.2, tr. 11](papers/atpg-conext-2012.pdf#page=11). Với NetPolGuard, câu hỏi là khi chỉ thăm dò các quan hệ TAM được chọn, số lần thử và thời gian giảm bao nhiêu, và sai lệch nào mà toàn ma trận phát hiện bị bỏ sót. Trong [năm vòng đo nhỏ](../docs/experiments/s2-coverage.md), S2 chỉ chọn tổng cộng 4 quan hệ khác nhau trong 48 quan hệ. Kết quả trên hai dịch vụ đích chưa đủ để suy rộng cho mọi thay đổi. [Chi phí xác nhận](../docs/experiments/s2-coverage.md#chi-phí-xác-nhận-theo-từng-cặp) cần xét riêng khi chưa phát hiện sai lệch.
3. **RQ3.** [Hai ca có kết quả thực nghiệm của cả hai phương pháp](../docs/experiments/rq3-history.md) chưa đủ để xếp hạng. [Đối chiếu tĩnh bốn bản vá](../docs/experiments/rq3-sandbox.md#đối-chiếu-tĩnh-bốn-bản-vá-theo-nhóm-sai-lệch) cho thấy việc khôi phục các quan hệ đã khai báo vẫn có thể để lại kết nối bị chặn ngoài TAM.

Trong các tài liệu đã rà soát, nhóm chưa xác định được đánh giá trực tiếp đồng thời chi phí và mức bỏ sót khi chọn quan hệ theo thay đổi so với kiểm tra toàn TAM trong cùng quy trình hồi quy Kubernetes. Phạm vi khảo sát chưa đủ để khẳng định tính mới.

[Bảng đối chiếu thiết kế và bằng chứng](../research-design/evidence-scope.md) ghi phạm vi từng phép đo. Nhóm chưa so sánh hiệu năng trực tiếp với các công trình trên.

**Chọn quan hệ và chọn bản sao là hai quyết định khác nhau.** Kubesonde đặt bộ thăm dò trong không gian mạng của Pod nguồn để quan sát từ nhiều vị trí [P7, §2.3, tr. 3](papers/kubesonde-2023.pdf#page=3). illuminatio mô tả việc lập ca đại diện cho các quy tắc [L1, §3.1, tr. 30](papers/illuminatio-thesis-2018.pdf#page=30). ATPG giải thích vì sao một gói đại diện có thể bỏ sót lỗi chỉ xảy ra với một số tiêu đề gói [P10, §4.1, bước 2, tr. 5](papers/atpg-conext-2012.pdf#page=5). Nhóm vận dụng câu hỏi về tính đại diện vào [phép thử giữ một bản sao](../docs/experiments/multinode-replay.md#nếu-chỉ-giữ-kết-quả-của-một-bản-sao). Đây là phân tích của nhóm trên dữ liệu NetPolGuard, không phải kết quả đo các công cụ trên.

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
| P11 | Regression testing minimization, selection and prioritization: a survey — S. Yoo và M. Harman, Software Testing, Verification and Reliability 22(2), 2012, tr. 67–120, công bố trực tuyến 2010 | [10.1002/stvr.430](https://doi.org/10.1002/stvr.430) |
| P11 | A Conceptual Framework for Evaluating Static and Dynamic Kubernetes NetworkPolicy Validation in GitOps Pipelines: A Literature-Based Study — M. Aayan và I. Ahmed, Preprints.org, 13/11/2026, bản 1 chưa phản biện | [10.20944/preprints202611.1454.v1](https://doi.org/10.20944/preprints202611.1454.v1) |
| P12 | Exploring Security Enhancements in Kubernetes CNI: A Deep Dive Into Network Policies — B. Kim, J. Kim và S. Lee, IEEE Access 13, 2025 | [10.1109/ACCESS.2025.3543841](https://doi.org/10.1109/ACCESS.2025.3543841) |
| L1 | Design and implementation of a framework for validating kubernetes policies through automatic test generation — M. Bischoff, luận văn thạc sĩ HdM Stuttgart 2018 | Chưa xác minh DOI |

Các vị trí dẫn P4 trong hai bảng trên dùng [bản tác giả P4b, 21 trang](papers/configuration-defects-author-2026.pdf). Số trang tính từ trang đầu của PDF. P7 có một trang bìa repository. Kano TNSM 2023 (P8b) chỉ xác minh metadata, không dùng làm bằng chứng tính năng. Không gán kết quả giữa các phiên bản.

[Bằng chứng chi tiết và liên kết PDF](notes/related-work-evidence-2026-09-28.md) giữ tác giả, phiên bản nguồn, trích dẫn mở rộng, T1–T5 và đặc tả K1. [Nhật ký tìm kiếm](notes/search-log-2026-09-28.md) ghi truy vấn và giới hạn lựa chọn tài liệu. Khảo sát ban đầu không chạy lại các công cụ. Đối chứng NP-Guard được thực hiện riêng ngày 17/12/2026.

Ngày 18/12/2026, nhóm bổ sung P11 và P12 qua tìm kiếm có chọn lọc với truy vấn `Kubernetes NetworkPolicy differential testing CNI connectivity testing policy verification research paper runtime test cases 2025 2026`. Các vị trí trích dẫn dựa trên bản HTML của P11 và bản PDF của P12.
