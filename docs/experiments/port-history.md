# Thử nghiệm bổ sung theo cổng và giao thức

Hai phép thử dưới đây độc lập với bộ 180 cặp S1. Ca TCP là một lần kiểm chứng bổ sung cho phương pháp theo quy tắc, tách khỏi [sáu lượt kiểm chứng trước](rq3-history.md). Ca UDP chỉ minh họa điều kiện kết luận. [Kết quả tính lại](port-history.json) và [mã đối chiếu](../../scripts/audit_port_history.py).

## Thu hồi một quyền trong quy tắc có hai cổng

Lượt 45544745976 chạy trên một nút Kubernetes v1.33.0, Cilium 1.18.3. TAM gồm ba nguồn frontend, control và outsider cùng truy cập API trên TCP 8080 và 9090. Chỉ outsider tới TCP 8080 phải bị từ chối. Mỗi lượt kiểm tra sáu quan hệ trên 12 cặp Pod theo cổng, thử ba lần mỗi cặp, thời hạn hai giây, cách nhau một giây. Mỗi lượt có 36 phép thử chính.

| Giai đoạn | Kết nối thành công | Hết thời gian chờ | Đối chiếu TAM |
|---|---:|---:|---|
| Nền | 30 | 6 | Khớp 6/6 |
| Áp dụng chính sách lỗi | 36 | 0 | Thừa quyền outsider tới 8080 |
| Đo lại trước sửa | 36 | 0 | Tái hiện đúng sai lệch |
| Sau sửa | 30 | 6 | Khớp 6/6 |

Quy tắc lỗi cấp cả hai cổng cho cả ba nguồn. Nếu loại outsider khỏi cả quy tắc thì quyền hợp lệ trên 9090 cũng bị mất. Phương pháp theo quy tắc tách hai cổng, giữ ba nguồn trên 9090 và chỉ cho phép frontend cùng control trên 8080. Kubernetes tiếp nhận bản vá. Sau thăm dò, nội dung chính sách lỗi được khôi phục. Không có phép đo sau hoàn tác trong lượt này.

Mã hiện tại tạo lại đúng nội dung chính sách đã xác minh. Bước thực thi có mã thoát 0 nhưng toàn bộ quy trình GitHub Actions gốc ghi nhận thất bại. Lần đối chiếu ngoại tuyến sau đó không thay đổi trạng thái lịch sử. Không tính lượt này là một lần CI thành công hoặc kết quả của mô hình sinh bản vá.

## UDP 9999

Bộ dữ liệu ngày 13/10/2026 ghi ba quan hệ, mỗi quan hệ thử ba lần, thời hạn 1,5 giây, cách nhau 0,2 giây. Sáu lần có phản hồi và ba lần hết thời gian chờ. Báo cáo gốc đánh dấu hai quan hệ khớp và một chưa xác định. Cả chín lần đều thiếu bản ghi đối chứng riêng của từng lần thử theo tiêu chí hiện tại. Khi dựng lại OAM từ dữ liệu thô, cả ba quan hệ đều chưa đủ bằng chứng, mã thoát 3. Không suy ra chính sách đã chặn UDP chỉ từ việc thiếu phản hồi. Không đưa các lượt này vào chỉ số RQ1.

## Tái lập

Chạy từ gốc kho mã với thư mục kết quả gốc. Không cần kết nối cụm. Chương trình từ chối ghi đè tệp đích.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.audit_port_history ../reconcile-main/results port-history-local.json
Compare-Object (Get-Content docs/experiments/port-history.json) (Get-Content port-history-local.json) -SyncWindow 0
```
