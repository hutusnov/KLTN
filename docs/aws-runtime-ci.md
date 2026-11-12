# Lab AWS phục vụ kiểm thử CI

## Yêu cầu và phạm vi

Chạy ba trường hợp chính sách nền, thiếu quyền và thừa quyền trên Kubernetes/Cilium
thực, lưu bằng chứng rồi thu hồi máy. Đây là kiểm thử chức năng trên cụm nhỏ, không
thay thế thực nghiệm nhiều nút hoặc ba ứng dụng đánh giá RQ1/RQ2.

## Thành phần

- `.github/workflows/aws-runtime-lab.yml`: kích hoạt thủ công, chỉ nhánh `main`,
  môi trường `aws-lab`, tối đa một lượt chạy đồng thời, thời hạn công việc 55 phút.
- `scripts/aws_ci_lab.py`: tạo máy, chuyển mã nguồn, chạy kiểm thử, kiểm tra mã băm
  bản xuất, thu hồi tài nguyên theo nhãn chính xác của lượt chạy.
- `infra/aws/bootstrap-lab.sh`: một EC2 m7i-flex.large, 30 GiB gp3 mã hóa,
  kind 0.28.0, Kubernetes 1.33.0, Cilium 1.18.3. Không có cổng vào; quản trị qua SSM.
- `infra/aws/ci-policy.json`: quyền GitHub giới hạn vào AMI, subnet, nhóm bảo mật,
  loại máy, kích thước ổ đĩa và nhãn lab. Không có quyền tạo/sửa IAM.
- `infra/aws/setup-ci.ps1`: thiết lập vai trò máy và nhóm bảo mật một lần bằng
  quyền quản trị. `scripts/build_ci_iam_policy.py` tái tạo chính sách từ cấu hình.

Project: `121378765151`; vùng: `ap-southeast-2`; profile quản trị: `netpolguard-team`.
Project đã chuyển sang Paid plan theo xác nhận ngày 12/11/2026; không mặc định rằng
chi phí thực nghiệm sẽ được tín dụng miễn phí chi trả.

## Cách chạy và đọc kết quả

GitHub → Actions → **AWS runtime lab** → **Run workflow** → chọn `main`.
Không bật máy cho mọi Pull Request. Workflow `Python tests` xử lý kiểm thử không
cần cụm trên Pull Request.

Artifact `aws-lab-<run>-<attempt>` chứa mã nguồn đã đóng gói, mã băm, metadata EC2,
nhật ký cài đặt, phiên bản môi trường và `evidence/runtime/`:

- `baseline`: ba quan hệ so khớp, mã thoát 0.
- `blocked`: frontend-to-api thiếu quyền, hai quan hệ còn lại so khớp, mã thoát 1.
- `open`: outsider-to-api thừa quyền, hai quan hệ còn lại so khớp, mã thoát 1.
- `verification.json`: kết luận chung của ba ca, gồm tình trạng khôi phục chính sách.

Workflow đạt khi cả ba ca cho kết quả mong đợi, xuất bằng chứng thành công và xác
nhận thu hồi máy/ổ đĩa. Mã thoát 1 của một ca sai lệch có chủ đích không đồng nghĩa
workflow phải thất bại: bộ chạy còn phải kiểm tra đúng quan hệ và loại sai lệch.

Artifact `aws-cleanup-<run>-<attempt>` lưu biên nhận thu hồi. Cả hai artifact giữ
30 ngày; tải về kho kết quả nghiên cứu trước khi hết hạn. Không đưa khóa AWS,
kubeconfig hoặc toàn bộ hệ thống tệp của máy vào artifact.

## Xử lý lỗi và chi phí

Chỉ terminate khi bản xuất được kiểm tra mã băm và bước upload trả ID artifact.
Nếu không đủ điều kiện, stop máy để giữ dữ liệu; ổ EBS còn lại vẫn có chi phí.
Lượt tiếp theo từ chối tạo máy nếu còn lab đang chạy hoặc đang dừng/đã dừng.

Bộ hẹn giờ systemd dừng máy sau 90 phút, kể cả khi máy khởi động lại. Đây là lớp
dự phòng giảm chi phí, không phải bảo đảm xóa mọi tài nguyên khi runner bị mất hoặc
workflow bị hủy cưỡng bức. Khi đó cần kiểm tra EC2 theo nhãn `Project=NetPolGuard`,
`Environment=github-ci`, `Run=<run>-<attempt>`; thu hồi bằng chứng trước khi xóa.
Vai trò IAM, instance profile và nhóm bảo mật dùng lại giữa các lượt chạy.

## Kiểm chứng

170 kiểm thử cục bộ đạt trước lượt chạy thật đầu tiên. Các kiểm thử vòng đời AWS
dùng mô phỏng để xác nhận chặn sai project, chặn lab trùng, điều kiện giữ/xóa máy.
AWS IAM Access Analyzer kiểm tra chính sách và trả `findings: []`.
Kết quả này chưa thay thế lượt GitHub Actions thực tế.

## Tài liệu tham khảo

- [AWS: chính sách giới hạn EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ExamplePolicies_EC2.html).
- [AWS: hành động và điều kiện quyền Systems Manager](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ssm.html).
