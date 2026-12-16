# Đối chiếu danh tính nguồn và phạm vi đo khi hai ứng dụng cùng chạy

[Chương trình kiểm tra](../../scripts/audit_paired_identity.py) đọc 180 tệp dữ liệu từng ca theo [danh sách cặp](ec2-180/pairs.csv) và xác minh SHA-256 trước khi xử lý. [Kết quả tổng hợp](ec2-identities.json) thuộc thí nghiệm S1 trước đây. Không có lần chạy cụm mới.

| Phạm vi | Lượt Pod thăm dò | Lần đo chính | Phép đối chứng |
|---|---:|---:|---:|
| Toàn ma trận sau thay đổi | 5.760 | 50.040 | 250.200 |
| S1 sau thay đổi | 2.880 | 25.020 | 125.100 |
| Toàn ma trận sau khôi phục | 5.760 | 50.040 | 250.200 |
| Tổng | 14.400 | 125.100 | 625.500 |

Mỗi lượt Pod được tính theo lần tạo trong một phép chạy, gồm cả Pod làm nguồn đối chứng. Đây không phải số Pod cùng tồn tại. Không tính ba lượt kiểm tra nền đầu mỗi đợt. Một lần đo chính ứng với một cặp Pod và một cổng TCP. Mỗi lần có ba phép đối chứng trước và hai sau. Các lượt sau khôi phục chỉ dùng kiểm tra việc phục hồi, không đưa vào chi phí so sánh RQ2.

- Với ứng dụng có thay đổi, cả 180 cặp đều có cùng danh sách Pod gốc, Pod đích đối chứng và bản chụp chính sách giữa hai chiến lược. Đối chiếu bao gồm UID, IP, nhãn và số lần khởi động lại được ghi. Không yêu cầu UID của Pod thăm dò giống nhau giữa hai lần tạo.
- Mỗi nguồn cần đo được đối chiếu đủ bản sao. Pod thăm dò khác UID với Pod gốc nhưng trùng không gian tên, nhãn, nút và mã định danh Cilium. Nhật ký ghi nhận đã dọn các Pod thăm dò tương ứng.
- Tập kết nối chính đã ghi khớp các cặp nguồn và đích thuộc TAM của từng ứng dụng. Mỗi đối chứng kiểm tra dịch vụ lắng nghe dùng nguồn đã chỉ định và đúng Pod đích, cổng, giao thức. Hai loại đối chứng mạng dùng đúng Pod thăm dò nguồn và đích đối chứng riêng của ứng dụng.
- Trong 180 lượt S1 của ứng dụng còn lại, kế hoạch rỗng và không ghi nhận mẫu đo hay Pod thăm dò. Các quan hệ bị bỏ qua vẫn là chưa kiểm tra. Phép đối chiếu này không thay thế thu thập lưu lượng toàn cụm và không chứng minh tính đúng đắn của nhãn nghiệp vụ.

## Tái lập

Từ gốc kho mã, truyền đường dẫn thư mục chứa các thư mục đợt đo `rq-scale-*`. Không thay đổi gói gốc.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.audit_paired_identity ../reconcile-main/results
```

Trường `differences` liệt kê các cặp thay đổi danh sách Pod hoặc chính sách. Khi sai mã băm, thiếu dữ liệu, sai nguồn, đích hoặc phép đối chứng, chương trình dừng với lỗi. So sánh trên dữ liệu S1 dùng toàn bộ TAM của ứng dụng được chọn. Bộ kiểm tra S2 áp dụng cùng phép đối chiếu cho các quan hệ thực sự được chọn.
