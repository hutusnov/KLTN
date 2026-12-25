# Đối chứng RQ3 với mô hình chuyên mã nguồn

Ngày 25/12/2026, nhóm chạy Qwen2.5-Coder 1.5B trên Ollama 0.40.16 cục bộ. Mỗi ca dùng lại đúng yêu cầu gốc, TAM, OAM và chính sách lỗi đã lưu. Mỗi đầu vào sinh một lần, nhiệt độ 0, seed 42, ngữ cảnh 4.096 token và tối đa 2.048 token đầu ra. Không bổ sung tài liệu truy xuất. Đây là phép so sánh bổ sung trên bốn ca đã có kết quả trước đó.

## Kết quả

Cả bốn phản hồi đều chứa chính sách có thể ghi thành YAML và đọc lại đúng nội dung. Phân tích tĩnh dự đoán hai bản vá sửa được lỗi đích, cả bốn đều làm sai ít nhất một quan hệ khác. Không bản vá nào được gửi đến Kubernetes. Vì vậy, tỷ lệ được API tiếp nhận trong số bản vá đã gửi không xác định. Số đề xuất vượt qua toàn bộ quy trình là 0/4.

| Ca | Lỗi đích còn lại theo phân tích tĩnh | Sai lệch mới | Thời gian gọi mô hình (giây) |
|---|---|---|---:|
| Ledger, port-union | Không | publisher mất quyền vào journal qua 8112 | 79,97 |
| Ledger, peer-intersection | publisher vẫn bị chặn vào vault qua 8112 | archiver mất quyền vào vault qua 8112 | 11,36 |
| Relay, extra-peer | Không | Bị chặn thêm link-02, link-05, link-06, link-07 và được phép thêm link-09 | 13,92 |
| Relay, lost-port | link-06 vẫn bị chặn | link-05 bị chặn thêm | 11,98 |

Ở port-union, lời giải thích đề xuất chặn cả hai nguồn trên 8112 trong khi TAM vẫn cho phép publisher. Ở lost-port, mô hình xác định đúng kết nối cần khôi phục nhưng đề nghị bỏ luật cho phép trên cổng đã bị xóa. Ở extra-peer, lời giải thích nhầm rằng viewer vốn được dùng 7313. Đây là nhận xét từ nội dung phản hồi và chính sách đầu vào, chưa có chấm điểm độc lập của chuyên gia.

Trên [Ledger](ledger-outcomes.md) và [Relay](relay.md), phương pháp theo quy tắc đạt lần lượt 2/2 và 2/2, Qwen3 nguyên bản đạt 0/2 và 2/2. Các kết quả đó dùng lại bằng chứng kiểm chứng từng chính sách, không cộng thành số lần triển khai mới. Chưa thể quy khác biệt cho kích thước hoặc khả năng chuyên mã nguồn vì hai mô hình khác cả họ và số tham số. Chưa có đối chứng mô hình đám mây trong phép thử này.

## Tái lập

Giải nén gói dữ liệu, đặt ba thư mục bên dưới tại thư mục làm việc của kho mã phiên bản 755ccb23 hoặc thay bằng đường dẫn tương ứng. Cài phụ thuộc theo requirements.lock. Lệnh audit không gọi mô hình hay Kubernetes.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.coder_transfer audit ledger-rule-source relay-20261224-233806 coder-01
~~~

Để sinh lại trên máy đã cài đúng mô hình, dùng run thay cho audit và chọn thư mục mới thay coder-01. Mã băm, thời gian, số token và kết quả sàng lọc nằm trong [bảng tổng hợp](coder-transfer.json). Giữ riêng phản hồi gốc trong thư mục từng ca.

## Chấm lại tám phản hồi đã lưu

Từ thư mục gốc của kho mã, lệnh sau đọc năm thư mục dữ liệu gốc theo thứ tự bên dưới. Có thể thay các đường dẫn bằng vị trí đã giải nén.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.audit_local_responses ../ledger-rule-source D:/NPG-WSL/relay-20261224-233806 D:/NPG-WSL/coder-01 ../ledger-retrieval-v1 D:/NPG-WSL/relay-local-01
~~~

Lần đối chiếu này không gọi mô hình hoặc triển khai lại. Cả tám mã băm phản hồi khớp với bản ghi. Qwen2.5-Coder không có đề xuất qua sàng lọc. Với Qwen3 có truy xuất, chính sách ở peer-intersection và lost-port khớp theo mã băm với chính sách đã kiểm chứng trên cụm. Giá trị null ở previousRuntimeVerified cho biết chưa có kết quả triển khai cho đề xuất đó. Ở extra-peer, đầu vào truy xuất trùng với đầu vào dùng ghi chú cố định nên dùng lại cùng một phản hồi. Hai mô hình nhận ngữ cảnh khác nhau dù cùng khuôn dạng trả lời, do đó không dùng chênh lệch này để ước lượng riêng tác động của truy xuất.
