# Thử nghiệm ngoại tuyến S2 trên 16 đích khác

**Câu hỏi.** Khi thay đổi chính sách Ingress ở các đích khác hai dịch vụ đã đo, có quan hệ nào mà mô hình dự đoán thay đổi quyền nhưng S2 bỏ qua không?

[Thuật toán S2](../../src/netpolguard/probe_planner/relation_pilot.py) được chốt ở commit 8071e79d trước khi sinh các ca này. Với chính sách Ingress, S2 lấy hợp các đích khớp bộ chọn cũ hoặc mới trong namespace của chính sách. Với Egress, S2 xét nguồn tương tự. Khi có nhiều thay đổi, S2 hợp các tập quan hệ. TAM thay đổi, thiếu Deployment, thay đổi tài nguyên ngoài NetworkPolicy hoặc bộ chọn đích ngoài matchLabels sẽ dẫn đến chọn toàn ma trận. Tập rỗng không đưa ra kết luận CI.

## Dữ liệu và phép so sánh

[Chương trình tạo ca](../../scripts/rq2_extended_pilot.py) loại app-teastore-auth và app-adservice khỏi tập đích bị sửa. Với mỗi chính sách còn lại, tạo riêng ba thay đổi từ cùng bản nền.

- **missing-rule** xóa quy tắc Ingress duy nhất, giữ chính sách để xét nguy cơ thiếu quyền.
- **extra-peer** thêm nguồn có nhãn npg-helper=npg-outsider để xét nguy cơ thừa quyền.
- **duplicate-peer** lặp lại nguồn đã được phép nhằm tạo đối chứng thay đổi cấu hình nhưng giữ nguyên tập nguồn.

Có 6 đích TeaStore và 10 đích Online Boutique. Hai quy mô dùng lại 48 thay đổi, tạo 96 dòng trong [bảng đối chiếu](rq2-pilot.csv). Mã băm afterSha256 tính trên danh sách chính sách ứng dụng sau thay đổi. Mô hình sử dụng nhãn mẫu Pod của Deployment và các chính sách đối chứng. Số lần thử chính dự kiến bằng tổng tích số bản sao nguồn và đích của các quan hệ được chọn.

| Quy mô | S0 toàn ma trận | S1 theo namespace | S2 theo quan hệ | Giảm dự kiến S2 so với S0 |
|---|---:|---:|---:|---:|
| Nhỏ | 3.984 | 1.818 | 225 | 94,35% |
| Vừa | 22.704 | 9.918 | 1.275 | 94,38% |

Trên mỗi quy mô, [bộ diễn giải chính sách](../../src/netpolguard/mutations/model.py) dự đoán 44 lượt quan hệ đổi quyền trong 31 ca. S2 chọn đủ 44 lượt. Trong 17 ca không đổi quyền theo mô hình có 16 đối chứng và một ca xóa quy tắc của teastore-webui. [TAM TeaStore](../../benchmarks/extended-candidates-v2/teastore/tam.json) chỉ khai báo r021 từ npg-outsider đến teastore-webui TCP/8080 với kỳ vọng từ chối. Không có quan hệ cho phép đến đích này để phát hiện mất quyền. Cần xác nhận nhu cầu nghiệp vụ trước khi thêm quan hệ vào TAM.

## Giới hạn và cách tái lập

Cả hai phương pháp dùng chung nhãn và giả định cấu hình. Kết quả chỉ là kiểm tra tính nhất quán trên mô hình, chưa có nhãn độc lập hoặc quan sát thực thi. 48 ca là biến thể của ba phép thay đổi trên cùng hai ứng dụng, chưa kiểm chứng Egress trên cụm, thay đổi liên namespace hoặc nhãn Pod biến động. Không cộng vào 180 cặp EC2. Không suy ra thời gian giảm từ số lần thử. S2 chưa được nối vào CLI hay CI.

Từ gốc kho mã với các phụ thuộc dự án đã cài, chọn đường dẫn CSV chưa tồn tại.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_extended_pilot rq2-pilot-local.csv
python -m unittest discover -s tests -p 'test_relation_pilot.py'
~~~

Bước kiểm chứng thực thi cần chọn trước các đích có nhiều nguồn, một đối chứng, một trường hợp xóa chính sách và một trường hợp đổi đích. Kiểm tra nền, đối chiếu cả ba chiến lược trên cùng trạng thái và khôi phục sau từng ca. Giữ nguyên TAM khi so sánh, lưu phiên bản riêng nếu bổ sung ý định kết nối.
