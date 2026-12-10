# Gói rà soát nhãn ứng viên

Chỉ gửi `inputs/` và một bộ phiếu `forms/slot-1` hoặc `forms/slot-2` cho mỗi người. Giữ `candidate-labels/` riêng đến khi nhận cả hai bản lập luận. Không gửi cả thư mục này.

Kiểm tra mã băm đầu vào; tự xét baseline, chính sách đối chứng và cấu hình sau từng ca. Điền mọi quan hệ TAM: match, over-permission hoặc under-permission; nếu chưa xác định được, giữ null và ghi lý do. Xét cả ingress và egress; không suy deny cho ngoài TAM. Ca API không hợp lệ phải ghi lý do, không gán nhãn kết nối.

Ghi người thực hiện, thời gian, lập luận và việc từng xem nhãn ứng viên. Lưu câu trả lời vào thư mục mới, không sửa phiếu gốc. Sau hai bản trả lời mới đối chiếu nhãn và ghi cách giải quyết bất đồng; không dùng detector làm trọng tài. TAM có expected allow/deny là ý định cần cung cấp, khác với nhãn sai lệch được giữ riêng.

Tách thư mục không phải kiểm soát truy cập hay bảo đảm độc lập. Đây là phiếu trống, chưa có rà soát thực tế, chưa chạy runtime, chưa duyệt dùng cho đánh giá chính.
