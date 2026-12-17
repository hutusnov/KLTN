# Bàn giao cho Quốc Việt ngày 17/12/2026

Mục tiêu là kiểm tra NetPolGuard có phát hiện hồi quy theo ý định kết nối khi người khác tự cấu hình ứng dụng Kubernetes hay không. Tú phụ trách cổng CI/CD và đo EC2. Việt có thể làm hai phần đầu trên máy riêng. Không cần mở AWS cho các bước ngoại tuyến.

## 1. Rà soát 18 ca RQ1 trước khi đọc thêm kết quả

Nhận riêng slot-2.zip, giải nén rồi mở teastore.html và online-boutique.html. Đọc README.md trong gói. Nếu cần tạo lại, từ gốc kho mã với Python 3.12 và dependencies trong requirements.lock, chạy trong PowerShell với thư mục đầu ra mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.package_rq1_review ../phieu-moi
~~~

Việt chỉ dùng slot-2.zip. Tú dùng slot-1.zip. Mỗi người đọc chín ca TeaStore và chín ca Online Boutique. Ghi rõ những kết quả hoặc nhãn đã từng xem, kể cả khi làm EKS. Không lấy đầu ra của công cụ làm đáp án. Không trao đổi trước khi cả hai nộp phiếu.

**Bàn giao** hai tệp đã xuất teastore.json và online-boutique.json trong thư mục riêng. Giữ nguyên bản gốc. Tú đối chiếu sau khi nhận đủ hai bộ. Nếu không bảo đảm tính độc lập thì giữ nhãn sơ bộ. Xem [quy trình](../research-design/rq1-review.md).

## 2. Tự cấu hình một ứng dụng nhỏ để kiểm tra khả năng áp dụng

Sau khi nộp phiếu, tạo nhánh feature/independent-app-check từ phiên bản chứa commit 92f27e70. Ghi mã commit thực dùng. Đặt tài liệu và cấu hình trong docs/independent-app/. Giữ nguyên mã nguồn NetPolGuard. Nếu gặp bước buộc phải sửa mã, ghi lệnh và lỗi để Tú tái lập trước khi thay đổi.

Tự chọn tên ứng dụng, không gian tên, nhãn, cổng TCP khác 8080 và chức năng các thành phần. Đề xuất hai nguồn và hai đích để có ít nhất một quan hệ nằm ngoài đích bị sửa. Dùng Deployment, khai báo rõ quan hệ được phép và bị từ chối trong tam.yaml trước khi viết chính sách. Chuẩn bị app.yaml, baseline.yaml, controls.json và ba phiên bản chính sách đầy đủ. Ghi dự đoán theo từng mã quan hệ trước khi đo.

| Tệp thay cho baseline.yaml | Thay đổi cần kiểm tra |
|---|---|
| blocked.yaml | Thu hồi một quyền kết nối cần giữ |
| open.yaml | Cho phép thêm một nguồn cần bị chặn |
| equivalent.yaml | Đổi cách viết chính sách nhưng giữ nguyên quyền trong TAM |

### Kiểm tra ngoại tuyến

Chạy từ gốc kho mã. Để thử nhanh cú pháp với ví dụ sẵn có, đặt $app thành examples/runtime và thay equivalent bằng baseline trong danh sách. Lần đó chỉ kiểm tra cú pháp và trường hợp không có thay đổi.

~~~powershell
$env:PYTHONPATH = 'src;.'
$app = 'docs/independent-app'
git rev-parse HEAD
python -m netpolguard validate-tam "$app/tam.yaml"
if ($LASTEXITCODE -ne 0) { throw 'TAM chưa hợp lệ' }
foreach ($case in 'blocked','open','equivalent') {
    python -m netpolguard plan-probes --tam "$app/tam.yaml" --strategy change-aware --selection-rule relation-endpoints-v1 --baseline-tam "$app/tam.yaml" --before "$app/app.yaml" "$app/baseline.yaml" --after "$app/app.yaml" "$app/$case.yaml"
    if ($LASTEXITCODE -ne 0) { throw $case }
}
~~~

Lưu kế hoạch từng ca, xem selectedRelations, omittedRelationIds và fallbackReason. Ca đổi cách viết vẫn có thể được chọn để thăm dò. Kế hoạch chỉ mô tả phạm vi cần đo. Không suy ra kết nối được phép hay bị chặn từ bước này.

### Đo khi có cụm thử nghiệm được phép sử dụng

Kiểm tra dịch vụ và khả năng kết nối trước khi áp chính sách hạn chế. Đo toàn ma trận với chính sách nền. Chỉ tiếp tục khi đủ bằng chứng và toàn TAM khớp. Với từng ca, áp một phiên bản, đo toàn ma trận, lưu TAM, OAM và báo cáo, sau đó khôi phục nền và đo lại. Nếu thiếu bằng chứng thì ghi rõ lý do, không quy lỗi cho NetworkPolicy. Giữ riêng các tệp từng lượt. Không gộp vào 180 cặp EC2.

**Bàn giao** cấu hình, lệnh, phiên bản công cụ, bảng dự kiến và quan sát theo từng quan hệ, các bước cần can thiệp thủ công. Khi có phép đo, thêm phiên bản Kubernetes và Cilium, số nút, Pod và bản sao thực tế, thời hạn chờ, số lần thử và thời gian. Nếu mới chạy ngoại tuyến, để trống cột quan sát. Một ứng dụng bổ sung chỉ cho biết khả năng áp dụng trong trường hợp đó.

## 3. Hồ sơ EKS sau khi nộp phiếu

Đã có [bảng ghép sáu ca](eks/runs/e1-vs-ec2.csv) và [nội dung chương 4–5](eks/runs/e1-chuong-4-5.md). Chỉ cần kiểm tra liên kết tới bằng chứng và ghi nhận phần chưa xác minh. Sáu phiếu [E1](eks/review/e1/README.md) độc lập với bộ 18 ca ở phần 1. Người đã xem kết quả E1 không ký thay người rà soát. Chưa cần chạy lại cụm.

Sau khi có kết quả toàn ma trận, dùng [hướng dẫn kiểm tra lại hồ sơ](audit-runtime.md) để đối chiếu dữ liệu thô với TAM và báo cáo của từng lần đo.
