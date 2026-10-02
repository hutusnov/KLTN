# Nhật ký bổ sung Job 1.1 — 2026-09-28

## Mục tiêu và phạm vi

Tiếp nối ma trận sáu bài ban đầu: đọc nguồn gốc Kubesonde, Kano, Verikube; tìm bằng chứng liên quan kiểm thử hồi quy, lựa chọn phép thăm dò theo thay đổi và CI/CD. Không triển khai phần mềm hoặc chạy thí nghiệm. Kết quả phân tích và vị trí trang/mục nằm trong [ma trận](D:/STUDY/KLTN/literature/related-work-matrix.md), tránh lặp lại nội dung ở đây.

Phương pháp: tìm kiếm web có mục tiêu, sau đó lần theo tài liệu tham khảo và đường dẫn của tác giả/maintainer. Không truy vấn trực tiếp toàn bộ ACM/IEEE/Scopus; không thu thập số lượng kết quả tổng của máy tìm kiếm; không có cơ sở lập PRISMA hay tuyên bố đã tìm đầy đủ. Kết quả tìm kiếm có thể thay đổi theo thời điểm.

## Tiêu chí chọn/loại

- Chọn toàn văn nguồn gốc cho ba công trình được chỉ định; phân biệt các phiên bản hội nghị/tạp chí.
- Chọn tài liệu upstream/repository của chính maintainer khi mô tả cụ thể đầu vào, oracle, probing hoặc CI; phân loại **nguồn công cụ**, không gọi là bài báo đã phản biện.
- Nguồn chỉ có abstract/metadata: dùng để định danh và ghi trạng thái chưa đọc, không suy ra chi tiết thuật toán.
- Không lấy Reddit, trang tổng hợp tự động, nội dung quảng bá không có chi tiết kiểm chứng hoặc bài hướng dẫn chung làm bằng chứng kỹ thuật.
- Không coi CI build/lint của một repository là bằng chứng có CI gate kiểm thử NetworkPolicy của ứng dụng người dùng.
- Không coi kết quả ít phù hợp hoặc truy vấn không tìm được bài phù hợp là bằng chứng không tồn tại công trình.

## Truy vấn đã thực hiện

Các chuỗi bên dưới được gửi tới công cụ tìm kiếm web trong lượt bổ sung này. Truy vấn rộng được giữ lại để thể hiện cả các lượt có độ nhiễu cao; việc chọn nguồn dựa trên nội dung đọc sau đó.

| Nhóm | Truy vấn chính xác | Kết quả xử lý |
|---|---|---|
| Q01 | `"Analyzing Microservice Connectivity with Kubesonde"` | Tìm metadata Aalto; tiếp tục tìm toàn văn. |
| Q02 | `Kano Kubernetes network policy verification paper` | Phân biệt HOTI và TNSM. |
| Q03 | `Verikube network policy verification paper` | Tìm nhà xuất bản J-STAGE. |
| Q04 | `Kubernetes network policy regression testing change aware CI connectivity testing paper` | Chọn KEP và tài liệu upstream liên quan để đọc. |
| Q05 | `"Kubesonde" pdf` | Tìm reprint Aalto. |
| Q06 | `"Kano" "3229675" pdf` | Chưa thu được toàn văn TNSM phù hợp. |
| Q07 | `Kubernetes network policy testing CI github cyclonus netassert goldpinger` | Đọc nguồn gốc Cyclonus, NetAssert; Goldpinger chỉ sàng lọc. |
| Q08 | `"network policy" "regression" Kubernetes testing paper` | Tìm thêm tài liệu illuminatio và nguồn công cụ. |
| Q09 | `"Kano: Efficient Cloud Native" filetype:pdf` | Chưa lấy được bản TNSM. |
| Q10 | `"network policy" "regression testing" Kubernetes -site:reddit.com` | Kết quả hướng dẫn chung không đưa vào bằng chứng học thuật. |
| Q11 | `"Kano" site:tsinghua-nslab.org` | Nguồn tác giả cho HOTI. |
| Q12 | `"Verikube" filetype:pdf` | Đọc PDF nhà xuất bản; loại nguồn trùng tên không phải bài Kang/Shin. |
| Q13 | `"Kano" "Cloud Native" "pdf" "Li"` | Chưa tìm được toàn văn TNSM. |
| Q14 | `"Kano" "3229675" github` | Không dùng kết quả thứ cấp để thay nguồn gốc. |
| Q15 | `"network policy" "test selection" Kubernetes` | Chưa xác định được bài trực tiếp đủ điều kiện để thêm vào ma trận. |
| Q16 | `"network policy" "change-aware" testing` | Nhiều kết quả không đúng miền; không suy ra khoảng trống từ đó. |
| Q17 | `"Kano" "3229675" author` | Tìm thêm bản tác giả; trạng thái TNSM vẫn chưa có toàn văn. |
| Q18 | `"Kano: Efficient Container" "10.1109"` | Đối chiếu DOI bản HOTI. |
| Q19 | `"network policy" "regression test selection"` | Chưa chọn được bài trực tiếp từ kết quả trả về. |
| Q20 | `"Kubernetes" "selective testing" network policy` | Kết quả rộng, chưa thêm bài nghiên cứu. |

