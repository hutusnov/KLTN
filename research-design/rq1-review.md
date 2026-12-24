# Rà soát nhãn RQ1

Phần dưới mô tả quy trình hai phiếu ban đầu. Với 18 ca EC2, xem [quy trình điều chỉnh](rq1-reference.md).

Mỗi người nhận một tệp ZIP riêng. Dùng cùng một tên người rà soát trên cả hai phiếu. Khi tổng hợp, công cụ bỏ qua khác biệt về chữ hoa, chữ thường và khoảng trắng, rồi kiểm tra tên theo từng thư mục. Nếu tên khác nhau, kiểm tra lại người nộp và vị trí tệp trước khi tính điểm. Tên nhất quán không chứng minh hai lượt đọc độc lập. Không mở kết quả đo hoặc trao đổi đáp án trước khi cả hai hoàn thành. Nếu đã xem nhãn hoặc kết quả, ghi rõ phạm vi đã xem vào priorExposureToCandidateLabels. Nếu chưa xem, điền false. Không dùng công cụ phát hiện để điền phiếu.

Nếu hai phiếu của cùng ứng dụng trùng toàn bộ phần giải thích chính sách nền và lập luận của cả chín ca, chương trình gắn cờ `check-identical-reasoning` trước khi đọc kết quả đo. Cờ này yêu cầu kiểm tra lại nguồn phiếu, không kết luận người đọc đã sao chép. Giữ nguyên bản gốc, kiểm tra có nộp nhầm bản hay không và ghi nhận kết quả xác minh. Không đổi câu chữ để bỏ cờ. Trùng nhãn nhưng có lập luận riêng vẫn được đối chiếu bình thường. Nếu chưa xác nhận được tính độc lập hoặc người đọc đã xem kết quả, giữ số liệu sơ bộ và ghi rõ giới hạn trong báo cáo.

## Phạm vi của từng ca

Hai chế độ “tất cả chính sách” ghép các mục trong `control-policies.json` với `baseline.json` hoặc `case-XX/after.json`. Cả hai trạng thái đều giữ nguyên chính sách hỗ trợ. Chế độ “chỉ ứng dụng” giúp tìm thay đổi, nhưng chưa đủ để kết luận quyền kết nối. Khi đọc tệp JSON trực tiếp, cũng cần xét đồng thời hai tệp tương ứng.

Với từng quan hệ, đối chiếu không gian tên và nhãn của hai đầu. Ghi rõ chính sách nào chọn từng đầu theo chiều liên quan, quy tắc nào cho phép kết nối và điều gì thay đổi sau khi sửa. Nếu chưa đủ căn cứ, ghi vào phần chưa chắc chắn. Người đã biết kết quả cần khai báo trước khi rà soát.

## Điền trên trình duyệt

Giải nén gói được giao. Mở lần lượt teastore.html và online-boutique.html bằng Chrome hoặc Edge, không cần kết nối mạng. Mỗi tệp chứa một ứng dụng, chín ca và phiếu trống. Không có nhãn gợi ý. Chọn tài liệu ở cột trái để đọc cấu hình nền, cấu hình sau thay đổi, chính sách hỗ trợ và TAM. Có thể thu gọn phần thông tin người rà soát để dễ đọc.

Chọn **Lưu nháp** trước khi đóng trang. Để tiếp tục, dùng **Mở bản nháp** trên cùng phiếu và cùng ứng dụng. Phiếu không tự lưu. Khi đã hoàn tất, chọn **Xuất phiếu** và kiểm tra thư mục tải xuống. Giữ hai tệp teastore.json và online-boutique.json trong thư mục riêng của người trả lời. Không ghi đè mẫu trong forms. Chỉ nộp tệp đã xuất, không nộp bản nháp. Nếu từng xem kết quả, ghi rõ đã xem gì. Người tổng hợp sẽ đánh giá khả năng dùng phiếu.

## Quy tắc đánh giá và cách điền trực tiếp trên JSON

