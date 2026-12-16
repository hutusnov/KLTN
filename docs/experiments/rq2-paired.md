# RQ2 – Thay đổi đồng thời hai chính sách Ingress

Ngày 17/12/2026, nhóm mở rộng [phép thử từng đích](rq2-pilot.md) tại mã nền 853b815c. Câu hỏi đặt ra là khi cả hai ứng dụng cùng thay đổi, việc chọn theo quan hệ còn thu hẹp được phạm vi kiểm tra hay không. Đây là phép tính ngoại tuyến trên cấu hình triển khai, không có OAM mới. Không gộp với 180 cặp S1 hoặc 18 cặp S2 trên EC2.

## Thiết kế

Giữ nguyên nhãn Deployment và TAM. Loại hai đích từng dùng trong 18 ca EC2. Trong 16 đích còn lại, chọn một đích để xóa quy tắc cho phép và một đích khác để thêm nguồn ngoài ứng dụng. Đổi vai hai đích tạo cấu hình khác. Mỗi tổ hợp xuất phát từ cùng bản nền. Có 16 × 15 = 240 tổ hợp, dùng lại ở hai quy mô. Cột target trong [dữ liệu](rq2-paired.csv) ghi đích bị xóa quy tắc trước dấu cộng.

Với từng tổ hợp, bộ lập kế hoạch nhận hai phiên bản cấu hình. Mô hình tĩnh evaluate tính lại kết nối ở phiên bản sau để tìm quan hệ khác TAM. Kiểm tra chéo kế hoạch và sai lệch với hợp hai tập tương ứng của các ca riêng. Mỗi quan hệ được chọn đóng góp số bản sao nguồn nhân số bản sao đích vào số lần thử chính dự kiến, chưa tính đối chứng và thử lại.

## Tổng số lần thử chính dự kiến

| Quy mô | Phạm vi sửa | Tổ hợp | Toàn ma trận | S1 theo không gian tên | S2 theo quan hệ |
|---|---|---:|---:|---:|---:|
| Nhỏ | TeaStore | 30 | 2.490 | 1.680 | 500 |
| Nhỏ | Online Boutique | 90 | 7.470 | 2.430 | 450 |
| Nhỏ | Cả hai | 120 | 9.960 | 9.960 | 1.300 |
| Vừa | TeaStore | 30 | 14.190 | 10.680 | 3.140 |
| Vừa | Online Boutique | 90 | 42.570 | 10.530 | 1.998 |
| Vừa | Cả hai | 120 | 56.760 | 56.760 | 7.612 |

Khi mỗi ứng dụng có một đích thay đổi, S1 chọn cả hai không gian tên nên phải kiểm tra đủ 48 quan hệ. S2 chỉ chọn các quan hệ đi tới hai đích. Tính trên tổng số lần thử của 120 tổ hợp này, mức giảm dự kiến so với toàn ma trận là 86,95% ở quy mô nhỏ và 86,59% ở quy mô vừa. Chưa đo mức giảm thời gian.

Ở mỗi quy mô, S2 chọn đủ 660 lượt quan hệ sai lệch theo mô hình trên 240 tổ hợp. Ví dụ khi xóa quy tắc tới cơ sở dữ liệu TeaStore và thêm nguồn vào dịch vụ ảnh, mô hình dự báo r005 thiếu quyền và r017 thừa quyền. S2 chọn thêm r011 và r016. Ở quy mô nhỏ, bốn quan hệ này tương ứng chín lần thử chính.

Trong 15 tổ hợp xóa quy tắc tại TeaStore WebUI, riêng thao tác xóa không làm thay đổi kỳ vọng kết nối trong phạm vi TAM theo mô hình. Mỗi tổ hợp chỉ có một sai lệch do thao tác thêm nguồn ở đích còn lại. Số thay đổi cấu hình vì vậy không thể dùng làm số sai lệch kỳ vọng. Phép thử chưa xét hai chính sách tác động cùng đích, thay đổi nhãn hay hành vi thực tế của CNI. Không dùng các dự báo này để chấm độ chính xác RQ1.

## Tái lập

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_extended_pilot rq2-paired-local.csv --paired
git diff --no-index --ignore-cr-at-eol docs/experiments/rq2-paired.csv rq2-paired-local.csv
python -m unittest discover -s tests -p test_rq2_paired.py
~~~
