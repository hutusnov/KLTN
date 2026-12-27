# Ảnh hưởng của tên và cổng đến phân loại và đề xuất theo quy tắc

## Câu hỏi và cách kiểm tra

Nếu thay đồng bộ các định danh và cổng mà giữ nguyên cấu trúc kết nối cùng kết quả quan sát, bộ phân loại có nhận ra cùng quan hệ sai lệch và bộ quy tắc có sửa đúng phần tương ứng của chính sách không?

Dữ liệu lấy từ bốn ca Ledger và Relay trong NetPolGuard-Gemini-25.zip. Dùng TAM, OAM ở bước tái hiện lỗi và chính sách trước sửa. Bản vá tham chiếu lấy từ **phương pháp theo quy tắc** trong [bảng kiểm chứng](rq3-stages.md). Tên tệp ZIP chỉ nguồn quan sát. Không dùng câu trả lời Gemini để quyết định bản vá theo quy tắc.

1. Đổi tên ứng dụng, đối tượng, không gian tên, Pod, mã quan hệ, khóa và giá trị nhãn. Đảo thứ tự khai báo tải công việc và quan hệ trong TAM.
2. Chỉ thay số cổng theo phép dịch vòng 32.768 vị trí trên miền 1–65.535.
3. Kết hợp hai phép biến đổi. Trong cả ba lần, giữ nguyên kết quả từng phép thử và cập nhật liên kết OAM với TAM đã biến đổi.

Đối chiếu từng nhãn với hướng sai lệch của ca gốc và yêu cầu tất cả quan hệ còn lại khớp. Tạo lại bản vá, so sánh toàn bộ cấu trúc chính sách với bản vá tham chiếu sau cùng phép biến đổi.

## Kết quả ngoại tuyến

| Ca | Lỗi gốc | Lượt đối chiếu quan hệ | Bản vá đúng sau biến đổi |
|---|---|---:|---:|
| Ledger, port-union | Thừa quyền | 36/36 | 3/3 |
| Ledger, peer-intersection | Thiếu quyền | 36/36 | 3/3 |
| Relay, extra-peer | Thừa quyền | 27/27 | 3/3 |
| Relay, lost-port | Thiếu quyền | 27/27 | 3/3 |

Tổng cộng 126 lượt đối chiếu từ bốn ca gốc, trong đó 12 lượt sai lệch và 114 lượt khớp. Khi cố ý đảo chiều nhãn hoặc thay mã băm bản vá tham chiếu, cả tám lần kiểm tra đều từ chối dữ liệu sai.

Kết quả hỗ trợ nhận định hai thành phần xử lý được các định danh và cổng khác nhau trong bốn cấu trúc đã thử. Không cộng các lượt này vào số mẫu độc lập của RQ1 hay số bản vá đã chạy trên cụm của RQ3. Chưa kiểm tra khả năng thực thi tại cổng mới, thay đổi cấu trúc liên kết, chính sách liên không gian tên hay phản hồi mô hình khi đổi tên. Xem thêm [phép thử riêng cho S2](../../scripts/s2_rename.py).

## Tái lập

~~~powershell
$env:PYTHONPATH = "src;.;tests"
python -m scripts.rule_transfer ../../NetPolGuard-Gemini-25.zip
python -m unittest test_rule_transfer test_s2_rename test_remediation
~~~

Chạy từ thư mục gốc kho mã, điều chỉnh đường dẫn tới ZIP nếu cần. Chương trình kiểm tra SHA-256 của tệp trước khi đọc. Đối chiếu đầu ra với [12 biến thể](rule-transfer.json).
