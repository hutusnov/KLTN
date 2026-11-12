# Kiểm tra kết nối GitHub Actions tới AWS

## Mục tiêu

Workflow `.github/workflows/aws-connection-check.yml` kiểm tra OIDC và định danh project, không tạo EC2, cụm Kubernetes hoặc thay đổi tài nguyên AWS. Không dùng quyền đăng nhập thành công làm bằng chứng đã có quyền cấp phát lab.

## Cấu hình một lần

Trong repo `hutusnov/KLTN`, tạo Environment `aws-lab` với các biến:

| Biến | Giá trị |
|---|---|
| AWS_PROJECT_ID | 121378765151 |
| AWS_REGION | ap-southeast-2 |
| AWS_ROLE_ARN | ARN vai trò OIDC của project mới, sao chép từ AWS |

Vai trò AWS phải tin cậy provider `token.actions.githubusercontent.com`, audience `sts.amazonaws.com`, subject `repo:hutusnov/KLTN:environment:aws-lab` (với định dạng subject mặc định). Nếu repo đã tùy chỉnh subject, phải đối chiếu cấu hình thực tế trước khi sửa trust policy. Giới hạn các nhánh được triển khai vào Environment; dùng phê duyệt nếu gói GitHub hỗ trợ. Không lưu Access Key dài hạn trong repo hoặc GitHub Secrets.

## Chạy và nghiệm thu

Kiểm tra API GitHub ngày 12/11/2026 xác nhận repo dùng `use_immutable_subject=true`, prefix `repo:hutusnov@165801069/KLTN@1401921051`. Với Environment `aws-lab`, subject cần đối chiếu trong trust policy là `repo:hutusnov@165801069/KLTN@1401921051:environment:aws-lab`, không dùng mẫu chỉ chứa tên repo ở trên. Không chuyển về subject cũ hoặc mở wildcard để né kiểm tra danh tính.

1. Đưa workflow lên nhánh mặc định qua quy trình review của nhóm.
2. Mở Actions → Check AWS connection → Run workflow.
3. Duyệt Environment nếu có yêu cầu.
4. Kiểm tra các bước cấu hình, đăng nhập và định danh đều đạt; phần Summary ghi project `121378765151`, vùng `ap-southeast-2`.

Workflow chỉ chạy thủ công, thời gian tối đa 5 phút, một lượt đồng thời. Cấu hình sai project/vùng hoặc thiếu ARN bị chặn trước khi xin quyền AWS. Không in token hoặc thông tin xác thực vào log.

## Trạng thái và giới hạn

Đã chuẩn bị mã workflow; chưa xác nhận Environment/role đã tồn tại và chưa có lượt Actions thực tế. Action ghim SHA `ff717079ee2060e4bcee96c4779b553acc87447c`, đối chiếu trực tiếp nhãn `v4` từ repo upstream ngày 12/11/2026. Không coi workflow này là hoàn thành CI gate của NetPolGuard.

Cập nhật 12/11/2026: Environment và ba biến đã xác nhận đúng; workflow đã có trên main. Lượt `43133049532` đạt bước cấu hình nhưng AWS từ chối `sts:AssumeRoleWithWebIdentity`; chưa kết luận kết nối thành công. Đã bỏ input `allowed-account-ids` không được revision action v4 này hỗ trợ; vẫn chặn project/vùng sai trước đăng nhập và xác minh lại bằng STS sau đăng nhập. Cần đối chiếu trust policy AWS với subject thực tế rồi chạy lại.

## Tham khảo

- https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws
- https://github.com/aws-actions/configure-aws-credentials
