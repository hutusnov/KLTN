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

## Đo riêng thời gian triển khai mới

Tùy chọn `--deploy-fresh` thay thế bước triển khai app.json thủ công ở trên. Chỉ dùng trên cụm kind một nút riêng cho thí nghiệm. Chuẩn bị trước hai không gian tên đã gắn nhãn và hai chính sách sentinel từ đúng gói đầu vào. Giữ các không gian tên trống ngoại trừ tài khoản dịch vụ mặc định và chính sách sentinel. Không dùng tùy chọn này nếu ứng dụng đã triển khai. Không dùng trên môi trường có dữ liệu cần bảo vệ.

~~~powershell
python -m scripts.pre_policy_scale small open-fresh-small --context $LabContext --kubeconfig $LabConfig --deploy-fresh
~~~

Chương trình kiểm tra cả hai không gian tên trước khi tạo tài nguyên. Sau đó chương trình dùng lệnh create riêng cho từng đối tượng, tạo ServiceAccount trước các đối tượng còn lại trong mỗi ứng dụng. Mốc bắt đầu nằm sau bước kiểm tra cụm và trước khi tạo tài nguyên ứng dụng đầu tiên. Mốc kết thúc là lần kiểm tra xác nhận cả 25 Deployment của hai ứng dụng cùng đáp ứng số bản sao yêu cầu. Chương trình đối chiếu UID, thế hệ cấu hình và số bản sao hiện có, đã cập nhật, sẵn sàng và khả dụng. Khoảng nghỉ giữa các vòng kiểm tra là hai giây.

Tệp deployment.json ghi giờ UTC, UID của không gian tên và Deployment, số bản sao, thời hạn và các khoảng thời gian đo bằng đồng hồ đơn điệu. Chỉ sử dụng deploymentSeconds khi complete bằng true. createSeconds là thời gian tính từ cùng mốc tới khi tạo xong đối tượng cuối. observedReadySeconds là mốc lần đầu quan sát từng ứng dụng sẵn sàng tính từ lúc bắt đầu chung. Các thời gian này chồng lấn, không cộng lại. Khoảng đo bao gồm chi phí gọi kubectl tuần tự và thời gian chờ, không bao gồm tạo máy, cụm, không gian tên, chính sách sentinel hay thăm dò kết nối. Chưa kiểm soát tình trạng lưu sẵn ảnh container trên nút.

Nếu tạo dở hoặc không chờ được đủ bản sao, giữ nhật ký và dọn môi trường thử nghiệm riêng sau khi thu bằng chứng. Chương trình không ghi đè các đối tượng có sẵn hay tự xóa không gian tên. Một lượt triển khai hoàn tất vẫn cần kiểm tra kết nối trước chính sách và xác nhận cấu hình nền. Không thay thế các mốc setup.json trong [24 đợt lịch sử](s1-setup.md) bằng phép đo mới.

## Đối chiếu cổng trước triển khai

Chạy `python -m scripts.benchmark_ports` từ gốc kho mã. Bước chuẩn bị của pre_policy_scale cũng tự kiểm tra cấu hình và lưu ports.json trong thư mục đầu vào từng ứng dụng. Các phép kiểm tra áp dụng cho ba bộ thử TCP có Service, một Deployment đích cho mỗi Service và một quan hệ từ npg-outsider dự kiến bị từ chối ở mỗi đích. Đây là quy ước của bộ thử, không áp đặt lên TAM của người dùng.

| Ứng dụng | Deployment kể cả hỗ trợ | Tham chiếu ảnh khác nhau có SHA-256 | Quan hệ TAM | Cổng đích theo Deployment | Kiểm tra sẵn sàng tại cổng đích |
|---|---:|---:|---:|---:|---|
| TeaStore | 10 | 8 | 21 | 7 | 7 TCP |
| Online Boutique | 15 | 13 | 27 | 11 | 9 gRPC, 1 HTTP, 1 TCP |
| Train Ticket | 71 | 47 | 216 | 68 | 68 TCP |

Cấu hình nhỏ và vừa của hai ứng dụng đầu cho cùng ánh xạ. Đích được tính theo Deployment và cổng TCP. Online Boutique có hai Service frontend và frontend-external cùng chuyển từ 80 đến 8080 trên một đích. Service emailservice chuyển từ 5000 đến 8080. Thăm dò trực tiếp Pod dùng cổng 8080 ở cả hai đích. Kiểm tra gRPC và HTTP trong bảng thuộc cấu hình sẵn sàng của ứng dụng. Các phép thử TAM ở đây đều kết nối TCP.

Trên Train Ticket, hai nguồn hỗ trợ npg-witness và npg-outsider không có readinessProbe. Nguồn đối chứng được kiểm tra qua các kết nối thực tế khi đo. Việc khai báo đúng cổng và mã băm ảnh chưa xác nhận được khả năng tải ảnh, khởi động dịch vụ hay kết nối. Phải chạy bước kiểm tra trên cụm trước khi chấp nhận nền. Tái lập kiểm thử bằng `python -m unittest discover -s tests -p test_benchmark_ports.py` và `python -m unittest discover -s tests -p test_pre_policy_scale.py`.

## Khả năng truy xuất thông tin ảnh Train Ticket

Ngày 18/12/2026, nhóm kiểm tra từ máy cá nhân 47 tham chiếu ảnh trong app.json. Trong đó 46 tham chiếu trùng với [danh sách ảnh ứng dụng](../../benchmarks/applications/train-ticket/image-lock.json). Ảnh Python còn lại dùng cho các Pod hỗ trợ. Tập lệnh gửi HEAD tới Docker Hub theo mã băm đã ghim và kiểm tra mã HTTP, loại nội dung và Docker-Content-Digest.

[Lượt đầu](ticket-registry.json) có 45 phản hồi hợp lệ. Hai yêu cầu cho ts-train-service và ts-travel2-service gặp lỗi kết nối. Khi [thử lại riêng hai ảnh](ticket-registry-retry.json), cả hai trả HTTP 200 và đúng mã băm. Như vậy cả 47 tham chiếu đều có ít nhất một lượt được xác nhận. Đây là bằng chứng về thông tin phiên bản tại thời điểm kiểm tra. Chưa kiểm tra kiến trúc ảnh, tải các lớp dữ liệu, giải nén hoặc khởi động trên nút thử nghiệm. Không suy ra nhu cầu dung lượng đĩa từ kết quả này.

Lệnh đầu tạo hồ sơ mới. Chỉ chạy lệnh thứ hai nếu có ảnh chưa xác nhận. Lệnh kiểm thử cuối đọc hồ sơ đã lưu, không kết nối Docker Hub.

~~~sh
python -m scripts.ticket_registry registry-new.json
python -m scripts.ticket_registry retry-new.json --retry registry-new.json
python -m unittest discover -s tests -p "test_ticket_registry.py"
~~~
