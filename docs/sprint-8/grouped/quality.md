# 7.4 · Đánh giá chất lượng bản vá

## Yêu cầu và cách đo

Một chính sách hợp lệ về cú pháp vẫn có thể vô tình mở quyền cho nguồn khác. Đánh giá theo chuỗi điều kiện, lưu riêng nguyên nhân dừng. Đơn vị so sánh là một ca có cùng TAM, OAM, chính sách lỗi và tập cảnh báo cho hai phương pháp.

| Điều kiện | Bằng chứng cần có | Khi thiếu |
|---|---|---|
| Phản hồi hợp lệ | JSON đầy đủ, giải thích đúng giới hạn, cấu trúc policy và đích hợp lệ | Ghi lỗi ở bước nhận |
| Phạm vi sửa | Giữ đích, so với mọi quan hệ đã khai báo, xét cả quyền cần giữ | Chưa được áp dụng |
| API chấp nhận | Kết quả kiểm tra của Kubernetes trên cấu hình được duyệt | Chưa xác minh API |
| Sửa đúng | OAM trước và sau đủ bằng chứng cho mọi cảnh báo mục tiêu | Chưa xác minh hiệu quả |
| Không hồi quy | Mọi quan hệ trước đó khớp vẫn khớp trong toàn TAM | Chưa xác minh an toàn |
| Khôi phục | Đo lại sau khi trả về trạng thái đầu, kiểm tra lỗi hạ tầng | Dừng lượt kế tiếp |

Báo cáo tỷ lệ qua mỗi bước trên toàn bộ lần đề xuất đã định trước, kèm số ca chưa đo. Chỉ tính tỷ lệ có điều kiện khi nêu rõ mẫu số. Tách lỗi mô hình khỏi thiếu bằng chứng. Không suy diễn ngoài phạm vi TAM.

## Kiểm tra tính độc lập ngày 20/12/2026

Dựng lại [30 chính sách](../../../research-design/e4-inputs.csv) và so khớp từng dòng. [Danh mục đích](../../../research-design/e4-inventory.csv) có 7, 11 và 68 mục tương ứng TeaStore, Online Boutique và Train Ticket. Không có mục nào đạt eligibleUnseen. [Đối chiếu](../../../research-design/e4-overlap.csv) cho thấy 15 ca có cùng tập sai lệch mô phỏng với missing-rule, 15 ca với extra-peer. Kết quả này chỉ xét các quyền đã khai báo. Không kết luận mô hình đã thấy bản vá.

Theo [giao thức E4](../../../research-design/e4-protocol.md), 30 ca chỉ dùng khảo sát cách biểu diễn. Chưa thể dùng làm mẫu độc lập. Cần khoanh riêng đích và dạng thay đổi mới trước khi tinh chỉnh, rà soát nhãn rồi đo nền và lỗi trên cụm cách ly.

## Tái lập

Tại mã b7a9fc76, Python 3.12, đặt PYTHONPATH gồm src và thư mục gốc. Dùng tên tệp mới cho mỗi lượt.

~~~powershell
python -m scripts.e4_input_check e4-local.csv
git diff --no-index --ignore-cr-at-eol research-design/e4-inputs.csv e4-local.csv
python -m unittest discover -s tests -p 'test_e4*.py'
python -m unittest discover -s tests -p 'test_*remediation*.py'
python -m unittest discover -s tests -p 'test_rq3*.py'
~~~

Không có khác biệt về nội dung CSV. Ba nhóm lần lượt đạt 6, 58 và 32 kiểm thử. Đây là kiểm thử mã và dữ liệu đầu vào. Kết quả thí điểm có phép đo cụm được trình bày ở [mục 8.3](README.md).