1. Sao chép hai tệp JSON trong forms/slot tương ứng vào thư mục trả lời riêng. Điền reviewer, reviewedAt và khai báo mức độ tiếp xúc với nhãn. Giữ nguyên mã băm đầu vào, decision và evaluationEligible.
2. Trong inputs của mỗi ứng dụng, đọc tam.json để biết nguồn, đích, cổng, giao thức và quyền mong muốn. Dùng app.json để xác định nhãn Pod. Đọc baseline.json cùng control-policies.json, ghi baselineMatchesIntent và giải thích trong baselineReasoning.
3. Với từng case-01 đến case-09, thay tập chính sách ứng dụng bằng after.json của riêng ca đó, giữ chính sách hỗ trợ. Ghi tính hợp lệ của cấu hình vào apiValid, tên dạng thay đổi vào category và lập luận vào reasoning. Không cộng dồn thay đổi giữa các ca.
4. Xét từng quan hệ trong independentLabels. Nếu quyền dự kiến sau thay đổi đúng với TAM thì ghi match. Nếu TAM từ chối nhưng cấu hình cho phép thì ghi over-permission. Nếu TAM cho phép nhưng cấu hình từ chối thì ghi under-permission. Để null khi chưa thể kết luận và giải thích trong uncertainties. Nếu cấu hình không hợp lệ, để toàn bộ nhãn của ca đó là null.
5. Mỗi người trả lại hai tệp teastore.json và online-boutique.json. Tổng cộng 9 × 21 + 9 × 27 = 432 ô nhãn. Người tổng hợp giữ nguyên từng bản trả lời, kiểm tra bất đồng và ghi lý do xử lý trước khi chốt. Đồng thuận tự động không thay thế việc kiểm tra tính độc lập.

## Đọc kết quả sau khi nhận đủ hai bộ phiếu

Dùng lệnh trong [hướng dẫn đối chiếu](evidence-scope.md#đối-chiếu-phiếu-rq1). Giữ nguyên thư mục mẫu và lưu mỗi bộ trả lời ở một thư mục riêng. Chương trình từ chối bản nháp, phiếu thay đổi trạng thái chờ duyệt hoặc phiếu có mã băm đầu vào khác với mẫu.

Đọc mục agreement của từng ứng dụng trước khi tổng hợp. Mỗi ô tương ứng với một cặp mã ca và mã quan hệ.

- counts tách các ô cùng nhận định khớp, thừa quyền, thiếu quyền, trái chiều TAM, thiếu câu trả lời và khác nhận định. Nếu có nhiều vấn đề trong một ô, chương trình ưu tiên ghi nhận nhãn trái chiều TAM, sau đó đến thiếu câu trả lời. Xem unresolved để đọc cả hai câu trả lời gốc.
- identicalLabelCases liệt kê các ca có đủ nhãn giống nhau và phù hợp với chiều của TAM. Vẫn cần xem flags để biết hai người có bất đồng về loại thay đổi, nhận định về cấu hình hay có điểm chưa chắc chắn.
- driftMarkedByEither đếm số ô có ít nhất một người nhận định thừa quyền hoặc thiếu quyền. sameCompatibleDrift đếm số ô cả hai cùng nhận định sai lệch, cùng chiều và phù hợp với TAM. driftOverlap là thương của hai số, lấy sameCompatibleDrift làm tử số. Nếu không ai đánh dấu sai lệch, giá trị là null. Khi tổng hợp hai ứng dụng, cộng riêng tử số và mẫu số trước khi chia.

Ví dụ giả định, hai người cùng chọn khớp ở 19 trong 20 ô. Ở ô còn lại, một người chọn thiếu quyền và người kia chọn khớp. Hai người trùng nhãn ở 95% số ô nhưng chưa thống nhất ở ô duy nhất được đánh dấu sai lệch. Khi đó driftOverlap bằng 0/1. Đây là số mô tả mức trùng nhau giữa hai phiếu, không dùng để tính độ chính xác của NetPolGuard hoặc tự chốt nhãn.
