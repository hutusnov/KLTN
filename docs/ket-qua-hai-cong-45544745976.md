# Kết quả khắc phục chính sách hai cổng

## Phạm vi

Ca phát triển gồm ba nguồn, đích api có hai bản sao, hai cổng TCP 8080/9090 và sáu quan hệ TAM. Không phải đánh giá độc lập trên ứng dụng nghiệp vụ hoặc hệ thống sản xuất.

## Bằng chứng

- Lượt GitHub Actions: https://github.com/hutusnov/KLTN/actions/runs/45544745976
- Commit được thử: `85aed08c4a97a8322970d6223bf72e4d77b44a29`.
- Dữ liệu tải về: `results/multiport-runtime-45544745976/`.
- Kết quả ca: `lab/evidence/runtime/remediation-multiport/verification.json`.
- Kiểm chứng bản vá: `lab/evidence/runtime/remediation-multiport/verified/verification.json`.
- Biên nhận thu hồi: `cleanup/cleanup.json`.

## Kết quả quan sát

Cấu hình ban đầu khớp TAM. Chính sách lỗi tạo đúng thừa quyền tại quan hệ outsider đến api qua TCP 8080. Bản vá bằng quy tắc được Kubernetes chấp nhận, sửa quan hệ mục tiêu và đưa toàn bộ quan hệ về khớp TAM; không ghi nhận sai lệch mới. Cổng TCP 9090 giữ quyền truy cập hợp lệ.

Thời gian lệnh đo cấu hình ban đầu: 426,895 giây; đo cấu hình lỗi: 410,812 giây; tạo đề xuất bằng quy tắc: 0,191 giây; kiểm chứng bản vá (gồm đo trước và sau): 831,873 giây. Đây là thời gian thực thi lệnh, không phải CPU time hoặc chi phí tiền. Toàn bộ ca từ chuẩn bị đến xóa namespace kéo dài khoảng 28 phút 47 giây, chưa gồm khởi tạo máy ảo/cụm.

Namespace đã được xóa. Biên nhận ghi máy `i-0e012cd6e63f53936` ở trạng thái terminated và EBS `vol-0fd3d81fd9137a562`; bước cleanup thành công chỉ sau khi mã điều phối kiểm tra volume không còn. Quyền tạm của nhánh đã được gỡ khi kiểm tra kết quả, môi trường trở lại chỉ cho phép main.

## Giới hạn và việc tiếp theo

Workflow tổng thể báo failure tại bước công bố trạng thái PR vì bộ quyết định chưa nhận diện ca remediation-multiport; bước chạy thực nghiệm, xuất bằng chứng và thu hồi đều success. Không sửa bằng chứng gốc hoặc coi toàn bộ workflow đã đạt. Cần bổ sung bộ quyết định trạng thái và kiểm tra lại trên bằng chứng đã lưu, không cần tạo lab chỉ để xử lý lỗi công bố.

Trường restored xác nhận trả lại chính sách lỗi trước kiểm chứng, không phải xác nhận cấu hình tốt sau cùng. Trạng thái được phục hồi chưa được thăm dò lại; namespace sau đó đã bị xóa. Một lần chạy ca phát triển không đủ để kết luận tỷ lệ thành công tổng quát hoặc ưu thế so với mô hình.
