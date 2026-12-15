# Kiểm tra phạm vi lựa chọn độc lập ứng dụng mẫu

[Chương trình tạo dữ liệu](../../scripts/rq2_synthetic.py) tạo bốn workload logic, hai nguồn client và guest, hai đích alpha và beta. Mỗi nguồn có hai quan hệ TCP tới mỗi đích trên cổng 80 và 81. Nền chỉ cho phép client tới cổng 80 của hai đích. Quan hệ thứ chín cho phép client tới guest ở cổng 80, dùng để kiểm tra phạm vi khi sửa Egress. Mỗi ca bắt đầu lại từ cùng cấu hình nền.

Chạy cùng mười tình huống trong một namespace chung và trong hai namespace tách nguồn khỏi đích. Bản mô tả Deployment chỉ gồm thông tin cần cho mô hình. Không dùng các đối tượng này để triển khai trực tiếp. [Kiểm thử](../../tests/test_rq2_synthetic.py) đổi tên Deployment, namespace và giá trị nhãn định danh, giữ nguyên mã logic để đối chiếu. Kết quả lựa chọn không đổi trong các lần đổi tên đã thử.

| Thay đổi | S1 chung / tách | S2 chung / tách | Quan hệ đổi quyền theo mô hình, mỗi bố trí |
|---|---:|---:|---:|
| Xóa chính sách alpha | 9 / 8 | 4 / 4 | 3 |
| Chính sách thứ hai giữ quyền cũ | 9 / 8 | 4 / 4 | 0 |
| Chuyển đích từ alpha sang beta | 9 / 8 | 8 / 8 | 3 |
| Một bộ chọn áp dụng cho cả hai đích | 9 / 8 | 8 / 8 | 6 |
| Chặn Egress của client | 9 / 9 | 5 / 5 | 3 |
| Đồng thời đổi Ingress và Egress | 9 / 9 | 7 / 7 | 5 |
| Đổi bộ chọn namespace của nguồn | 9 / 8 | 4 / 4 | 1 |
| Đổi nhãn namespace | 9 / 9 | 9 / 9 | 2 |
| Đổi nhãn Pod ngoài nhãn định danh | 9 / 9 | 9 / 9 | 0 |
| Không thay đổi | 0 / 0 | 0 / 0 | 0 |

[Bảng kết quả máy đọc được](rq2-synthetic.json) ghi riêng lựa chọn, sai lệch dự kiến và quan hệ bỏ qua. S0 xét đủ 9 quan hệ mỗi tình huống. Khi đổi nhãn, S2 quay về toàn ma trận. Khi không thay đổi, kế hoạch rỗng chưa xác nhận CI đạt. Trên 20 tổ hợp này, S1 và S2 không bỏ qua quan hệ nào được mô hình dự đoán đổi quyền. Không dùng con số đó để kết luận độ bao phủ thực tế hoặc thời gian chạy.

Trường hợp chuyển đích minh họa vì sao phải xét cả chính sách cũ. Nếu chỉ xét beta, kế hoạch bỏ qua alpha dù ba kết nối tới alpha đã đổi quyền theo mô hình. Trường hợp chính sách chồng lấn cho thấy thay đổi văn bản có thể giữ nguyên quyền. Hai tình huống chọn nhiều đích trong bố trí tách namespace không tiết kiệm thêm so với S1.

## Ranh giới phụ thuộc trong mã

- [S1](../../src/netpolguard/probe_planner/planning.py) và [S2](../../src/netpolguard/probe_planner/relation_pilot.py) nhận TAM và manifest. S2 hiện chỉ xét Deployment với nhãn mẫu cố định và bộ chọn matchLabels. Chưa chứng minh tính tổng quát trên các loại workload khác.
- [Trình chạy thực nghiệm](../../src/netpolguard/experiments/runner.py) giới hạn tiền tố kltn-s4- để cô lập bộ đo. Giữ nguyên điều kiện này. [Bộ cấu hình quy mô](../../scripts/single_node_scale.py) chứa quy tắc bản sao riêng của ứng dụng, nằm ngoài thuật toán chọn.
- [Kiểm tra hạ tầng](../../src/netpolguard/runtime/preflight.py) nhắc tên Train Ticket trong cảnh báo tài nguyên. Đây không phải nhánh lựa chọn quan hệ. Phép thử tổng hợp không xác nhận đường thực thi, đại diện định danh Pod hoặc tính đúng của CNI.

## Tái lập

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_synthetic synthetic-new.json
python -m unittest discover -s tests -p 'test_rq2_synthetic.py'
~~~

Dùng tệp đầu ra mới. [Định hướng nghiên cứu](../../research-design/dinh-huong-va-bang-chung.md) giải thích cách sử dụng kết quả trong khóa luận.
