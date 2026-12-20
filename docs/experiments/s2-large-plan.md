# Dự trù thăm dò S2 quy mô lớn

Đây là kế hoạch ngoại tuyến, chưa có số liệu thời gian hoặc độ chính xác. Mức 50–80 Pod trong mục 3 của đề cương được hiểu theo từng ứng dụng, như các đợt nhỏ và vừa. Cả hai ứng dụng cùng tồn tại trong cụm để duy trì phép kiểm tra chọn nhầm ứng dụng. Không dùng số Pod toàn cụm để gọi đây là ứng dụng 57 Pod.

| Ứng dụng | Bản sao mỗi dịch vụ được tăng | Pod ứng dụng | Pod hỗ trợ | Pod thăm dò toàn ma trận | Thử chính toàn ma trận | Pod thăm dò S2 khi thay đổi ứng dụng này | Thử chính S2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| TeaStore | 11 | 57 | 3 | 57 | 1.091 | 13 | 132 |
| Online Boutique | 6 | 57 | 3 | 22 | 357 | 3 | 12 |

Giữ nguyên teastore-db, teastore-registry, redis-cart, loadgenerator và frontend theo [cấu hình gốc](../../scripts/single_node_scale.py). Mỗi quan hệ được chọn tạo một phép thử cho từng cặp bản sao nguồn và đích. Mỗi phép thử chính có tối đa năm phép đối chứng. Các số trong bảng chỉ tính một lần đo sau thay đổi, chưa tính kiểm tra nền, khôi phục hay đo lại.

Có 120 Pod thường trú của hai ứng dụng và phần hỗ trợ. Khi hai nhánh ứng dụng thăm dò đồng thời, toàn ma trận có thể cần 199 Pod, S2 cần 133 hoặc 123 Pod, chưa gồm Kubernetes, Cilium và các thành phần hệ thống khác. Giới hạn công cụ được kiểm tra riêng cho từng tiến trình. Trước khi chạy cần đối chiếu số chỗ Pod, CPU, bộ nhớ còn trống và ràng buộc lập lịch trên từng nút làm việc. Cụm đơn nút giới hạn 110 Pod không đủ chỗ cho cấu hình này. Nếu tách ứng dụng ra từng đợt, phải báo cáo thành cấu hình khác vì thay đổi tải nền và phạm vi toàn ma trận.

[Lịch và dự trù](s2-large-plan.json) dùng lại thứ tự 18 ca của năm vòng quy mô vừa. Trong một vòng, toàn ma trận dự kiến có 18 × (1.091 + 357) = 26.064 phép thử chính. S2 có 9 × (132 + 12) = 1.296. Chênh lệch số phép thử không cho biết mức giảm thời gian. Cần xác nhận kết nối trước khi giới hạn, so khớp toàn bộ TAM với OAM sau áp dụng chính sách nền, sau đó mới đo từng cặp và kiểm tra khôi phục.

## Tái lập

Dùng đường dẫn chưa tồn tại. Tham số cuối xuất cấu hình đầu vào và lịch đầy đủ. Lệnh không kết nối Kubernetes.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.s2_large_plan large-new.json large-inputs
python -m unittest discover -s tests -p test_s2_large_plan.py
~~~

Đối chiếu mã băm đầu vào và lịch trong JSON. Bộ kiểm thử so sánh riêng từng ca với lựa chọn S2 quy mô vừa và kiểm tra số phép thử tính từ bộ lập kế hoạch với giới hạn của mô-đun thực thi. Lịch này chưa được bật trong quy trình triển khai.
