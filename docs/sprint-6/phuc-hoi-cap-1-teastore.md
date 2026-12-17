# Phục hồi bằng chứng cặp 1 TeaStore

## Kết quả phục hồi

Đã phục hồi đầy đủ gói dữ liệu vào `results/teastore-pair-1-recovery-20261203-01/`. Gói nén 6.189.605 byte khớp SHA-256 `5dd4213d058280c7bbe11933a6f9c77ffbaaad306d2e6f697e3bf3e6e0e973cd`; biên nhận là `export-verified.json`. Bản sao gói nén cùng biên nhận được giữ ở `D:/STUDY/KLTN/results/teastore-pair-1-recovery-20261203-archive/`. Không sửa dữ liệu của lượt gốc.

Bộ `scripts/summarize_paired_experiment.py` đã kiểm tra hash, nguồn mã, các baseline và đối chiếu lại TAM/OAM. `paired-summary.json` chấp nhận cặp 1 ở mức `diagnostic-summary`; các cặp 2–6 chưa có dữ liệu. Cả hai chiến lược dùng 21 probe và 21 attempts. Thời gian cửa sổ mutant: full-matrix 99,794896 giây, change-aware 98,768358 giây; giảm thời gian quan sát 1,028648%, giảm probe 0%. Đây là một cặp, không phải bằng chứng ưu thế hiệu năng có ý nghĩa thống kê. `mainEvaluationEligible=false`; chưa nghiệm thu nhãn hoặc tính tương đương môi trường cho đánh giá chính thức.

Đã thu hồi EC2 `i-0a3898a367a57b1c1` và EBS `vol-0dd9b1afc059e33d6`. `cleanup-observation-01.json` xác nhận máy terminated và danh sách volume còn lại rỗng lúc 02:10 ngày 03/12/2026 (UTC+7). Lần này phục hồi bằng AWS CLI của thành viên dự án, lưu hai bản local đã kiểm tra trước khi terminate; không giả lập artifact GitHub hoặc đổi trạng thái cancelled của workflow gốc.

Trong phục hồi, máy tự dừng sau lần bật đầu. Bản ghi EC2 nêu `Client.InstanceInitiatedShutdown`; bootstrap có timer dừng theo hạn cố định với `Persistent=true`. Sau lần bật thứ hai, SSM Online và xuất được dữ liệu. Đã đặt thêm lịch dừng dự phòng 60 phút; máy được terminate trước hạn đó. Cần xử lý trường hợp timer cũ khi cải tiến quy trình phục hồi tự động.

## Số đo tài nguyên tiến trình điều phối

Tệp dẫn xuất `controller-summary.json` trong thư mục phục hồi giữ đường dẫn và SHA-256 của từng `raw/peer-mismatch/mutant/controller-resources.json`. CPU là thời gian CPU user/system; RAM là RSS tại hai thời điểm, không phải đỉnh hay trung bình.

| Chiến lược | CPU user (giây) | CPU system (giây) | RSS đầu (MiB) | RSS cuối (MiB) |
|---|---:|---:|---:|---:|
| full-matrix | 0,51 | 0,12 | 33,051 | 32,938 |
| change-aware | 0,49 | 0,12 | 32,953 | 32,957 |

Không bao gồm kubectl, Pod thăm dò, ứng dụng hoặc dịch vụ cụm. Chưa đo chi phí tiền, tổng CPU/RAM cụm hoặc mức tiết kiệm có ý nghĩa. Để tái lập bảng, đọc hai tệp nguồn nói trên, giữ nguyên `cpuUserSeconds`/`cpuSystemSeconds` và chia `rssStartBytes`/`rssEndBytes` cho 1.048.576; không cộng RSS giữa các cửa sổ.

## Cải tiến quy trình phục hồi

Mã phục hồi đã bổ sung kiểm tra lại tag chủ sở hữu trong lúc chờ, chỉ thử bật lại thêm một lần khi lý do là `Client.InstanceInitiatedShutdown`, từ chối dừng không rõ nguyên nhân hoặc dừng lặp lại. Khi máy running và SSM Online, đặt lịch dừng sau 60 phút trước khi xuất dữ liệu. 12 kiểm thử vòng đời lab đạt; đây là kiểm thử cục bộ, chưa phải lượt xác minh thay đổi này trên AWS. Cơ chế xuất vẫn kiểm tra SHA-256/size, không bỏ điều kiện giữ dữ liệu khi xuất thất bại.

## Lịch sử sự cố trước phục hồi

Lượt đo `46608652426` kết thúc cancelled sau khi vượt thời gian workflow; log ghi tạo lab lúc 08:37 UTC và hủy thao tác lúc 09:32 UTC ngày 01/12/2026. Không có export-verified, nên cleanup dừng máy để giữ dữ liệu, không xóa EBS.

### Trạng thái ghi nhận trước phục hồi

- Project `121378765151`, Region `ap-southeast-2`.
- EC2 `i-0a3898a367a57b1c1`: stopped theo biên nhận cleanup.
- EBS `vol-0dd9b1afc059e33d6`: còn được giữ để phục hồi, có thể tiếp tục tính phí lưu trữ.
- Gói đã xuất một phần: artifact `15469859170`; cleanup `15471935558`.
- Lượt phục hồi `46661111231` thất bại: role `NetPolGuardGitHubLabRole` không có `ec2:StartInstances`. Không tạo máy mới hoặc chạy lại phép đo.
- AWS CLI profile `netpolguard-team` đã hết phiên. Cần chủ tài khoản/thành viên có quyền khởi động đúng máy, hoặc đăng nhập lại CLI để tiếp tục.

### Phương án chuẩn bị trước phục hồi

`aws_ci_lab.py recover` kiểm tra đúng project và tag run, chỉ chấp nhận một máy thuộc lab, khởi động máy nếu stopped, đợi SSM rồi xuất dữ liệu. Workflow dùng `recovery_run=46608652426-1`, không tái chạy thí nghiệm. Tải các đoạn bằng chứng tối đa bốn luồng, kiểm tra SHA-256/size trước khi cho phép terminate; thất bại vẫn giữ EBS.

Chưa xác minh đầy đủ kết quả cặp 1, không đưa vào thống kê. Không xóa raw hoặc hủy ổ đĩa trước khi bản xuất được xác nhận. Quyền nhánh GitHub tạm đã được gỡ trong lúc chờ quyền truy cập; sẽ cấp lại đúng nhánh khi phục hồi được tiếp tục.
