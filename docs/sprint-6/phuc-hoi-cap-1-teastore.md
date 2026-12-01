# Phục hồi bằng chứng cặp 1 TeaStore

Lượt đo `46608652426` kết thúc cancelled sau khi vượt thời gian workflow; log ghi tạo lab lúc 08:37 UTC và hủy thao tác lúc 09:32 UTC ngày 01/12/2026. Không có export-verified, nên cleanup dừng máy để giữ dữ liệu, không xóa EBS.

## Trạng thái được xác nhận

- Project `121378765151`, Region `ap-southeast-2`.
- EC2 `i-0a3898a367a57b1c1`: stopped theo biên nhận cleanup.
- EBS `vol-0dd9b1afc059e33d6`: còn được giữ để phục hồi, có thể tiếp tục tính phí lưu trữ.
- Gói đã xuất một phần: artifact `15469859170`; cleanup `15471935558`.
- Lượt phục hồi `46661111231` thất bại: role `NetPolGuardGitHubLabRole` không có `ec2:StartInstances`. Không tạo máy mới hoặc chạy lại phép đo.
- AWS CLI profile `netpolguard-team` đã hết phiên. Cần chủ tài khoản/thành viên có quyền khởi động đúng máy, hoặc đăng nhập lại CLI để tiếp tục.

## Thay đổi đã chuẩn bị

`aws_ci_lab.py recover` kiểm tra đúng project và tag run, chỉ chấp nhận một máy thuộc lab, khởi động máy nếu stopped, đợi SSM rồi xuất dữ liệu. Workflow dùng `recovery_run=46608652426-1`, không tái chạy thí nghiệm. Tải các đoạn bằng chứng tối đa bốn luồng, kiểm tra SHA-256/size trước khi cho phép terminate; thất bại vẫn giữ EBS.

Chưa xác minh đầy đủ kết quả cặp 1, không đưa vào thống kê. Không xóa raw hoặc hủy ổ đĩa trước khi bản xuất được xác nhận. Quyền nhánh GitHub tạm đã được gỡ trong lúc chờ quyền truy cập; sẽ cấp lại đúng nhánh khi phục hồi được tiếp tục.
