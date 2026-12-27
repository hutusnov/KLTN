# RQ3 – Kết quả theo giai đoạn trên bốn ca

Mỗi phương pháp nhận hai ca Ledger và hai ca Relay. Đơn vị tính là đề xuất cho một ca. Các phương pháp có thể cho cùng chính sách. Trên Relay, nhiều phương pháp dùng chung kết quả kiểm chứng khi mã băm chính sách sau sửa trùng nhau trong cùng ca. Các ô trong bảng không đại diện cho những lần triển khai độc lập.

| Phương pháp | Loại trước khi gửi | API nhận / đã gửi | Hết lỗi đích và khớp TAM / toàn bộ |
|---|---:|---:|---:|
| [Quy tắc](ledger-outcomes.md) | 0 | 4/4 | 4/4 |
| [Qwen2.5-Coder 1.5B](coder-transfer.md) | 4 | Không gửi | 0/4 |
| [Qwen3 4B](relay.md) | 2 | 2/2 | 2/4 |
| [Qwen3 4B nhắc lại đích và truy xuất](ledger-retrieval-wsl.md) | 2 | 2/2 | 2/4 |
| [Gemini 3.1 Flash-Lite](gemini-verified.md) | 0 | 4/4 | 4/4 |

Qwen2.5-Coder có bốn đầu ra ghi được thành YAML và đọc lại được. Cả bốn bị loại vì dự kiến gây sai lệch khác. Không có lượt gửi nên không thể tính tỷ lệ tiếp nhận của Kubernetes cho mô hình này. Chỉ số 0/4 là tỷ lệ đạt toàn quy trình. Việc ghi được YAML sau chuyển đổi khác với việc mô hình tự trả về YAML đúng cú pháp.

Hai cách dùng Qwen3 cùng đạt 2/4. Khi thêm truy xuất và nhắc lại đích, ca peer-intersection của Ledger chuyển từ trượt sang đạt, còn extra-peer của Relay chuyển từ đạt sang trượt. Do thay đổi cả lời nhắc và tài liệu, kết quả không tách được tác động riêng của truy xuất. Xem thêm các đối chứng [Ledger](ledger-retrieval.md) và [Relay](relay.md).

## Kiểm tra lại

Chạy `python -m scripts.rq3_stage_audit` tại thư mục gốc để đối chiếu [bảng mã băm](rq3-stages.json). Đây là kiểm tra chéo các tệp kết quả đã xử lý. Các thủ tục kiểm tra từ dữ liệu gốc được ghi trong từng báo cáo liên kết ở trên.

Mỗi ca đã triển khai phải có đủ sáu bước. Kết nối mở, nền, sau sửa và sau khôi phục đều phải khớp ma trận tương ứng. Khi gây lỗi và khi hoàn tác phải xuất hiện đúng quan hệ và đúng chiều dự kiến. Ledger đo 12 quan hệ mỗi bước, Relay đo 9. Kết luận chỉ áp dụng trong TAM. Chưa có thước đo độc lập về mức dễ hiểu hoặc độ đúng của lời giải thích. Người duyệt quyết định áp dụng.
