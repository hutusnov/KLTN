# NetPolGuard — kết quả kiểm thử CI

**Đọc lại bằng chứng đã lưu; không chạy thăm dò hoặc tạo lab mới.**

Kết quả bộ kiểm thử: **ĐẠT KỲ VỌNG**.

Các ca chặn sai và mở thừa là lỗi được tạo có chủ đích. Bộ kiểm thử đạt khi nhận diện đúng lỗi; điều đó không có nghĩa mọi chính sách đều phù hợp TAM.

Mã nguồn: `8a9f118af7ebf514218868906276da5724bb7631`. Thời gian bộ kiểm thử: 616.869 giây (gồm kiểm tra sẵn sàng và khôi phục).

| Ca | Đối chiếu kỳ vọng | Mã thoát | So khớp | Thừa quyền | Thiếu quyền | Chưa kiểm tra / chưa kết luận | Số probe / lần thử | Thời gian ca (s) |
|---|---|---|---|---|---|---|---|---|
| baseline | Đạt | 0 | 3 | 0 | 0 | 0 / 0 | 6 / 18 | 203.415 |
| blocked | Đạt | 1 | 2 | 0 | 1 | 0 / 0 | 6 / 18 | 204.393 |
| open | Đạt | 1 | 2 | 1 | 0 | 0 / 0 | 6 / 18 | 194.347 |

## Quan hệ cần chú ý

| Ca | Quan hệ | Nguồn → đích | Cổng/giao thức | TAM | Quan sát | Phân loại | Lý do |
|---|---|---|---|---|---|---|---|
| blocked | frontend-to-api | frontend → api | 8080/TCP | allow | deny | Thiếu quyền | controlled_tcp_timeout |
| open | outsider-to-api | outsider → api | 8080/TCP | deny | allow | Thừa quyền | consistent_success |

Khôi phục chính sách nền: thành công. Thăm dò lại sau khôi phục: không.

## Bằng chứng

- `evidence/runtime/<ca>/`: TAM, OAM, báo cáo và nhật ký thăm dò.
- `evidence/runtime/verification.json`: kết luận theo từng ca và nhật ký điều phối.
- `source.json`, `source.tar.gz`: mã commit, bản nguồn và mã băm.
- `export-verified.json`: mã băm bản xuất; biên nhận thu hồi nằm trong artifact `aws-cleanup-*`.

Kết quả chỉ kiểm chứng ba ca chức năng trên cụm nhỏ; không phải số liệu RQ1/RQ2 trên các ứng dụng đánh giá.
