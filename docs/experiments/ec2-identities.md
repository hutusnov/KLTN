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

## Khi nguồn và đích cùng là một thành phần

Quan hệ r008 của TeaStore mô tả truy cập TCP/8080 từ teastore-recommender đến teastore-recommender. NetPolGuard tạo một Pod thăm dò cho mỗi bản sao nguồn và kết nối đến IP của từng Pod ứng dụng đích. Cùng tên thành phần ở hai đầu không có nghĩa tiến trình kết nối đến chính nó. Chương trình đối chiếu kiểm tra danh tính Cilium, nhãn, không gian tên và nút của từng cặp nguồn gốc và Pod thăm dò. UID và IP của các Pod thăm dò phải tách biệt với các Pod ứng dụng trong lần đo.

| Quy mô | Pod thăm dò × Pod đích mỗi lượt r008 | Toàn ma trận | S1 | Sau khôi phục |
|---|---:|---:|---:|---:|
| Nhỏ | 2 × 2 | 360 | 180 | 360 |
| Vừa | 6 × 6 | 3.240 | 1.620 | 3.240 |

Các số đếm trong ba cột cuối là số kết nối thành công. Không ghi nhận lần thử thất bại của r008. Toàn ma trận và bước khôi phục đều đo r008 trong 90 ca mỗi quy mô. S1 chỉ đo quan hệ này ở 45 lượt thay đổi TeaStore. Các lượt cùng quy mô gồm nhiều lần lặp của cùng ca.

Bộ 18 ca cũ không sửa chính sách của teastore-recommender. Kết quả trên xác nhận kết nối khi quyền này được giữ nguyên. Chưa thể suy ra kết quả sau khi xóa quy tắc của dịch vụ trong [bộ mở rộng](npguard-comparison.md). Phép đo cũng không đại diện cho lưu lượng nội bộ trong cùng một Pod.

## Pod thăm dò có xuất hiện trong EndpointSlice của Service không?

Pod thăm dò mang nhãn của nguồn cần mô phỏng. Vì vậy, chỉ đếm Pod xuất hiện trong EndpointSlice sẽ không cho biết chúng có được đánh dấu sẵn sàng phục vụ hay không. Nhóm đối chiếu riêng hai trạng thái này theo [thiết kế E0](../../research-design/research-design-details-2026-09-28.md).

Trong 180 cặp đo S2 và toàn ma trận, hai ứng dụng tạo 720 báo cáo. Có 180 báo cáo không tạo Pod do kế hoạch rỗng. [Dữ liệu tổng hợp](s2-service-membership.csv) chỉ đếm Pod thăm dò của 540 báo cáo còn lại, loại các bước xác nhận nền và khôi phục. Mỗi UID được đếm một lần, dù xuất hiện ở cả hai thời điểm hoặc trong nhiều mục.

| Quy mô | Chiến lược | Pod thăm dò | Có trong EndpointSlice cả trước và sau | Không thấy ở cả hai lần |
|---|---|---:|---:|---:|
| Nhỏ | Toàn ma trận | 1.710 | 1.260 | 450 |
| Nhỏ | S2 | 315 | 135 | 180 |
| Vừa | Toàn ma trận | 4.050 | 3.600 | 450 |
| Vừa | S2 | 495 | 315 | 180 |
| Tổng | | 6.570 | 5.310 | 1.260 |

Không Pod nào chỉ xuất hiện ở một trong hai lần kiểm tra. Với 5.310 Pod xuất hiện ở cả hai lần, mọi mục EndpointSlice ghi nhận đều có `ready=false` và `serving=false`. Với 1.260 Pod còn lại, không có mục tương ứng để đọc hai trường này. Không suy diễn rằng Pod chưa từng nhận lưu lượng giữa hai thời điểm hoặc hệ thống an toàn trước mọi cách truy cập trực tiếp.

[Thành phần thăm dò](../../src/netpolguard/runtime/dedicated.py) từ chối Service có bộ chọn khớp nguồn và bật `publishNotReadyAddresses`. [Hàm verify_probe_safety](../../src/netpolguard/runtime/runner.py) đối chiếu UID hoặc địa chỉ IP và yêu cầu `ready=false`. Cờ `readyServiceMember` do chương trình ghi sau kiểm tra. Phép đối chiếu hồi cứu đọc thêm các trường điều kiện gốc của từng mục, tính riêng mọi giá trị khác false, kể cả giá trị thiếu. Không có giám sát liên tục trong phép đo này.

Từ thư mục gốc với PYTHONPATH gồm src và thư mục gốc, đặt 18 thư mục dữ liệu đã dùng cho [đối chiếu Pod](s2-large-plan.md) ở thư mục cha. Chạy các lệnh sau với tên tệp đầu ra mới.

~~~powershell
python -m scripts.s2_service_membership .. membership-local.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-service-membership.csv membership-local.csv
python -m unittest discover -s tests -p test_s2_service_membership.py
~~~

### Điều kiện kiểm tra cho các lượt đo tiếp theo

Sau khi đối chiếu 180 cặp, nhóm bổ sung điều kiện trong `RuntimeClient.verify_probe_safety`. Nếu UID hoặc địa chỉ IP trùng Pod thăm dò trong cùng không gian tên, trường `ready` phải bằng false. Nếu có trường `serving`, giá trị cũng phải bằng false. Trường `serving` vắng mặt vẫn được giữ nguyên để tương thích với dữ liệu cũ. Khi phân tích, cột `servingNotFalse` tính cả trường hợp vắng mặt, nên chỉ kết luận có bằng chứng chưa phục vụ khi trường này được ghi rõ.

Nếu kiểm tra trước khi đo thất bại, chương trình không tiếp tục thăm dò. Nếu thất bại ở lần kiểm tra sau, chương trình lưu lỗi ổn định, không coi đây là sai lệch quyền truy cập. Khối dọn dẹp vẫn được thực hiện. Các lần đo cũ chỉ kiểm tra trực tiếp `ready`. Việc đọc lại dữ liệu gốc cho cùng tệp CSV với ba cột cảnh báo đều bằng 0, nên không loại thêm cặp nào theo hai điều kiện trên. Chưa chạy phiên bản mới trên cụm.

Kiểm tra bằng `python -m unittest discover -s tests -p test_runtime_integration.py`. Các tình huống gồm trùng riêng UID, trùng riêng IP, thiếu thông tin sẵn sàng, giá trị sai kiểu và điểm cuối thuộc Pod khác.
