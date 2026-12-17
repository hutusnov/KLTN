# Kiểm tra kết nối trước khi áp chính sách ứng dụng

Mục đích là kiểm tra riêng từng cặp Pod có thể kết nối TCP trước khi áp chính sách ứng dụng. Một kết nối đã hỏng ở bước này cần được điều tra trước khi đánh giá tác động của chính sách. Đây là kế hoạch cho đợt đo riêng. Chưa có phép đo mới.

[Báo cáo EKS E1](../eks/runs/e1-20261214144050.md) ghi nhận 14/14 đường cần cho phép trên TeaStore và 16/16 trên Online Boutique trước khi áp chính sách, mỗi Deployment có một bản sao. Hai TAM của E1 trùng với TAM dùng trong kế hoạch này. Số bản sao và cụm khác nhau nên không dùng kết quả E1 để xác nhận trạng thái trước chính sách cho các cặp EC2 đã đo.

## Đầu vào dự kiến

| Quy mô | Ứng dụng | Quan hệ cần cho phép / từ chối sau khi áp chính sách | Cặp Pod tương ứng | Tổng lần thử chính |
|---|---|---:|---:|---:|
| Nhỏ | TeaStore | 14 / 7 | 44 / 12 | 56 |
| Nhỏ | Online Boutique | 16 / 11 | 16 / 11 | 27 |
| Vừa | TeaStore | 14 / 7 | 324 / 32 | 356 |
| Vừa | Online Boutique | 16 / 11 | 88 / 29 | 117 |

Từng quan hệ được triển khai thành tích số bản sao ở nguồn và đích. Mỗi cặp thử một lần với thời hạn TCP một giây. Không cộng các bước đối chứng vào cột cuối. Cấu hình cụ thể được lưu ở plan.json. Để tạo đầu vào ngoại tuyến từ gốc kho mã, dùng thư mục đích mới.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.pre_policy_scale small open-plan-small
python -m scripts.pre_policy_scale medium open-plan-medium
python -m unittest discover -s tests -p test_pre_policy_scale.py
~~~

## Điều kiện chạy trên cụm riêng

Chỉ dùng cụm kind một nút với Cilium và hai không gian tên dành riêng cho thử nghiệm, kltn-s4-teastore và kltn-s4-online-boutique, có nhãn netpolguard-lab=rq-single. Dùng môi trường biệt lập, không công khai ứng dụng ra ngoài. Trong từng thư mục inputs của kế hoạch, triển khai app.json và sentinel.json tương ứng. Chính sách duy nhất trong mỗi không gian tên là npg-sentinel-ingress để kiểm tra kết nối đối chứng tới Pod sentinel trên TCP 8090 và 8091. Không áp dụng chính sách dành cho ứng dụng hay npg-witness-access trong bước này. Không gỡ chính sách ở cụm đang dùng để thay thế việc tạo môi trường riêng.

Từ bản mã Git đã chốt, khi đã có môi trường được phép sử dụng, chạy lệnh dưới đây với đường dẫn mới. Thay small bằng medium nếu triển khai quy mô vừa. Chương trình không tạo cụm, không triển khai ứng dụng và không thay đổi chính sách. Bộ thăm dò tạo và dọn các Pod chuyên dụng. Người vận hành chịu trách nhiệm dọn môi trường sau khi xuất bằng chứng.

~~~powershell
python -m scripts.pre_policy_scale small open-check-small --context $LabContext --kubeconfig $LabConfig
~~~

## Cách đọc

1. Giữ nguyên TAM. Trước khi áp chính sách ứng dụng, cả 48 quan hệ đều phải kết nối được. Vì thế 30 quan hệ cần cho phép được ghi nhận khớp và 18 quan hệ cần từ chối được ghi nhận thừa quyền so với trạng thái đích. Mã thoát 1 của từng phép đo toàn ma trận là kết quả dự kiến ở bước này. Không tính các sai lệch này là lỗi RQ1.
2. Chỉ khi đủ bản sao, đúng tập chính sách, đủ đối chứng, đúng danh tính nguồn, mọi cặp đều kết nối và dữ liệu gốc tái lập được OAM, chương trình mới ghi pre-policy.json với allPathsConnected=true. Thiếu tệp này nghĩa là chưa xác nhận. Trường baselineAccepted vẫn là false.
3. Lưu riêng bằng chứng. Áp chính sách nền và đầy đủ chính sách hỗ trợ, sau đó chạy quy trình kiểm tra nền toàn ma trận. Chỉ tiến hành đột biến khi mọi quan hệ khớp TAM. Không cộng thời gian bước chuẩn bị này vào nhánh S1 hoặc S2.

Khi kiểm tra ngoại tuyến bằng hai thư mục baseline0 của S2 vòng nhỏ đầu tiên, hàm measure từ chối cả hai do tập chính sách đã bao gồm chính sách ứng dụng. Đây chỉ là kiểm tra khả năng nhận biết dữ liệu sai giai đoạn.
