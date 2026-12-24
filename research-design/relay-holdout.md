# Relay – kiểm tra khả năng chuyển sang cấu hình khác

Cố định trước khi đo. Sáu Deployment, mỗi Deployment một bản sao, gồm ba nguồn, một đích và hai đối chứng trong npg-relay. Các bộ chọn dùng role. Ba cổng TCP 7311, 7312, 7313 tương ứng với từng cột của bảng.

| Nguồn | 7311 | 7312 | 7313 |
|---|---|---|---|
| collector | Cho | Cho | Chặn |
| indexer | Chặn | Cho | Cho |
| viewer | Cho | Chặn | Chặn |

- extra-peer thêm viewer vào luật 7312, dự kiến thừa quyền link-08. Đo toàn ma trận trước.
- lost-port bỏ 7313 khỏi luật của indexer, dự kiến thiếu quyền link-06. Đo S2 trước.

Mỗi ca một cụm kind riêng. Đo mở, nền, hai chiến lược trên cùng chính sách lỗi rồi khôi phục. Dừng nếu nền hoặc khôi phục sai. S2 đã chọn cả chín quan hệ khi lập kế hoạch. Hai ca khác nhau nên không tách được hiệu ứng thứ tự và không dùng để ước lượng tốc độ chung.

Chỉ dùng OAM toàn ma trận đã xác minh cho RQ3. So sánh quy tắc, Qwen3 nguyên bản, nhắc lại đích, nhắc lại kèm hai ghi chú cố định (from và ports), nhắc lại kèm hai ghi chú truy xuất. Dùng cùng cấu hình Ledger, một lần mỗi điều kiện. Nếu ghi chú trùng cả nội dung lẫn thứ tự thì dùng chung phản hồi cho đầu vào giống hệt và không tính như hai quan sát độc lập. Báo cáo độ dài đầu vào, sai lệch còn lại và phát sinh. Chỉ kiểm chứng trên cụm cô lập sau sàng lọc. Không điều chỉnh phương pháp theo kết quả hai ca này.
