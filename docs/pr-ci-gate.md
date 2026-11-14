# Job 5.1 — Kiểm thử PR trên lab AWS theo yêu cầu

## Yêu cầu và cách thực hiện

Người có quyền chạy Actions chọn **AWS runtime lab**, nhập số PR và toàn bộ SHA
đã xem xét. Workflow xác minh PR còn mở, cùng kho mã, đích `main`; SHA hiện tại phải
trùng SHA được chỉ định và commit thực sự fetch về. Sai thông tin bị chặn trước
bước đăng nhập AWS và tạo máy.

Workflow chỉ được chạy từ nhánh được cho phép trong môi trường `aws-lab`. Khi vận
hành bình thường dùng định nghĩa workflow đã được xem xét trên `main`. Không dùng
`pull_request_target` để thực thi mã PR có quyền AWS, không bật lab cho mỗi lần push.
PR từ fork bị từ chối ở phiên bản này.

Mã PR được đóng gói bằng `git archive` tại SHA cố định và chỉ thực thi trên EC2 lab.
Máy chạy Actions giữ mã điều phối đã được xem xét. Script nghiệm thu `run_s2_lab.py`
trong lab lấy từ mã điều phối, thay bản trong archive PR trước khi chạy; artifact
giữ riêng `gate-runner.py`, mã băm và `controllerCommit` để tái lập chính xác.
Archive nguồn gốc không bị sửa. Không chuyển GitHub token hoặc AWS credential của
workflow sang EC2. EC2 chỉ có vai trò SSM, không có quyền cấp phát lab.

## Trạng thái trên PR

Context **NetPolGuard / AWS PR gate** được gắn trực tiếp vào SHA đã kiểm tra:

- `pending`: nguồn PR đã đóng băng, chờ kiểm thử.
- `success`: bộ ca runtime đạt, artifact đã lưu và máy đã thu hồi.
- `failure/error`: kiểm thử, xuất bằng chứng hoặc thu hồi thất bại; hoặc PR đã đổi
  commit trong lúc chạy. Kết quả của commit cũ không được chuyển sang commit mới.

Đây là trạng thái kiểm tra; chỉ trở thành điều kiện bắt buộc chặn merge khi quy tắc
bảo vệ nhánh yêu cầu context này. Không tự sửa quy tắc merge hoặc tự merge PR.

## Tái lập và bằng chứng

Chạy `python -m unittest discover -s tests -v` để kiểm tra logic xác minh SHA,
từ chối fork, commit cũ và điều kiện thành công. Phần này dùng mô phỏng.

Lượt runtime sử dụng bộ ba ca chức năng hiện có; phạm vi là kiểm thử hồi quy
NetPolGuard và fixture đi kèm, chưa phải triển khai tùy ý mọi ứng dụng từ PR.
Artifact `aws-lab-*` lưu `pr-source.json`, nguồn, báo cáo; `pr-status-*` lưu biên nhận
trạng thái; `aws-cleanup-*` lưu biên nhận thu hồi. Giữ raw trước khi hết hạn artifact.

## Giới hạn

Tính đúng của TAM vẫn cần con người xem xét. Bộ kiểm thử không thay thế review mã.
Hủy cưỡng bức hoặc mất runner có thể để trạng thái `pending`; cần kiểm tra lab,
khôi phục bằng chứng rồi chạy lại. Cơ chế tự dừng máy vẫn giữ EBS nếu chưa xuất
được dữ liệu. Chưa có kết quả performance nhiều nút hoặc Train Ticket từ workflow này.

## Tài liệu tham khảo

- [GitHub commit statuses](https://docs.github.com/en/rest/commits/statuses).
- [GitHub deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
- [Lab và chính sách thu hồi](aws-runtime-ci.md).
