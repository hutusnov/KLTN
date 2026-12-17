# Rà soát nhãn RQ1

Mỗi người nhận một tệp ZIP riêng. Không mở kết quả đo hoặc trao đổi đáp án trước khi cả hai hoàn thành. Nếu đã xem nhãn hoặc kết quả, ghi rõ phạm vi đã xem vào priorExposureToCandidateLabels. Nếu chưa xem, điền false. Không dùng công cụ phát hiện để điền phiếu.

## Điền trên trình duyệt

Giải nén gói được giao. Mở lần lượt teastore.html và online-boutique.html bằng Chrome hoặc Edge, không cần kết nối mạng. Mỗi tệp chứa một ứng dụng, chín ca và phiếu trống. Không có nhãn gợi ý. Chọn tài liệu ở cột trái để đọc cấu hình nền, cấu hình sau thay đổi, chính sách hỗ trợ và TAM. Có thể thu gọn phần thông tin người rà soát để dễ đọc.

Chọn **Lưu nháp** trước khi đóng trang. Để tiếp tục, dùng **Mở bản nháp** trên cùng phiếu và cùng ứng dụng. Phiếu không tự lưu. Khi đã hoàn tất, chọn **Xuất phiếu** và kiểm tra thư mục tải xuống. Giữ hai tệp teastore.json và online-boutique.json trong thư mục riêng của người trả lời. Không ghi đè mẫu trong forms. Chỉ nộp tệp đã xuất, không nộp bản nháp. Nếu từng xem kết quả, ghi rõ đã xem gì. Người tổng hợp sẽ đánh giá khả năng dùng phiếu.

## Quy tắc đánh giá và cách điền trực tiếp trên JSON

1. Sao chép hai tệp JSON trong forms/slot tương ứng vào thư mục trả lời riêng. Điền reviewer, reviewedAt và khai báo mức độ tiếp xúc với nhãn. Giữ nguyên mã băm đầu vào, decision và evaluationEligible.
2. Trong inputs của mỗi ứng dụng, đọc tam.json để biết nguồn, đích, cổng, giao thức và quyền mong muốn. Dùng app.json để xác định nhãn Pod. Đọc baseline.json cùng control-policies.json, ghi baselineMatchesIntent và giải thích trong baselineReasoning.
3. Với từng case-01 đến case-09, thay tập chính sách ứng dụng bằng after.json của riêng ca đó, giữ chính sách hỗ trợ. Ghi tính hợp lệ của cấu hình vào apiValid, tên dạng thay đổi vào category và lập luận vào reasoning. Không cộng dồn thay đổi giữa các ca.
4. Xét từng quan hệ trong independentLabels. Nếu quyền dự kiến sau thay đổi đúng với TAM thì ghi match. Nếu TAM từ chối nhưng cấu hình cho phép thì ghi over-permission. Nếu TAM cho phép nhưng cấu hình từ chối thì ghi under-permission. Để null khi chưa thể kết luận và giải thích trong uncertainties. Nếu cấu hình không hợp lệ, để toàn bộ nhãn của ca đó là null.
5. Mỗi người trả lại hai tệp teastore.json và online-boutique.json. Tổng cộng 9 × 21 + 9 × 27 = 432 ô nhãn. Người tổng hợp giữ nguyên từng bản trả lời, kiểm tra bất đồng và ghi lý do xử lý trước khi chốt. Đồng thuận tự động không thay thế việc kiểm tra tính độc lập.
