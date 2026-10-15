# Tuần 5–6 — Change-aware probing và mutation benchmark

Hồ sơ chốt ngày 15/10/2026, đối chiếu Sprint 05/10–18/10 trong ảnh sheet. Thực nghiệm được ghi nhận ngày 14/10/2026 theo timestamp trong evidence. Các kết quả được phân biệt theo kiểm thử phần mềm, kiểm chứng nhãn trên cụm và điều kiện nghiệm thu nghiên cứu.

## Nội dung và liên kết

| Mục | Yêu cầu | Tài liệu và sản phẩm |
|---|---|---|
| 3.1 | Phân tích thay đổi manifest/policy/label/namespace | [Change Analyzer](../change-analyzer.md), giữ mô-đun hiện có |
| 3.2 | Planner và dependency graph; mở rộng phạm vi theo thay đổi | [Probe Planner](../probe-planner.md), giữ giao diện hiện có |
| 3.3 | Taxonomy, operator và expected drift | [Chuyên đề 3.3](../mutation-operators.md), [hiện thực](../../src/netpolguard/mutations/corpus.py) |
| 3.4 | Ca có nhãn dự kiến, affected relation và chuẩn chấm điểm | [Chuyên đề 3.4](../ground-truth-cases.md), [corpus v2](../../benchmarks/mutations/v2/corpus.json), [scorer](../../src/netpolguard/mutations/scoring.py) |

Docs 3.3 và 3.4 sử dụng cùng cấu trúc phương pháp, hiện thực, tái lập, kết quả và giới hạn với tài liệu pipeline. Các nhãn `over-permission`, `under-permission`, `match`, `untested`, `inconclusive` giữ đúng từ vựng comparator. Không thay đổi hợp đồng TAM/OAM v1alpha1.

## Kết quả kiểm thử và tương thích

- **129 unit test đạt**, gồm 19 kiểm thử mới cho mutation, scoring và xử lý evidence pilot. Xem [log](../../results/s3-verification-20261014-04/tests.txt) và [verification](../../results/s3-verification-20261014-04/verification.json).
- Corpus có **25 ca**: 20 valid-changing, 3 equivalent-on-F, 2 API-invalid. Trong 23 ca hợp lệ có 207 nhãn relation: 23 over-permission, 13 under-permission và 171 match. Đây là nhãn khai báo, không phải số cảnh báo do detector phát hiện.
- **23 kế hoạch** được tạo qua Planner hiện có, không truyền ground truth vào planner. Mọi affected relation dự kiến đều nằm trong kế hoạch của ca tương ứng. Xem [đối chiếu](../../results/s3-verification-20261014-04/planner-compatibility.json).
- 18 kế hoạch chọn 7/9 relation, 3 kế hoạch chọn 6/9 và 2 kế hoạch chọn 9/9. Đây là phạm vi dự kiến, chưa đo giảm số probe hoặc thời gian thực thi.
- Hash code/test/corpus của lượt kiểm tra lưu trong [file-hashes.json](../../results/s3-verification-20261014-04/file-hashes.json). Các file kết quả lịch sử của Sprint 2 được giữ nguyên.

## Kiểm chứng trên cụm

Pilot đã hoàn tất trong [lượt 05](../../results/s3-pilot-20261014-05/summary.json), không có lỗi điều phối. Môi trường: Docker Desktop/kind, Kubernetes v1.33.0, Cilium v1.18.3, một node. Timestamp ghi nhận từ `2026-10-14T16:13:24Z` đến `2026-10-14T16:25:29Z`; giữ nguyên thời gian thực nghiệm, không đổi sang ngày chốt hồ sơ.

