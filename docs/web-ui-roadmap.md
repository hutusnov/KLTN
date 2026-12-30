# Hướng phát triển sau khóa luận

Phạm vi hiện tại là một máy chủ cục bộ, một context đã khai báo và các namespace được phép. Các kết quả trong [báo cáo kiểm thử giao diện](experiments/web-ui-live.md) không đánh giá vận hành nhiều cụm hay nhiều người dùng.

## Nội dung đề xuất cho mục Hướng phát triển ở chương 6

Trong phạm vi khóa luận, NetPolGuard được kiểm chứng trên các môi trường Kubernetes thử nghiệm. Mỗi phiên giao diện làm việc với một cụm được xác định trước. Khi vận hành trên nhiều cụm, cần gắn từng ma trận truy cập mục tiêu và kết quả quan sát với đúng cụm, phiên bản ứng dụng và thời điểm đo. Việc đối chiếu giữa các môi trường chỉ có ý nghĩa khi xác định được các thành phần tương ứng và phạm vi kiểm thử chung.

Một hướng phát triển khác là tách quyền xem kết quả, quyền khai báo kết nối và quyền thực hiện thăm dò. Cần đánh giá khả năng giới hạn quyền của thành phần thực thi, nhất là khi tạo Pod và truy xuất trạng thái chính sách mạng. Có thể bổ sung kiểm thử định kỳ và cảnh báo khi phát hiện sai lệch. Cơ chế cảnh báo cần phân biệt sai lệch đã xác nhận với trường hợp thiếu bằng chứng do lỗi hạ tầng.

## Kế hoạch P2 và điều kiện nghiệm thu

| Thứ tự | Hạng mục | Điều kiện kiểm chứng |
|---|---|---|
| 1 | Quản lý nhiều cụm | Hai cụm có namespace và nhãn trùng nhau. Đổi cụm phải xác nhận lại, không dùng nhầm TAM, OAM hoặc thông tin xác thực. |
| 2 | Phân quyền | Người chỉ xem không thể tạo Pod, người chạy chỉ được thao tác trong phạm vi cấp phép. Ghi nhận danh tính, thời gian, cấu hình và kết quả. |
| 3 | Kiểm thử định kỳ | Giới hạn số lượt đồng thời, tài nguyên và thời gian. Xử lý gián đoạn, kiểm tra Pod còn sót và thử tình huống thu hồi quyền giữa lượt. |
| 4 | Cảnh báo và dịch vụ dùng chung | Kiểm tra phân tách dữ liệu, xác thực, bảo vệ đường truyền và nhật ký. Đánh giá số cảnh báo trùng, độ trễ và chi phí trước khi triển khai rộng. |

Các hạng mục trên là đề xuất nghiên cứu tiếp theo. Chưa có kết quả thực nghiệm để kết luận mức độ đáp ứng trong môi trường doanh nghiệp.
