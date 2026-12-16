# Phiếu đọc chính sách E4

Mỗi người nhận thư mục inputs và một thư mục phiếu riêng. Giữ nguyên bản mẫu, lưu bản trả lời vào thư mục riêng. Hoàn thành độc lập trước khi trao đổi. Không sử dụng kết quả chạy, dự đoán hay phiếu người khác. Nếu đã xem nhãn, ghi rõ ở priorExposureToCandidateLabels.

1. Mở tam.json và labels.json theo từng ứng dụng. Với từng quan hệ, xác định nguồn, đích, cổng TCP và quyền mong đợi. Kiểm tra nhãn của nguồn và đích trong đúng không gian tên.
2. Đọc baseline.json cùng control-policies.json. Ghi nhận liệu quyền theo cấu hình nền có phù hợp TAM và giải thích ở baselineReasoning. Đây là nhận xét từ cấu hình, còn điều kiện kết nối thực tế phải kiểm tra trên cụm.
3. Mỗi tệp E4-xx.json là một thay đổi riêng từ cùng bản nền. Xác định chính sách theo resource và trường cần thay theo path. Kiểm tra before rồi xét giá trị after. Không cộng dồn các ca.
4. Với từng ca, ghi nhóm lỗi ở category, nhận định cấu hình có hợp lệ ở apiValid, lập luận ở reasoning và điều chưa chắc ở uncertainties. Giá trị apiValid là dự đoán của người đọc, không thay thế kiểm tra API.
5. Điền independentLabels theo mã quan hệ. Dùng match khi quyền suy ra khớp TAM, over-permission khi TAM yêu cầu chặn nhưng cấu hình cho phép, under-permission khi TAM yêu cầu cho phép nhưng cấu hình chặn. Giữ null nếu chưa đủ căn cứ hoặc API dự kiến từ chối. Không mặc định mọi quan hệ còn lại đều khớp.
6. Điền reviewer, reviewedAt, priorExposureToCandidateLabels và baselineMatchesIntent. Giữ evaluationEligible là false. Không sửa mã ca, mã quan hệ hoặc mã băm. Giữ tên tệp theo ứng dụng.

Đây là bộ ứng viên riêng cho đánh giá khắc phục. Các phiếu này không thay thế phiếu rà soát 18 ca RQ1.