| Hạng mục | Kết quả có bằng chứng |
|---|---|
| API server dry-run | 23 ca hợp lệ được chấp nhận; 2 ca invalid bị từ chối đúng trường |
| Baseline ban đầu | 3 lượt thiết lập độc lập, cả 9 relation đều khớp TAM |
| Mutation và đối chứng | 23/23 ca hợp lệ khớp nhãn đã khai báo; 207/207 nhãn relation được đối chiếu |
| Khôi phục | 23 baseline trước mutant và baseline cuối đều đạt |
| Mẫu TCP chính | 936 socket: 621 trong mutant/đối chứng và 315 trong baseline |
| Kết quả socket chính | 342 allow; 594 deny có sự kiện policy drop khớp; không có inconclusive trong lượt 05 |
| Control listener | 600 socket localhost thành công, tách riêng khỏi mẫu chính |
| Cleanup | Hai namespace do runner tạo được xóa thành công |

Raw command, cấu hình, stdout/stderr và thời gian nằm trong [raw](../../results/s3-pilot-20261014-05/raw). Ví dụ mixed drift: [S3-006](../../results/s3-pilot-20261014-05/S3-006/mutant/measurement.json); masking egress: [S3-012](../../results/s3-pilot-20261014-05/S3-012/mutant/measurement.json); nhãn đích: [S3-017](../../results/s3-pilot-20261014-05/S3-017/mutant/measurement.json). Có một thông báo mất sự kiện Hubble được giữ trong evidence; các mẫu deny được công nhận đều có sự kiện cụ thể khớp socket, không suy deny từ thông báo này.

Mã thực thi chính xác của lượt đo được lưu trong [runner-source.py](../../results/s3-pilot-20261014-05/runner-source.py), kèm hash trong summary. Sau khi khởi chạy lượt này, ba hàm xử lý repository/API/Hubble được tách ra để kiểm thử hồi quy trong mã hiện tại; các phép kiểm tra giữ cùng logic. Bản kiểm thử cuối và bản runner đã thực thi được truy vết riêng.

Hồ sơ [đối chiếu cuối](../../results/s3-acceptance-20261015) kiểm tra corpus đóng băng, hash, từng cửa sổ đo, bảng nhãn trong docs và liên kết nội bộ. Dữ liệu pilot không phải kết quả chạy detector full-matrix/change-aware; 207 nhãn khớp không được trình bày như Precision/Recall của detector.

## Các lượt chuẩn bị được giữ lại

| Lượt | Kết quả và cách sử dụng |
|---|---|
| [01](../../results/s3-pilot-20261014-01/summary.json) | Dừng do kiểm tra thông báo API phân biệt hoa/thường; không dùng làm kết quả runtime |
| [02](../../results/s3-pilot-20261014-02/summary.json) | Từ chối chạy khi namespace của lượt trước còn đang cleanup; không sửa namespace có sẵn |
| [03](../../results/s3-pilot-20261014-03/summary.json) | Dừng khi gặp thông báo Hubble không có trường flow; raw được giữ để kiểm thử lỗi parser |
| [04](../../results/s3-pilot-20261014-04/interruption.json) | Chủ động dừng để chuẩn hóa so sánh thứ tự policy; giữ các baseline đã đo và log cleanup |
| [05](../../results/s3-pilot-20261014-05/summary.json) | Lượt đầy đủ dùng cho bảng kết quả phía trên |

Corpus v1/v2 giữ nguyên baseline, TAM, patch và nhãn dự kiến. Bản v2 chỉ sửa định danh hai đối chứng để khớp catalog; không đổi nhãn sau khi quan sát mutant.

## Trạng thái nghiệm thu nghiên cứu

Mục 3.3 đã có taxonomy hiện thực, operator có guard, fixture, kiểm thử và tài liệu riêng. Mục 3.4 đã có corpus với nhãn trước phép đo, quy tắc chấm điểm và quy trình kiểm chứng. Chưa đánh dấu benchmark chính thức hoàn tất: review độc lập vẫn pending, chưa chạy đánh giá detector trên toàn corpus và chưa mở rộng ngoài micro-fixture.

Phiếu [rà soát độc lập](review-protocol.md) xác định dữ liệu cần đọc và điều kiện chuyển trạng thái. Không tự điền reviewer hoặc đổi `evaluationEligible` chỉ vì API/unit test/pilot đạt. Kết quả hiện tại không được dùng để tuyên bố soundness tuyệt đối, Precision/Recall thực nghiệm hay tần suất lỗi trong production.
