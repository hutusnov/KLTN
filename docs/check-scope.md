# Kiểm tra phạm vi cho ứng dụng mới

Dùng `check-scope` trước khi tạo cụm để phát hiện nhãn chọn nhầm ứng dụng hoặc thiếu thành phần đối chứng. Lệnh chỉ đọc tệp. Không cần AWS, kubeconfig hoặc tiền tố tên của ba ứng dụng mẫu.

## Thử với hai không gian tên

Từ gốc kho mã, dùng môi trường Python đã [cài đặt](install-cli.md). Chọn một thư mục đầu ra mới. Ví dụ dùng hai không gian tên và các đích alpha, beta.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.synthetic_lab ../scope-example
$d = "../scope-example/split/remove"
python -m netpolguard check-scope --tam "$d/tam.json" --controls "$d/controls.json" --manifests "$d/before.json"
python -m netpolguard check-scope --tam "$d/tam.json" --controls "$d/controls.json" --manifests "$d/after.json"
python -m netpolguard plan-probes --tam "$d/tam.json" --baseline-tam "$d/tam.json" --strategy change-aware --selection-rule relation-endpoints-v1 --before "$d/before.json" --after "$d/after.json"
~~~

Hai cấu hình đều dự kiến 9 cặp Pod. Trong ví dụ chỉ thay chính sách, S2 chọn 4 quan hệ đến alpha từ client và guest trên hai cổng 80, 81. Năm quan hệ còn lại chưa được đo. Hai tệp TAM giống nhau vì ý định kết nối được giữ nguyên. Lệnh lập kế hoạch không chứng minh cấu hình nền đúng.

## Thay bằng dữ liệu của hệ thống cần kiểm tra

1. Viết [TAM](tam-v1alpha1.md) từ các luồng cần cho phép và cần từ chối đã được chủ ứng dụng xác nhận. Mã nội bộ id có thể khác tên Deployment. Đặt name và namespace đúng với metadata của Deployment. Lấy matchLabels từ nhãn mẫu Pod, không lấy tên Service làm nhãn thay thế.
2. Chuẩn bị [đối chứng](runtime-controls.md). listenerSource phải trỏ tới một nguồn trong TAM. Bộ chọn sentinel phải xác định đúng một Deployment riêng. Khai báo cổng cho phép và cổng từ chối cho từng giao thức sử dụng.
3. Xuất cấu hình Kubernetes trước và sau thay đổi thành YAML hoặc JSON. Truyền đầy đủ các Deployment trong không gian tên liên quan, kể cả ứng dụng cùng chạy và Pod hỗ trợ. Có thể truyền nhiều đường dẫn sau --manifests. Nếu thiếu namespace, lệnh dùng default hoặc giá trị --default-namespace.
4. Kiểm tra cả hai phiên bản. Mã 2 báo đầu vào không phù hợp hoặc phạm vi không xác định. Nếu selector khớp hai Deployment, bổ sung nhãn phân biệt theo ứng dụng và thành phần, rồi kiểm tra lại. Không loại ứng dụng thứ hai khỏi tệp chỉ để hết lỗi.
5. Mã 0 cho biết bộ chọn đã được đối chiếu với các mẫu Deployment cung cấp. Xem resolved để rà tên, không gian tên và số bản sao. relationPairs là tích số bản sao nguồn và đích từng quan hệ. fullPairs là tổng các tích, chưa tính thử lại và đối chứng. Ví dụ [Train Ticket](experiments/ticket-scale.json) có 13 quan hệ nhưng dự kiến 29, 89 và 189 cặp ở ba quy mô. Cả ba số khớp lượt thử chính đã lưu.

## Hai ứng dụng trong cùng cấu hình

Chạy `python -m unittest discover -s tests -p test_check_scope.py`. Phép kiểm tra dùng chung danh sách tài nguyên của TeaStore và Online Boutique, sau đó chọn riêng theo từng TAM. Hai tập Deployment được chọn không giao nhau. Số cặp Pod nguồn và đích dự kiến trước khi tính đối chứng và thử lại lần lượt là 56 và 27 ở quy mô nhỏ, 356 và 117 ở quy mô vừa. Đây là số tính từ cấu hình, chưa phải số lần thăm dò thực tế.

Pod nguồn, đích và đối chứng được chọn phải dùng mạng Pod. Nếu `spec.template.spec.hostNetwork` là `true` hoặc có giá trị sai kiểu, lệnh dừng trước khi đo. Deployment khác không khớp bộ chọn vẫn có thể dùng mạng của nút.

## Giới hạn

Lệnh dành cho Deployment, không xác minh đầy đủ lược đồ Kubernetes, bộ điều khiển tùy biến hay trạng thái thật của Pod. Không phát hiện tài nguyên bị bỏ khỏi tệp. Nhãn thay đổi khi triển khai, khả năng lắng nghe, tác động của Cilium và quyền truy cập theo nghiệp vụ vẫn cần kiểm chứng riêng. Trước khi đo hồi quy, kiểm tra cấu hình mở trong môi trường cô lập, áp dụng chính sách nền rồi đo toàn ma trận. Chỉ dùng làm mốc khi OAM khớp TAM. Cờ runtimeExecuted luôn là false và ciVerdict là not-evaluated.
