# Kiểm tra khai báo TAM và phát lại OAM

Ngày 30/12/2026, trên Windows x64, Python 3.12 và Chrome. Mã nền d2283f45672b61c7e4491c2dd088bdef8616840d, có thay đổi cục bộ trên nhánh feature/workbench-ui. Bản kiểm tra đóng gói là NetPolGuard-WebUI-Guide-Windows-x64.zip, SHA-256 `09b6d6360f7b152d9ec02035642c807fcf908fcb4195a5b36c33b8c3cd1f798c`.

## Kết quả ngoại tuyến

| Mẫu | Thành phần | Quan hệ | Khớp | Thừa quyền | Thiếu quyền | Mã CLI |
|---|---:|---:|---:|---:|---:|---:|
| Minimal | 2 | 2 | 2 | 0 | 0 | 0 |
| Shop Demo | 6 | 8 | 6 | 1 | 1 | 1 |
| TeaStore | 9 | 21 | 21 | 0 | 0 | 0 |
| Online Boutique | 14 | 27 | 27 | 0 | 0 | 0 |
| Hai ứng dụng | 23 | 48 | — | — | — | 0 khi lập kế hoạch |
| AWS Runtime Lab | 4 | 3 | 2 | 0 | 1 | 1 |
| Amazon EKS | 4 | 4 | 3 | 0 | 1 | 1 |

Sáu mẫu được phát lại theo chiến lược toàn ma trận. Mã 1 ở ba mẫu là kết quả phát hiện sai lệch dự kiến. Mẫu hai ứng dụng chỉ lập kế hoạch. Số thành phần là số định danh trong TAM, không thể dùng để suy ra số Pod. Đây là kiểm tra giao diện, không bổ sung lượt đo cho các câu hỏi nghiên cứu.

Minimal dùng ví dụ đi kèm dự án. Shop Demo dùng dữ liệu tổng hợp. Hai ứng dụng dùng lượt baseline-01 của s4-teastore-20261023-03 và s4-online-boutique-20261020-03. AWS Runtime Lab lấy ca bị chặn của lần đối chiếu Web UI với CLI. EKS lấy mẫu fault1 trong bộ bàn giao. Các bản phát lại trong library.json đã thay tên lần chạy, thông tin nhận dạng Pod và mô tả lần thử. Tổng số kết quả theo từng loại được đối chiếu sau chuyển đổi. Khi cần phân tích nguyên nhân, dùng dữ liệu gốc thay cho tệp mẫu.

## Tái kiểm tra

Từ thư mục gốc của nhánh, dùng môi trường đã cài NetPolGuard. Kiểm tra trình duyệt cần thêm Playwright và Chrome.

~~~powershell
python -m unittest discover -s tests -p "test_web_ui*.py"
python scripts/check_web_ui_browser.py --screenshots screenshots-guide
~~~

Dùng thư mục ảnh mới mỗi lần. Kịch bản tạo vùng dữ liệu tạm, kiểm tra tải mẫu, sao chép, đọc manifest, gợi ý cổng 8080, chặn cổng 65536, bỏ trống quyền, quyền mâu thuẫn, YAML lỗi và OAM sai TAM. Kịch bản cũng kiểm tra phát lại, lưu lịch sử và tải kết quả. Đã chạy thành công trên mã nguồn và trong môi trường cài từ ZIP.

Thao tác đọc cụm chỉ kiểm tra bằng phản hồi kubectl mô phỏng. Kiểm tra xác nhận context, giới hạn namespace, ánh xạ Service đến cổng Pod và loại bỏ biến môi trường. Không tạo Pod, không đo thời gian mạng và không dùng phiên AWS mới.
