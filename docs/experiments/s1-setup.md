# Thời gian chuẩn bị và kiểm tra nền của S1

[180 cặp EC2](ec2-180/README.md) được lấy từ 24 đợt có ít nhất một cặp được chấp nhận. [Dữ liệu theo đợt](s1-setup.json) tách thời gian chuẩn bị chung khỏi ba lần chạy toàn ma trận trước khi thử các thay đổi. Các khoản này phát sinh một lần mỗi đợt. Không cộng chúng vào từng cặp và không tính lại tỷ lệ giảm của S1.

| Chỉ tiêu | Nhỏ | Vừa |
|---|---:|---:|
| Đợt có dữ liệu được chấp nhận | 5 | 19 |
| Cặp đo được chấp nhận | 90 | 90 |
| Thời gian chuẩn bị ở đợt đầu (giây) | 11,48 | 235,01 |
| Trung vị chuẩn bị ở các đợt tiếp theo (giây) | 5,88 | 6,04 |
| Trung vị thời gian một lần kiểm tra nền (giây) | 188,04 | 877,17 |
| Trung vị tổng thời gian ba lần kiểm tra nền mỗi đợt (giây) | 563,73 | 2.629,89 |

**Cách đọc.** Mỗi đợt nhỏ cần khoảng 9,4 phút cho ba lần kiểm tra nền, còn đợt vừa cần khoảng 43,8 phút theo trung vị. Hai ứng dụng chạy song song. Mỗi lượt dùng thời gian thực trôi qua của cả hai ứng dụng. Trung vị của tổng ba lần được tính sau khi cộng theo từng đợt.

**Giới hạn của phép đo.** Trong mã block.py đã lưu, đồng hồ bắt đầu tại dòng 14, áp cấu hình ứng dụng ở dòng 189, chờ Deployment sẵn sàng, áp chính sách nền và hỗ trợ rồi ghi setup.json tại dòng 201. Khoảng này gồm cả kiểm tra cụm và xử lý đầu vào. Đồng hồ kết thúc trước bước lưu hiện trạng và chạy phép đo nền. Không dùng giá trị này để báo cáo riêng thời gian triển khai ứng dụng mới.

Ở đợt nhỏ đầu, 25 Deployment có tuổi khoảng 2.122 giây khi bắt đầu phép đo nền, lâu hơn nhiều so với thời gian chuẩn bị. Ở đợt vừa đầu, tuổi các Deployment khoảng 234–235 giây. Phép ước lượng tuổi so sánh thời gian tạo của Kubernetes với thời điểm khởi chạy chương trình thăm dò, có thể lệch do đồng hồ và độ phân giải giây. Trong bốn đợt nhỏ và 18 đợt vừa tiếp theo, cả 25 mã định danh Deployment đều từng xuất hiện ở đợt trước cùng quy mô. Điều này không chứng minh Pod hay máy ảo giữ nguyên.

Không suy ra tổng thời gian CI hoặc chi phí hạ tầng từ bảng này. Các đợt không có cặp hợp lệ, thời gian cấp máy, khởi tạo cụm, chờ giữa các lệnh, xuất kết quả và thu hồi tài nguyên nằm ngoài phạm vi thống kê. Để đo triển khai mới cần ghi thời điểm ngay trước lệnh triển khai đầu tiên và sau khi toàn bộ ứng dụng sẵn sàng trên môi trường sạch, trước khi áp chính sách.

## Tái lập

[Chương trình](../../scripts/scale_setup_costs.py) kiểm tra mã băm của trình chạy, đầu vào và 48 gói baseline0, baseline12 theo danh sách gốc. Chương trình đọc trực tiếp tệp nén, kiểm tra mã thoát và thời gian của 72 lượt nền. Từ thư mục gốc, dùng đường dẫn đầu ra mới.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.scale_setup_costs ../reconcile-main/results s1-setup-local.json
python -m unittest discover -s tests -p test_scale_setup_costs.py
~~~
