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

## Đọc phạm vi kiểm thử của một PR

Khi chuẩn bị bộ regression, chương trình đối chiếu trực tiếp hai cây Git tại baseSha và headSha. Trong pr-source.json, fixtureScope giữ mã đối tượng Git của bảy tệp đầu vào trong examples/runtime ở cả hai phiên bản. Danh sách changedFromBase ghi tệp có nội dung khác nhau. Đây là so sánh hai trạng thái, có thể bao gồm thay đổi trên nhánh đích sau khi tách nhánh PR. Nếu thiếu tệp hoặc gặp liên kết tượng trưng, bước chuẩn bị dừng trước khi mở lab. Bảng kê chỉ mô tả đầu vào dự kiến. Cần xem riêng báo cáo thăm dò để biết đã thực thi những gì.

| Tệp | Vai trò |
|---|---|
| app.yaml, controls-app.yaml | Ứng dụng thử nghiệm và thành phần đối chứng |
| tam.yaml, controls.json | Kỳ vọng kết nối và cấu hình kiểm tra điều kiện đo |
| baseline.yaml, blocked.yaml, open.yaml | Chính sách nền, trường hợp thiếu quyền và trường hợp thừa quyền |

Ví dụ, ở [PR số 2](https://github.com/hutusnov/KLTN/pull/2), mã điều phối và mã PR cùng là 95da5c7f. Khi đối chiếu lại với nhánh đích ad4837c6, cả bảy tệp đều giống nhau. Nhóm đã kiểm tra nội dung bảy tệp trong source.tar.gz của phiên 43598058782 trùng mã đối tượng Git tại headSha. [Bảng kê tái lập](experiments/pr2-inputs.json) được tạo sau phiên chạy. Phiên này cho thấy bộ ca cố định đã được chạy trên mã PR, chưa kiểm chứng một PR thay đổi chính sách ứng dụng. Có thể tính lại phần so sánh bằng hàm fixture_scope trong scripts/pr_gate.py với hai mã đầy đủ trong bảng kê.

Khi PR chỉ sửa chính sách bên ngoài examples/runtime, trạng thái thành công của bộ ca mẫu không xác nhận ứng dụng đó vẫn đáp ứng TAM. Chưa chạy quy trình mới trên GitHub Actions. Việc ghi phạm vi đầu vào không thay đổi tiêu chí đánh giá kết nối.

## Khôi phục khi chính sách nền của PR gây lỗi

Trong bộ regression trên lab CI, lần kiểm tra đầu áp dụng examples/runtime/baseline.yaml của commit PR. Khi kết thúc, chương trình áp dụng bản baseline.yaml từ mã điều phối đã được người vận hành chọn. Cần chạy quy trình từ phiên bản điều phối tin cậy. Nếu mã điều phối trùng mã PR thì hai bản có thể giống nhau. Cơ chế này dành cho các thay đổi quy tắc của cùng chính sách api-ingress trong kltn-s2. Việc áp dụng lại một tệp không xóa tài nguyên khác do PR tạo, cũng không khôi phục toàn bộ trạng thái cụm.

Gói bằng chứng giữ runtime/controller-baseline.yaml và trường restorePolicySha256 trong runtime/verification.json. Khi xét trạng thái thành công, cổng đối chiếu bản lưu với nội dung từ mã điều phối, kiểm tra mã băm và kiểm tra tệp trong gói xuất. Chạy trực tiếp run_s2_lab.py mà không truyền cặp tham số --restore-policy và --restore-sha256 vẫn dùng chính sách trong thư mục hiện tại.

Trong kiểm thử mô phỏng, khi lần đo nền cho thấy frontend bị chặn, chương trình dừng các ca tiếp theo, áp dụng bản điều phối rồi thăm dò lại. Kết quả restoreCheck.passed cho biết lần đo khôi phục riêng có đạt hay không. Bộ kiểm thử vẫn thất bại vì PR đã làm mất kết nối. Báo cáo tổng hợp chỉ xác nhận đầy đủ chuỗi khôi phục khi có đủ bốn lượt đo. Chưa kiểm chứng đường khôi phục này trên cụm thật.

## Giới hạn

Tính đúng của TAM vẫn cần con người xem xét. Bộ kiểm thử không thay thế review mã.
Hủy cưỡng bức hoặc mất runner có thể để trạng thái `pending`; cần kiểm tra lab,
khôi phục bằng chứng rồi chạy lại. Cơ chế tự dừng máy vẫn giữ EBS nếu chưa xuất
được dữ liệu. Chưa có kết quả performance nhiều nút hoặc Train Ticket từ workflow này.

## Tài liệu tham khảo

- [GitHub commit statuses](https://docs.github.com/en/rest/commits/statuses).
- [GitHub deployment environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).
- [Lab và chính sách thu hồi](aws-runtime-ci.md).
