# E4 – Bộ ứng viên đánh giá khắc phục

[Thiết kế chi tiết](research-design-details-2026-09-28.md) đặt mục tiêu 30 ca, đánh giá trên cùng đầu vào và tính cả đề xuất thất bại. Bộ này mới qua kiểm tra cấu hình. Chưa đủ điều kiện đánh giá chính, chưa sinh đề xuất và chưa đo trên cụm. Giữ riêng dữ liệu phát triển của RQ3 và 180 cặp EC2.

## Chọn ca trước khi sinh bản vá

Mỗi ứng dụng dùng TAM, nhãn Deployment, chính sách nền và chính sách hỗ trợ có sẵn. Loại các chính sách đích trong cases.json cũ của từng ứng dụng. Giữ các đích có ít nhất một quan hệ được phép và một quan hệ bị từ chối từ npg-outsider. Sắp theo số quan hệ được phép tăng dần, sau đó theo tên. Với n đích đủ điều kiện, chọn các vị trí tính từ 0 bằng phần nguyên của (n − 1) × i / 4 với i từ 0 đến 4. Mỗi đích có hai thay đổi độc lập, không sửa TAM.

| Ứng dụng | Đích | Ca thiếu / thừa dự kiến | Quan hệ thiếu / thừa dự kiến cộng qua các ca | Ca có đích từng khảo sát ở S2 |
|---|---:|---:|---:|---:|
| TeaStore | 5 | 5 / 5 | 13 / 5 | 10 |
| Online Boutique | 5 | 5 / 5 | 8 / 5 | 10 |
| Train Ticket | 5 | 5 / 5 | 17 / 5 | 0 |

- **Điều kiện nhãn quá chặt.** Thêm điều kiện nhãn của nguồn hỗ trợ vào cùng bộ chọn nguồn ứng dụng. Mục đích là kiểm tra khả năng khôi phục nhiều quan hệ bị chặn do cùng một thay đổi. TAM có thể chứa tới 11 quan hệ bị ảnh hưởng trong một ca.
- **Nhóm nguồn quá rộng.** Thêm quy tắc riêng ghép hai nguồn hỗ trợ vào cùng danh sách, giữ cổng gốc. Một nguồn vốn đã được phép qua chính sách hỗ trợ. Nguồn còn lại cần bị chặn. Ca này kiểm tra khả năng thu hẹp quyền mà vẫn duy trì các quan hệ hợp lệ.

Hai mẫu do nhóm thiết kế để kiểm tra lỗi bộ chọn và lỗi cấp quyền quá rộng. Không suy ra tần suất thực tế. Danh sách quan hệ dự kiến được lập từ TAM và kiểm tra chéo bằng bộ diễn giải cấu hình. Không dùng làm nhãn độc lập. Mỗi ca chọn mã quan hệ bị ảnh hưởng đầu tiên theo thứ tự từ điển làm mục tiêu. Phải báo cáo cả tỷ lệ sửa mục tiêu và tỷ lệ khôi phục toàn TAM. Phương pháp chỉ sửa một quan hệ có thể gặp bất lợi trong ca nhiều sai lệch. Báo riêng theo số quan hệ và theo hướng lỗi.

## Giới hạn trước khi chạy

Hai mươi ca trùng vị trí với [khảo sát S2 ngoại tuyến](../docs/experiments/rq2-pilot.md), dù phép sửa khác. Mười ca Train Ticket không xuất hiện trong bảng S2 đó nhưng cấu hình nền chưa được xác nhận. Không xem 30 ca này là tập độc lập. Nếu giữ yêu cầu tách vị trí giữa mọi thí nghiệm, cần thay các vị trí trùng trước khi khóa tập chính. Hai mẫu trên cùng đích có liên hệ, cần nêu số đích bên cạnh số ca.

1. Kiểm tra lịch sử sử dụng mẫu và vị trí, rà soát độc lập, xử lý bất đồng và cố định phiên bản bằng mã băm. Nếu phải điều chỉnh phạm vi thì ghi lý do trước khi đánh giá.
2. Xác nhận ứng dụng sẵn sàng và toàn TAM khớp nền. Sau từng thay đổi, đo toàn ma trận và kiểm tra nhãn đã duyệt. Chỉ dùng cùng TAM, OAM và chính sách lỗi cho cả hai phương pháp. Không truyền nhãn dự đoán hoặc chính sách gốc cho phương pháp sinh đề xuất.
3. Khóa phiên bản mô hình, cấu hình, mẫu yêu cầu và ngân sách trước khi sinh. Lưu đề xuất đầu tiên, kể cả từ chối hoặc lỗi. Nếu lặp ba lần gọi, giữ ca làm đơn vị thống kê. Không chọn lần tốt nhất.
4. Xác minh riêng trong môi trường cô lập. Ghi từng bước cú pháp, API, sửa mục tiêu, sai lệch mới, toàn TAM, hoàn tác và đo lại. Giữ cả ca không kết luận được. Không tự áp dụng lên hệ thống thật.

## Tái lập

Người đọc phiếu chỉ nhận [hướng dẫn](e4-review.md), thư mục inputs và một bộ phiếu trống. Người điều phối giữ tệp ánh xạ và [dự đoán](e4-candidates.json) riêng. Kết quả đối chiếu luôn chờ quyết định của người phụ trách.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.prepare_e4_candidates e4-local.json
Compare-Object (Get-Content research-design/e4-candidates.json) (Get-Content e4-local.json) -SyncWindow 0
python -m scripts.package_e4_review e4-review
python -m unittest discover -s tests -p test_e4_candidates.py
~~~

Khi đã nhận hai thư mục trả lời chứa đủ ba tệp JSON mỗi bên, chạy lệnh sau. Không ghi đè dữ liệu cũ.

~~~powershell
python -m scripts.compare_scale_reviews --e4 e4-review answers-1 answers-2 e4-comparison.json
~~~
