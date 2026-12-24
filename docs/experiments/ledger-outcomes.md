# RQ3 – Khi sửa được lỗi đích nhưng làm sai quan hệ khác

Hai ca Ledger có cùng 12 quan hệ. Mỗi ca ban đầu có đúng một sai lệch. Hai cột đầu là dự đoán tĩnh, cột cuối chỉ tính bản vá đã được Kubernetes chấp nhận và được thăm dò lại. Mỗi dòng có hai đề xuất.

| Phương pháp | Hết lỗi đích | Khớp cả ma trận | Đã kiểm chứng đạt / đã triển khai |
|---|---:|---:|---:|
| [Quy tắc](ledger-rule-51629531285.md) | 2/2 | 2/2 | 2/2 |
| [Qwen3 ban đầu](ledger-qwen.md) | 0/2 | 0/2 | Chưa triển khai |
| [Nhắc lại đích](ledger-retrieval.md) | 1/2 | 0/2 | Chưa triển khai |
| [Nhắc lại đích và truy xuất](ledger-retrieval-wsl.md) | 2/2 | 1/2 | 1/1 |

Hai đề xuất sẽ bị đánh giá nhầm là đạt nếu chỉ kiểm tra lỗi đích.

- **port-union, có truy xuất.** Chính sách lỗi cho reader và publisher cùng vào journal trên TCP 8111 và 8112. Mô hình tách thành hai luật nhưng chỉ giữ publisher ở cả hai. Reader bị chặn đúng trên 8112 và mất quyền cần thiết trên 8111. Để đáp ứng ma trận, luật 8111 cần giữ cả hai nguồn, luật 8112 chỉ giữ publisher.
- **peer-intersection, chỉ nhắc lại đích.** Publisher lấy lại quyền vào vault trên 8112 nhưng được cấp thêm 8111, đồng thời reader mất 8111.

Cả hai bị loại trước bước triển khai. Các sai lệch này được dự đoán tĩnh, chưa quan sát trên cụm. Hai biến thể cuối dùng lại ca đã xem. Bảng minh họa rủi ro bỏ qua quan hệ ngoài đích, chưa đủ để suy rộng hiệu quả của truy xuất. Không dùng các dòng làm tám ca độc lập.

## Tái lập

Từ gốc kho chạy `python -m scripts.ledger_outcomes`. [Bảng dữ liệu](ledger-outcomes.json) dùng null khi chưa có phép đo. Chương trình đối chiếu các báo cáo tổng hợp theo ca, kiểm tra mã băm phản hồi truy xuất và đọc lại nhãn sáu lượt của mỗi bản vá đã triển khai. Các bước kiểm tra từ dữ liệu gốc được mô tả trong báo cáo liên kết ở bảng trên.
