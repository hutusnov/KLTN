# RQ2 – Phạm vi thăm dò khi chính sách Ingress thay đổi

## Kết quả đã đo

Trong [180 cặp EC2](ec2-180/README.md), [bộ lập kế hoạch](../../src/netpolguard/probe_planner/planning.py) dùng quy tắc `namespace-endpoints-v1`. Khi chỉ một chính sách của một ứng dụng thay đổi, đồ thị nối namespace với các workload và các quan hệ liên quan. Cả 21 quan hệ TeaStore hoặc 27 quan hệ Online Boutique trong namespace tương ứng đều được chọn. Từng kế hoạch đã được đối chiếu với các mã quan hệ thực sự xuất hiện trong OAM.

Hai ứng dụng chạy song song. Ở quy mô vừa, khi thay đổi TeaStore, phép đo vẫn thử 356/473 cặp Pod và trung vị thời gian chỉ giảm 1,14%. Với Online Boutique, phép đo còn 117/473 cặp Pod và giảm 61,75%. Hai mức tiết kiệm khác nhau phù hợp với việc TeaStore chiếm phần lớn thời gian thăm dò. Các số này chưa tách riêng ảnh hưởng của từng yếu tố.

## Thử lựa chọn theo đích trên dữ liệu lưu trữ

[Chương trình so sánh](../../scripts/compare_scaled_plans.py) xét từng thay đổi Ingress đơn lẻ với nhãn workload cố định. Với cả bản cũ và bản mới, tìm đích khớp podSelector trong namespace của chính sách. Lấy hợp hai tập đích rồi giữ mọi quan hệ TAM tới các đích đó, kể cả quan hệ dự kiến từ chối. Cách lấy hợp giữ lại đích cũ khi xóa chính sách hoặc đổi bộ chọn. Số lần thử dự kiến của từng quan hệ bằng số bản sao nguồn nhân số bản sao đích. Nhãn sai lệch chỉ dùng để đánh giá sau khi chọn.

| Quy mô | Toàn ma trận đã đo | Theo namespace đã đo | Theo đích dự kiến | Giảm dự kiến so với toàn ma trận | Sai lệch quan sát nằm ngoài tập chọn |
|---|---:|---:|---:|---:|---:|
| Nhỏ | 7.470 | 3.735 | 360 | 95,18% | 0/80 |
| Vừa | 42.570 | 21.285 | 2.160 | 94,93% | 0/80 |

Các cột số lần thử chỉ tính thăm dò chính. [Bảng từng cặp](rq2-destination.csv) lưu cả quan hệ được chọn và sai lệch toàn ma trận. Cả 9 ca TeaStore chỉ thay đổi app-teastore-auth, liên quan r010 và r015. Cả 9 ca Online Boutique chỉ thay đổi app-adservice, liên quan r008 và r017. Việc lặp năm vòng ở hai quy mô không làm tăng số đích khác nhau.

**Giới hạn.** Đây là phép tính lại kế hoạch trên mẫu đã biết. Chưa đo thời gian, đối chứng hoặc độ ổn định của cách mới trên cụm. Không sử dụng mức giảm dự kiến làm kết quả thực nghiệm. Không thay đổi logic quyết định CI hay quy tắc đã dùng cho 180 cặp. Với Egress, bộ chọn ngoài matchLabels hoặc thiếu thông tin Deployment cần thiết, phép thử ngoại tuyến chọn toàn bộ. Chưa hỗ trợ thay đổi nhãn đồng thời, chuỗi nhiều thay đổi hoặc thay đổi liên namespace trong phép so sánh này.

## Tái lập và bước tiếp theo

Sau khi cài phụ thuộc của dự án, chạy từ gốc kho mã. Tệp JSON đầu ra phải chưa tồn tại.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.compare_scaled_plans plans.json
python -m unittest discover -s tests -p 'test_scaled_selection.py'
~~~

Khi có đầy đủ dữ liệu gốc, dựng lại CSV bằng lệnh sau.

~~~powershell
python -m scripts.replay_destination_plans results/rq-scale-verified-180 replay.csv
~~~

Trước khi đo tiếp, nên bổ sung các đích khác, thay đổi đồng thời bộ chọn và nhãn, chính sách chồng lấn và ca liên namespace. Với trường hợp chưa xác định được phạm vi, giữ toàn ma trận. Đo phiên bản mới trong đợt riêng, giữ nguyên đối chứng, cấu hình và thứ tự cân bằng. Báo số sai lệch bị bỏ sót cùng với số lần thử và thời gian thực tế.

[Thử nghiệm S2 trên 16 đích bổ sung](rq2-pilot.md)
