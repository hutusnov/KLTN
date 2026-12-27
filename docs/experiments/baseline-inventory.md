# Cấu hình thực nghiệm theo ứng dụng và quy mô

Bảng đối chiếu mục 3 trang 3 của đề cương. Các số dưới đây lấy từ 21 bản ghi chạy nền toàn ma trận. Cột Service ghi số đối tượng có bộ chọn khớp ít nhất một Pod ứng dụng trên tổng số khai báo. Các cột Pod và container ghi theo thứ tự Pod / container, chỉ tính container có tên trong danh sách quan sát. Cột Deployment chỉ tính thành phần ứng dụng.

| Ứng dụng | Mức | Deployment | Service | Ứng dụng | Hỗ trợ | Thăm dò | Quan hệ TAM |
|---|---|---:|---:|---:|---:|---:|---:|
| TeaStore 1.4.2 | Nhỏ | 7 | 7/7 | 12/12 | 3/3 | 12/12 | 21 |
| TeaStore 1.4.2 | Vừa | 7 | 7/7 | 32/32 | 3/3 | 32/32 | 21 |
| TeaStore 1.4.2 | Lớn | 7 | 7/7 | 57/57 | 3/3 | 57/57 | 21 |
| Online Boutique 0.10.7 | Nhỏ | 12 | 12/12 | 12/12 | 3/3 | 7/7 | 27 |
| Online Boutique 0.10.7 | Vừa | 12 | 12/12 | 30/30 | 3/3 | 13/13 | 27 |
| Online Boutique 0.10.7 | Lớn | 12 | 12/12 | 57/57 | 3/3 | 22/22 | 27 |
| Train Ticket 0.2.1, nhóm dịch vụ | Nhỏ | 6 | 6/68 | 10/10 | 3/3 | 10/10 | 13 |
| Train Ticket 0.2.1, nhóm dịch vụ | Vừa | 6 | 6/68 | 25/25 | 3/3 | 25/25 | 13 |
| Train Ticket 0.2.1, nhóm dịch vụ | Lớn | 6 | 6/68 | 50/50 | 3/3 | 50/50 | 13 |

## Cách đọc

TeaStore và Online Boutique cùng chạy trên một nút. Ba bản ghi nền của từng ứng dụng ở mỗi mức cho cùng số đếm. Cụm lớn có 114 Pod ứng dụng và sáu Pod hỗ trợ. Kiểm tra trước thăm dò ghi 132 vị trí đã sử dụng, còn 12 Pod ngoài hai nhóm trên. Nếu 79 Pod thăm dò cùng tồn tại, tổng nhu cầu là 211 vị trí. Đây là phép tính sức chứa. Không suy ra đỉnh sử dụng thực tế từ tổng số Pod đã tạo. Chưa xác định riêng số container hệ thống từ các tệp nền EC2. Ở mức nhỏ và vừa, các tệp đã đọc không thống kê đầy đủ Pod hệ thống.

Train Ticket chạy trên cụm riêng. Ba tệp pods.txt đều ghi 12 Pod hệ thống với 12 container ngoài bảng. Mỗi mức chỉ thay đổi số bản sao ts-ui-dashboard, lần lượt 5, 20 và 45. Chỉ sáu Deployment ứng dụng có mặt. 62 Service còn lại không có Pod ứng dụng khớp bộ chọn trong mẫu. Số Service khớp nhãn chưa chứng minh đường kết nối qua Service hoạt động. Không suy rộng 13 quan hệ này thành 216 quan hệ của cấu hình đầy đủ.

## Phạm vi kiểm tra và tái lập

Chạy từ kho mã, đặt PYTHONPATH gồm src và thư mục gốc rồi chạy `python -m scripts.baseline_inventory D:/STUDY/KLTN`. Đối chiếu với [kết quả JSON](baseline-inventory.json). Mỗi hàng ghi tên thư mục hoặc ZIP nguồn. Số liệu lấy từ ba lượt baseline0–2 của các thư mục tmp/s2-1612-small-r1, tmp/s2-1712-medium-r1 và tmp/reduced25-f. Cấu hình mức vừa lấy từ expected/before.json, kiểm tra lại số bản sao với dữ liệu quan sát. Các mức còn lại dùng out/before.json. Với Train Ticket dùng [ba ZIP chạy toàn ma trận trước](ticket-scale-archives.json), một bản ghi nền mỗi mức.

Công cụ kiểm tra số bản sao theo Deployment, định danh Pod không trùng, số Pod thăm dò khớp nhật ký thu hồi và trạng thái ổn định của danh sách Pod. Không tính các lần thử kết nối thành Pod mới. Đây là mẫu kiểm tra cấu hình, không bổ sung số lần lặp cho RQ1 hoặc RQ2.