Không đặt bộ lọc năm cho các truy vấn trên. Ngày truy cập là 2026-09-28; ngày máy tìm kiếm “crawled/published” không được dùng thay cho năm công bố trong bài.

## Nguồn giữ lại và trạng thái đọc

| ID | Nguồn | Quyết định |
|---|---|---|
| P7 | [Kubesonde — Aalto PDF](https://acris.aalto.fi/ws/portalfiles/portal/130957640/Analyzing_Microservice_Connectivity_with_Kubesonde.pdf) | Tải PDF, đọc phương pháp/đánh giá; kiểm tra trực quan Hình 2 và trang có §2.4–2.5. |
| P8a | [Kano HOTI — tác giả](https://tsinghua-nslab.org/assets/files/Kano_HOTI20_Yifan-a6ff23535bfdb151a6fd2f18ce43e15d.pdf) | Tải PDF, đọc mô hình/thuật toán/triển khai/đánh giá. |
| P8b | [Kano TNSM — metadata](https://researchr.org/publication/LiHJWL23) | Giữ thư mục; chưa có toàn văn. Không dùng abstract trên trang tổng hợp làm bằng chứng kỹ thuật. |
| P9 | [Verikube — nhà xuất bản](https://www.jstage.jst.go.jp/article/transinf/E105.D/12/E105.D_2022EDL8046/_pdf) | Tải, đọc bài bốn trang; kiểm tra trực quan kiến trúc và đoạn mô tả cập nhật policy. |
| T1 | [KEP-1611](https://www.kubernetes.dev/resources/keps/1611/) | Đọc Goals, Implementation History, TODO Temporal tests; phân biệt đề xuất lịch sử với khả năng hiện tại. |
| T2 | [Cyclonus](https://github.com/mattfenwick/cyclonus), README và `docs/test-runs.md`; [Kubernetes blog 2021](https://kubernetes.io/blog/2021/04/20/defining-networkpolicy-conformance-cni-providers/) | Giữ nguồn công cụ, đọc mô tả test và mục Results của bài upstream. |
| T3 | [NetAssert](https://github.com/controlplaneio/netassert), README và `e2e/manifests/test-cases.yaml` | Giữ nguồn công cụ; đọc các trường test thực tế, không chạy test. |
| T4 | [illuminatio](https://github.com/inovex/illuminatio), README | Giữ nguồn công cụ; chưa đọc toàn bộ mã nguồn hoặc luận văn liên quan. |
| T5 | [Netchecks](https://github.com/hardbyte/netchecks), README | Giữ nguồn công cụ; chưa kiểm chứng triển khai operator và tích hợp CI. |
| Artifact P7 | [Kubesonde repository](https://github.com/kubesonde/kubesonde), README | Tách mô tả artifact năm 2026 khỏi nội dung bài năm 2023. |

### Các ứng viên chưa đánh giá đầy đủ

- [Design and implementation of a framework for validating kubernetes policies through automatic test generation](https://www.inovex.de/wp-content/uploads/design-and-implementation-of-a-framework-for-validating-kubernetes-policies-through-automatic-test-generation-mbischoff.pdf): tìm được qua Q08; cần đọc toàn văn, xác minh tác giả/năm/loại luận văn trước khi đưa vào nhóm nghiên cứu. Không dùng mô tả NetAssert phiên bản cũ trong tài liệu này để phủ định phiên bản hiện tại.
- [Goldpinger](https://github.com/bloomberg/goldpinger): đã sàng lọc README; không đưa vào ma trận chính trong lượt này vì ưu tiên các công cụ có kỳ vọng allow/deny hoặc kiểm thử policy trực tiếp. Không kết luận công cụ không hữu ích.
- [Kubernetes Network Policy API](https://github.com/kubernetes-sigs/network-policy-api): đường dẫn do README Cyclonus giới thiệu; cần lượt đọc riêng nếu mở rộng khảo sát conformance hiện tại.
- [A Decision-Diagram Framework for Conflict Detection in Multi-Layer Cilium Network Policies](https://www.mdpi.com/2624-800X/6/4/136): xuất hiện trong kết quả; chưa đọc toàn văn, chưa dùng làm bằng chứng.
- Các trang hướng dẫn hồi quy Kubernetes tổng quát, Reddit và kết quả “change-aware” khác miền: loại khỏi tập bằng chứng của lượt này theo tiêu chí ở trên; không có thống kê số lượng do không xuất toàn bộ kết quả tìm kiếm.

## Phiên bản nguồn công cụ

Các SHA dưới đây lấy từ GitHub API của nhánh mặc định ngày 2026-09-28. SHA là mốc tài liệu tham khảo, **không phải phiên bản đã chạy thực nghiệm**. Các đường dẫn ghim trong ma trận dùng các SHA này.

| Repository | Nhánh | Commit | Thời điểm commit UTC |
|---|---|---|---|
| controlplaneio/netassert | master | `b320654a469918bd326bbf0da09c02337f0a7915` | 2026-08-21T14:01:40Z |
| mattfenwick/cyclonus | master | `12f646fbd7d348dedb538e4bb7f076e4d927d7a6` | 2024-07-11T10:02:12Z |
| inovex/illuminatio | master | `b3b3f70acc9383c7dbf774614a9e405f86660fd7` | 2025-08-25T08:40:44Z |
| hardbyte/netchecks | main | `1de41b9aa34aa058318e1e06b77bdad90a77d026` | 2026-09-04T08:34:58Z |
| kubesonde/kubesonde | main | `51101427968f2040239c10ea463a03fa190cfc5c` | 2026-09-24T09:33:23Z |

## Giới hạn truy cập và kiểm tra

- Các PDF bổ sung được tải từ những URL ghi trong nhật ký, với xác minh TLS; SHA-256 nhận diện bản được trích dẫn.
- Chưa truy cập trực tiếp được một số trang toàn văn qua DOI; đã đọc các bản PDF tại Aalto, Tsinghua và J-STAGE như ghi trong danh mục nguồn.
- Không liên hệ tác giả, không chạy script cài đặt từ repository, không triển khai cluster, không commit file PDF.
- Kiểm tra số trang, tiêu đề PDF, liên kết cục bộ, cấu trúc bảng Markdown và các vị trí trích dẫn trọng yếu. Chưa thực hiện tái lập kết quả nghiên cứu.

## PDF bổ sung và dấu vân tay

Các file lưu để đọc nghiên cứu, giữ nguyên byte tải về; không đổi nội dung hoặc phân phối lại. SHA-256 giúp xác định chính xác bản được trích số trang.

| File | Trang PDF | Byte | SHA-256 |
|---|---|---|---|
| [kano-hoti-2020.pdf](D:/STUDY/KLTN/literature/papers/kano-hoti-2020.pdf) | 8 | 523209 | `a0f8b0d751ff28be8f18cd3913d2897a1e09cff3a41f04b109cd0a324284d8f6` |
| [kubesonde-2023.pdf](D:/STUDY/KLTN/literature/papers/kubesonde-2023.pdf) | 7 | 594558 | `f2a738199a1757d027c08337e1a4834be032dc417e091ed62aa14adc8c667a77` |
| [verikube-2022.pdf](D:/STUDY/KLTN/literature/papers/verikube-2022.pdf) | 4 | 565836 | `377fd5e35b891dd9a71112b0628c12a66fb7f26cd4666f6d2acad0020c07e557` |

## Lượt tiếp tục: luận văn illuminatio và nguồn lân cận

Ngày: 2026-09-28. Vẫn thuộc Job 1.1. Không triển khai hoặc chạy công cụ kiểm thử.

| ID | Truy vấn | Kết quả sàng lọc |
|---|---|---|
| Q21 | `"Kano: Efficient Cloud Native Network Policy Verification" pdf` | Chưa tìm được toàn văn P8b; metadata không đủ để cập nhật tính năng. |
| Q22 | `"3229675" pdf` | Nhiều kết quả không liên quan; không đưa vào corpus. |
| Q23 | `"Design and implementation of a framework for validating kubernetes policies"` | Trang inovex và PDF luận văn tác giả; nhận L1, tách khỏi bài báo phản biện. |
| Q24 | `"Kano" "TNSM" "pdf" "Li"` | Có bản ghi thư viện và liên kết IEEE; chưa lấy/đọc được toàn văn P8b. |
| Q25 | `"Automatic Test Packet Generation" Stanford pdf` | Tìm được nguồn tác giả Stanford; giữ làm ứng viên, chưa dùng để kết luận kỹ thuật. |

L1: [nguồn tải](https://www.inovex.de/wp-content/uploads/design-and-implementation-of-a-framework-for-validating-kubernetes-policies-through-automatic-test-generation-mbischoff.pdf), [trang giới thiệu](https://www.inovex.de/en/about-us/inovex-lab/design-and-implementation-of-a-framework-for-validating-kubernetes-policies-through-automatic-test-generation/). Đã kiểm tra bìa, mục lục, đọc các phần phương pháp/thực thi/đánh giá/kết luận được dẫn tại §7.2 của ma trận; render và xem tr. PDF 61 để xác nhận phạm vi prototype và nhận định về CI. Không dùng abstract để suy ra kết quả đã triển khai.

Ứng viên lân cận: [ATPG, PDF tác giả](https://yuba.stanford.edu/~nickm/papers/atpg-conext.pdf), [danh mục tác giả](https://yuba.stanford.edu/~peyman/publications.html). Danh mục ghi CoNEXT 2012; không nhầm với Header Space Analysis tại NSDI 2012 hoặc phiên bản journal. Chưa tải/đọc toàn văn, chưa thêm hàng kết quả nghiên cứu.

L1 lưu tại `literature/papers/illuminatio-thesis-2018.pdf`: 82 trang PDF; 1018653 byte; SHA-256 `855ca24ce551ec627db6c000411e4c6a04776e4f2fab29f76092222528235e8f`.

## Lượt tiếp tục: ATPG và phiên bản tác giả P4

Ngày 2026-09-28, Job 1.1. Tải trực tiếp hai URL primary đã phát hiện ở các lượt trước; dùng curl với TLS mặc định. Đọc các phần kỹ thuật/đánh giá/giới hạn ATPG được dẫn trong §7.3, đối chiếu chọn lọc P4b như §7.4. Render và xem ATPG tr. 11, P4b tr. 1. Không gọi P4b là version of record.

- Q26: `"Automatic test packet generation" "2012" "10.1145"` — đối chiếu DOI/trang kỷ yếu qua [DBLP](https://dblp.org/rec/conf/conext/ZengKVM12.html); nội dung kỹ thuật lấy từ PDF tác giả.
- P10: https://yuba.stanford.edu/~nickm/papers/atpg-conext.pdf — nhận làm nguồn lân cận RQ2; không phải hệ thống Kubernetes.
- P4b: https://akondrahman.github.io/files/papers/tse26.pdf — nhận làm phiên bản bổ sung, không tăng số công trình; bản này 21 trang, có thông báo accepted author version và DOI ở tr. 1.
- P8b Kano TNSM vẫn chỉ có metadata; không có bằng chứng mới để thay đổi trạng thái.
- Phân biệt ba cách giảm chi phí: cập nhật mô hình gia tăng (P8a/P9), sinh/chọn test đại diện theo cấu hình (L1/P10), và chọn quan hệ TAM theo diff (định hướng NetPolGuard, chưa có kết quả thực nghiệm).

| File | Trang PDF | Byte | SHA-256 |
|---|---|---|---|
| `literature/papers/atpg-conext-2012.pdf` | 12 | 2272166 | `564fa727653f41525b17f507a949d1db72e85e7b64a249f6d56c71f2f28995e0` |
| `literature/papers/configuration-defects-author-2026.pdf` | 21 | 18438451 | `61b3a8f68cf1b5f48966b190caa7005dfbe3467024e92371c5b4521b32203385` |

Không commit PDF; P4b khoảng 17,6 MiB là tài liệu nguồn tải để đọc. Không sửa mã, không chạy cluster, không tạo nghiên cứu Job 1.3.

## Đóng Job 1.1, bàn giao Job 1.3

Ngày 2026-09-28: đối chiếu thông tin và các vùng dữ liệu của bảng kế hoạch công việc Google Sheets. Spreadsheet `1fk-ou0JC38lhn4w0OVgoc4p0VU2l3oGCf_p0x9kC1CA`, tiêu đề **KLTN - Sync-up**. Tab Task (`sheetId=0`), đọc A1:N24 và A25:K48; Note Phase 1 (`sheetId=47731436`), đọc A1:L24. Không sửa Sheet. Tab Progress không cần đọc cho yêu cầu xác định nội dung task.

- Task dòng 7: 1.1, “Khảo sát NetworkPolicy, kiểm thử hồi quy và CI/CD liên quan”; đầu ra bảng related work + khoảng trống sơ bộ; P0, Tú Cáp Hữu, Completed; ưu tiên system/DevOps/runtime validation.
- Task dòng 9: 1.3, “Chốt research gap, RQ, scope và tiêu chí đánh giá”; P0, Tú Cáp Hữu, Completed; yêu cầu TAM/OAM, full-matrix tham chiếu, change-aware heuristic, accuracy/time/probe/AI patch quality; đủ để đóng scope implementation.
- Cột File/Link của hai dòng trống lúc đọc. Không tự điền đường dẫn local vào Sheet hoặc đổi trạng thái.
- Note Phase 1 dòng 11 ghi Qwen local/Gemini baseline; dòng 13 có ý tưởng cross-platform. Task dòng 42 (8.3) ghi multi-platform/app mở rộng chỉ khi còn thời gian; thiết kế giữ phạm vi cốt lõi của đề tài, không biến ghi chú lịch sử thành yêu cầu mở rộng bắt buộc.
- Đọc nguồn K1 bằng URL trực tiếp: https://kubernetes.io/docs/concepts/services-networking/network-policies/ ; các heading về isolation, resource, selectors, default policies, Pod lifecycle. Không có truy vấn search mới cho K1. Đây là tài liệu đặc tả, không đưa vào tổng số paper.
- Rà soát kết luận corpus; bổ sung tiêu chí kết thúc §10 của ma trận và tạo `research-design/research-design.md`. Các ngưỡng/mẫu thí nghiệm là quyết định thiết kế có nhãn, chưa có kết quả chạy.
