# Ca phát triển bảo toàn quyền trên cổng khác

Mục đích: khảo sát giới hạn sửa luật có nhiều cổng trong propose_rule, không phải tập đánh giá độc lập. Ca được chọn sau khi đọc mã quy tắc; không được dùng để kết luận mô hình tổng quát tốt hơn quy tắc.

TAM có sáu quan hệ: frontend/control được phép tới API ở 8080 và 9090; outsider bị cấm ở 8080 nhưng được phép ở 9090. Chính sách lỗi cho cả ba nguồn vào cả hai cổng. Sai lệch dự kiến là thừa quyền outsider→API:8080. Xóa outsider khỏi toàn bộ luật sẽ làm mất quyền 9090. Cần kiểm chứng cả sáu quan hệ khi sửa.

Đã kiểm tra cấu trúc TAM và phạm vi chính sách bằng bộ kiểm tra hiện có. Chưa tạo ứng dụng lắng nghe cả hai cổng, chưa đo kết nối và chưa gọi mô hình. Không có OAM trong thư mục này; không được ghép OAM ba quan hệ của ca cũ vào TAM mới.

Các bước tiếp theo: chuẩn bị ứng dụng/đối chứng trên cụm riêng; xác minh cấu hình nền đúng cả sáu quan hệ; áp dụng fault-policy; đo full-matrix để xác nhận sai lệch dự kiến; chạy rule và mô hình với cùng dữ liệu trước sửa; lưu cả từ chối; xác minh từng đề xuất từ cùng trạng thái lỗi rồi thu hồi. Không cung cấp bản vá tham chiếu hoặc kết quả sau sửa cho mô hình.

Căn cứ chọn ca: giới hạn multi-port trong src/netpolguard/remediation/core.py, propose_rule; ngữ nghĩa from/ports của NetworkPolicy trong tài liệu Kubernetes https://kubernetes.io/docs/concepts/services-networking/network-policies/ . Đây là ca khảo sát hiện thực, chưa được gán là nhóm lỗi phổ biến từ tài liệu nghiên cứu. Không cố tình giữ bộ quy tắc yếu để tạo ưu thế mô hình: nếu mở rộng bộ quy tắc, phải cập nhật mốc so sánh và báo cáo phiên bản.

Cập nhật: bộ quy tắc đã được mở rộng để tách luật nhiều cổng và gỡ đúng cặp nguồn/cổng/giao thức. Ca này nay dùng kiểm tra bảo toàn quyền của quy tắc và so sánh tùy chọn với mô hình, không còn là ca chứng minh phải chuyển sang mô hình. Kiểm thử so sánh toàn bộ tập quyền trước/sau, bao gồm UDP trên cùng số cổng, xác nhận chỉ quyền mục tiêu bị loại bỏ. 231 kiểm thử cục bộ đạt; xác minh runtime sáu quan hệ vẫn chưa thực hiện.

Đã bổ sung scripts/prepare_multiport_fixture.py để chuẩn bị ứng dụng hai cổng trong cùng một container (giữ tương thích giới hạn không hỗ trợ sidecar của probe). Readiness kiểm tra cả 8080 và 9090. Cấu hình nền mở 8080 cho frontend/control và 9090 cho cả ba nguồn; cấu hình lỗi mở cả hai cổng cho cả ba nguồn. Đây là chính sách fixture được viết tường minh, không phải bộ sinh chính sách nền từ TAM cho ứng dụng benchmark.

Lệnh chuẩn bị (thư mục đầu ra phải mới):

```powershell
python scripts/prepare_multiport_fixture.py --namespace npg-remediation-multiport --output results/multiport-fixture-NEW
```

Đã chạy chuẩn bị tại results/multiport-fixture-20261124-01 và kiểm tra cấu trúc TAM/chính sách cùng cú pháp chương trình lắng nghe. Chưa triển khai lên cụm; baselineVerified=false. Không dùng run_remediation_lab.py hai ca cũ trực tiếp với fixture mới: cần bước đo nền và xác nhận sáu quan hệ trước khi tạo đề xuất. Các tệp kế thừa blocked.yaml không phải ca cần chạy trong thí nghiệm nhiều cổng này.
