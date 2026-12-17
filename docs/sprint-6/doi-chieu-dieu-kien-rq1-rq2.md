# Điều kiện tiếp tục đánh giá RQ1 và RQ2

## Phạm vi theo Chương 1

RQ1 đánh giá phát hiện sai lệch so với nhãn lỗi được xác định độc lập. RQ2 đánh giá chi phí thăm dò và khả năng phát hiện bị mất khi chọn theo thay đổi. RQ3 so sánh khắc phục bằng mô hình với phương pháp theo quy tắc; không thay thế hai câu hỏi chính. Lab AWS một nút là thử nghiệm chức năng, chưa đại diện cụm và các quy mô trong đề cương.

## Bằng chứng vừa kiểm tra

Chạy `scripts/verify_s3.py --output results/s3-scope-readiness-20261210-01` với `PYTHONPATH=src` tại mã nguồn `71c14393`. Hồ sơ trong [thư mục kiểm tra](../../results/s3-scope-readiness-20261210-01/verification.json), gồm mã băm nguồn, log kiểm thử và kế hoạch từng ca.

- 276 kiểm thử phần mềm đạt; không phải 276 ca thực nghiệm mạng.
- Bộ corpus v2 có 25 ca: 20 ca thay đổi quyền, 3 ca tương đương trên TAM và 2 ca API không hợp lệ. Corpus lưu khớp bộ sinh và mô hình tham chiếu.
- 23 ca API hợp lệ đều có tập quan hệ ảnh hưởng dự kiến nằm trong tập được Planner chọn. Có 3 ca chọn 6/9 quan hệ, 18 ca chọn 7/9 và 2 ca chọn 9/9.
- Đây là kiểm tra tĩnh trên fixture nhỏ. Chưa đo thời gian, recall runtime hoặc mức giảm probe thực tế của các lựa chọn này.
- Nhãn vẫn có trạng thái `independentReview=pending`, `mainEvaluationEligible=false`. Kiểm tra phần mềm đạt không thay thế việc duyệt nhãn.

## Thiếu hụt phải giải quyết

Tài liệu [chuẩn bị mutation mở rộng](chuan-bi-mutation-mo-rong-20261118.md) dẫn tới `benchmarks/extended-v1`, `scripts/verify_extended_cases.py` và `results/s6-extended-review-packet-20261118-01`. Các đường dẫn này không có trong checkout hiện tại; tìm tên tệp tương ứng trong workspace cũng chưa thấy. Bản tài liệu lịch sử không đủ chứng minh bộ mở rộng hiện có thể tái lập. Không ghi nhận đã khôi phục hoặc đã chạy 18 ca này.

Các ca nhỏ có lựa chọn thu hẹp cho thấy có đầu vào phù hợp để kiểm tra Planner, nhưng không thay thế thử nghiệm TeaStore, Online Boutique và Train Ticket. Sáu cặp TeaStore đã đo vẫn chọn đủ 21 quan hệ; giữ nguyên kết luận chưa có bằng chứng giảm probe ở cohort đó.

## Thứ tự thực hiện tiếp

1. Khôi phục bộ mở rộng từ lịch sử Git hoặc bản lưu nếu có; nếu không, xây dựng phiên bản mới có nguồn, mã băm và lập luận nhãn riêng. Không viết lại bằng chứng lịch sử.
2. Chuẩn bị đầu vào cho hai người rà soát theo [quy trình duyệt nhãn](../sprint-3/review-protocol.md). Giữ trạng thái chờ duyệt đến khi có nhận định thực tế và xử lý bất đồng.
3. Chốt cohort, phiên bản ứng dụng, cấu hình cụm, điều kiện đo và nhãn trước khi chạy đánh giá. Ghi riêng kết quả phát triển và kết quả đủ điều kiện đánh giá chính.
4. Đo hai chiến lược trong cùng điều kiện; báo cáo số probe, thời gian và sai lệch bỏ sót. Không điều chỉnh TAM hoặc nhãn để làm đẹp kết quả.

Lần rà soát này không tạo tài nguyên AWS và không thay đổi nội dung Word.

## Bổ sung sau khi tìm nguồn

Sau `git fetch origin`, lịch sử các nhánh không chứa đường dẫn bộ mở rộng và các script local cũ. Đã tạo [bộ ứng viên v2 mới](../../benchmarks/extended-candidates-v2/README.md) từ bundle hiện có: 18 ca trên TeaStore và Online Boutique, kiểm tra tĩnh nhất quán, hai kiểm thử chuyên biệt đạt. Không gọi đây là phục hồi bằng chứng tháng 11. Các điều kiện rà soát độc lập và runtime vẫn chưa hoàn tất.

## Gói rà soát đã xuất

Gói local: `results/extended-v2-review-20261210-01/README.md`. Chỉ gửi `inputs/` và một slot phiếu cho mỗi người; giữ bảng nhãn riêng. Có 18 cấu hình sau biến đổi và bốn phiếu trống. Script `scripts/prepare_candidate_review.py` tái tạo gói trong thư mục mới; kiểm thử `tests/test_candidate_review.py` kiểm tra không lộ nhãn sai lệch trong đầu vào, phiếu chưa trả lời và mã băm đúng. Chưa có phản hồi độc lập; trạng thái đánh giá chính vẫn chưa đủ điều kiện.
