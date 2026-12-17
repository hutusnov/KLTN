# Kiểm tra định dạng trước khi nộp phiếu RQ1

## Yêu cầu

Người đọc dùng gói slot-2 được phát riêng và xuất hai tệp teastore.json, online-boutique.json. Không lưu bản trả lời hay thông tin cá nhân vào Git. Thư mục này chỉ chứa công cụ kiểm tra và kiểm thử trên mẫu nhỏ.

## Phạm vi và cách dùng

[check_submission.py](check_submission.py) kiểm tra mã băm manifest và tệp đầu vào, trạng thái pending, 9 mã ca của từng ứng dụng, số ô và định dạng trường. Ô chưa kết luận được cần lý do. Tệp nháp và bản có tên người đánh giá bắt đầu bằng Codex AI bị từ chối. Công cụ không thể xác minh danh tính, sự độc lập hoặc nội dung lập luận. Nó không dùng đầu ra NetPolGuard để suy nhãn.

Từ thư mục gốc repo, thay hai biến bằng thư mục đã giải nén slot-2 và thư mục riêng chứa đúng hai tệp đã xuất. Bỏ tùy chọn --zip nếu chỉ kiểm tra. Tên ZIP phải mới. Không có bước tự động gửi đi.

~~~powershell
$packet = '../rq1-packet-011de5f8/viet-slot-2'
$answers = '../rq1-packet-011de5f8/answers-slot-2'
python docs/sprint-8/review-tools/check_submission.py $packet $answers --zip ../rq1-slot-2-final.zip
python -m unittest discover -s docs/sprint-8/review-tools
~~~

## Kết quả và giới hạn

Năm [kiểm thử](test_submission.py) trên dữ liệu dựng riêng đều đạt. Việc kiểm tra bản phân tích AI đã trả về lỗi đúng dự kiến, không tạo ZIP. Chưa có xác nhận nộp phiếu cá nhân. Khi đã xem kết quả hoặc nhãn trước đó, cần ghi rõ phạm vi. Người phụ trách đánh giá khả năng sử dụng sau khi nhận đủ hai bộ theo [quy trình RQ1](../../../research-design/rq1-review.md).
