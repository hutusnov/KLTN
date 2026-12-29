# Kiểm chứng CLI trên Amazon EKS với Amazon VPC CNI

Ngày 29/12/2026, tại ap-southeast-2, nhóm thử nghiệm khả năng chuyển NetPolGuard sang môi trường Kubernetes được quản lý. Mục đích là xác nhận công cụ thực thi đúng quy trình hồi quy và giữ lại các trường hợp thiếu bằng chứng. Không gộp các lượt này vào kết quả RQ1, RQ2 hoặc tỷ lệ khắc phục bằng AI đã báo cáo.

## Môi trường và quy trình

- EKS 1.35.11-eks-609cc31, một nút m7i-flex.large. Amazon VPC CNI v1.23.3-eksbuild.2 bật NetworkPolicy và ghi sự kiện. Máy t3.micro chỉ chuyển tiếp kết nối API qua Session Manager, không phải nút Kubernetes. Máy chạy CLI dùng kubectl 1.35.0.
- Ứng dụng tổng hợp field có 5 Deployment, mỗi Deployment 1 bản sao. Ba dịch vụ reader, relay, vault và hai thành phần đối chứng witness, npg-sentinel. Mỗi lượt tạo thêm 4 Pod thăm dò. TAM ops29 phiên bản 1.
- Toàn ma trận, một lần thử cho mỗi quan hệ TCP, thời hạn 2 giây. Mỗi phép đo kèm ba kiểm tra trước và hai kiểm tra sau. Không tính kết nối đối chứng thành quan hệ TAM. Chờ 8 giây sau khi áp chính sách lỗi và sau khi vá, sau đó vẫn kiểm tra điều kiện sẵn sàng.
- r1 cho phép reader → relay:7231, r2 cho phép relay → vault:7232, r3 chặn reader → vault:7232, r4 chặn vault → reader:7233.
- Sau khi kiểm tra chính sách gốc, loại bỏ quyền truy cập của reader trong access-relay, giữ nguyên quyền của witness. Từ OAM của lượt lỗi, tạo đề xuất bằng lệnh remediation rule cho r1, so sánh tập quyền với bản gốc và kiểm tra bằng dry-run phía máy chủ. Áp dụng trong lab rồi đo lại. Cả ba lượt sau vá dùng cùng cấu hình và chính sách.

## Kết quả theo thứ tự chạy

| Lượt | Mã | Khớp | Thiếu quyền | Chưa kết luận | Thời gian ghi trong evidence (giây) |
|---|---:|---:|---:|---:|---:|
| base1 – chính sách gốc | 0 | 4 | 0 | 0 | 601,359 |
| fault1 – bỏ quyền r1 | 1 | 3 | 1 | 0 | 653,015 |
| fixed1 – sau vá | 3 | 2 | 0 | 2 | 755,766 |
| fixed2 – thử lại | 3 | 0 | 0 | 4 | 323,907 |
| fixed3 – sau khi nối lại đường hầm | 0 | 4 | 0 | 0 | 360,890 |

Ở fixed1, sáu lệnh đối chứng kubectl exec vượt 17 giây. Hai quan hệ r2 và r3 chưa đủ bằng chứng dù kết nối chính đúng kỳ vọng. Ở fixed2, kết nối TLS với API bị gián đoạn trước khi đo. Bốn Pod được kiểm tra tên và mã lượt chạy rồi xóa thủ công. Sau khi mở lại đường hầm, fixed3 khớp cả bốn quan hệ, không ghi nhận sai lệch mới. CLI tự xóa 16/20 Pod trong cả đợt. Ảnh chụp cuối chỉ còn năm Pod ban đầu.

Thời gian trên là totalDurationSeconds của quá trình chạy, gồm thao tác với API, kiểm tra và thu dọn. Thời hạn kết nối TCP 2 giây chỉ áp dụng trong Pod. Không dùng các thời gian này để so sánh chi phí hai chiến lược hoặc hai CNI.

## Phạm vi kết luận

CLI đã chạy đầu cuối trên cấu hình EKS này và phân biệt được sai lệch với tình huống thiếu bằng chứng. Chỉ một trong ba lượt sau vá cho kết luận đầy đủ. Đây là một bản vá theo luật được đo lại, không phải ba bản vá độc lập. Chưa đủ cơ sở kết luận độ ổn định trên các cụm khác, nhiều nút, lưu lượng lớn hoặc dự án sản xuất. Cần theo dõi đường kết nối API và thu dọn theo mã lượt chạy khi kết nối bị ngắt. Xem [điều kiện vận hành và giới hạn bộ đọc nhật ký](../../infra/eks-vpc/README.md).
