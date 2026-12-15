# Quốc Việt – Hoàn tất kiểm chứng EKS

Bắt đầu từ bản gộp #6 trên main (a6fce176). Việt phụ trách hồ sơ EKS. Tú cung cấp mã phiên đo EC2/kind, cấu hình và tệp kết quả tương ứng. Mọi đầu ra bên dưới đặt trong docs/eks. Chưa cần tạo lại cụm cho P0.

## Phạm vi đã có

[Phiên E1](runs/e1-20261214144050.md) trên một nút làm việc, chạy lần lượt TeaStore (7 Pod ứng dụng, 21 quan hệ) và Online Boutique (12 Pod, 27 quan hệ). Mỗi ứng dụng có ba lượt đo nền và ba ca, mỗi ca đo trước thay đổi, sau thay đổi và sau khôi phục. Tổng cộng 24 ma trận, 576 lượt thăm dò quan hệ. Sáu ca khớp [kỳ vọng ban đầu](cases.csv), gồm bốn ca gây sai lệch và hai đối chứng giữ nguyên quyền. Nhãn vẫn chờ rà soát. Chưa dùng E1 tính độ chính xác RQ1 hay mức tiết kiệm RQ2.

## P0.1 – Tái lập kết quả từ hai gói gốc

Việt chạy tại thư mục gốc kho mã với môi trường Python đã cài phụ thuộc. Giữ tệp .sha256 cùng tên cạnh mỗi gói .tgz. Thư mục đầu ra mới giúp tránh ghi đè lần kiểm tra trước.

~~~powershell
$env:PYTHONPATH = 'src'
$py = '.\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_eks*.py'
if ($LASTEXITCODE) { throw 'Tests failed' }
$id = 'e1-20261214144050'
$d = "results/eks/$id"
$new = New-Item -ItemType Directory -Path "$d/check-$([guid]::NewGuid())"
foreach ($job in 'teastore-5','online-boutique-1') {
    $ref = "docs/eks/runs/$id-$job.json"
    $out = Join-Path $new.FullName "$job.json"
    $expected = Get-Content $ref -Raw | ConvertFrom-Json
    if ((Get-FileHash "$d/$job.tgz" -Algorithm SHA256).Hash -ne $expected.sha256) { throw $job }
    & $py docs/eks/audit.py "$d/$job.tgz" $out
    if ($LASTEXITCODE) { throw $job }
    & $py -c "import json,sys; a,b=[json.load(open(p, encoding='utf8')) for p in sys.argv[1:]]; sys.exit(a!=b)" $ref $out
    if ($LASTEXITCODE) { throw "JSON mismatch $job" }
}
~~~

Ghi vào runs/e1-audit.md thời điểm, commit công cụ, commit đo, lệnh, SHA-256, số tệp (dự kiến 5.603 và 7.470), kết quả từng gói và chênh lệch nếu có. Thiếu gói thì ghi rõ phần chưa xác minh. Chỉ xác nhận tái lập khi cả hai gói khớp. Giữ riêng dữ liệu gốc, thông tin đăng nhập và kubeconfig.

## P0.2 – Rà soát độc lập sáu nhãn cho RQ1

Việt chuẩn bị bộ đầu vào gồm TAM, nhãn workload và namespace, chính sách nền và phần thay đổi. Người rà soát độc lập tự suy ra tập quan hệ đổi quyền và chiều sai lệch trước khi xem OAM, cases.csv hoặc bảng đối chiếu. Ghi rõ nếu người rà soát đã xem kết quả. Không mô tả lần đọc đó là đánh giá mù.

Lưu phiếu trong review/e1/ theo từng ứng dụng và ca, gồm người đọc, ngày, phiên bản đầu vào, quy tắc làm thay đổi quyền và kết luận. Đối chứng cần giải thích vì sao tập quyền giữ nguyên. Giữ nguyên phiếu ban đầu khi bất đồng, ghi quyết định phân xử riêng. Chưa đủ bằng chứng thì giữ pending và evaluationEligible=false. Tách kết quả EKS khỏi tập EC2 ngay cả khi đã thống nhất nhãn.

## P0.3 – Đối chiếu với EC2/kind

Sau khi lập phiếu, sao chép [mẫu sáu dòng](doi-chieu-mau.csv) thành runs/e1-vs-ec2.csv. Việt điền từ bằng chứng của hai môi trường. Tú bàn giao phiên EC2 tương ứng hoặc xác nhận chưa có ca tương đương.

- Đối chiếu phiên bản ứng dụng, TAM, chính sách nền và ý nghĩa thay đổi. So nguồn, đích, namespace, nhãn, cổng và giao thức. Mã quan hệ trùng nhau chưa đủ để ghép cặp.
- Với mỗi ca, ghi đường dẫn bằng chứng, tập sai lệch quan sát trước, trong và sau thay đổi. Dùng [] khi đã đo và không có sai lệch. Ghi thiếu dữ liệu nếu chưa đo.
- Kết luận từng dòng là khớp, khác, không tương đương hoặc thiếu dữ liệu, kèm lý do. Báo số cặp so sánh được trên sáu ca và số khớp trong các cặp đó. Không gộp thời gian hoặc quy khác biệt cho EKS khi cấu hình cụm, số bản sao và cách triển khai khác nhau.

## P0.4 – Bàn giao cho báo cáo

Việt gửi một PR gồm hồ sơ kiểm tra, phiếu rà soát, bảng sáu dòng và runs/e1-chuong-4-5.md. Chương 4 mô tả phiên bản Kubernetes, CNI, cấu hình nút, Pod, bản sao, tham số thăm dò và quy trình khôi phục theo hồ sơ E1. Chương 5 có bảng kỳ vọng và quan sát, số ca đủ điều kiện, giới hạn và liên kết bằng chứng cho từng dòng. Tú kiểm tra trước khi đưa vào Word. Liệt kê riêng mục còn vướng và người cần bổ sung.

## P1 – Thử đo RQ2 riêng trên EKS sau P0

Chỉ triển khai khi bộ chạy hỗ trợ cả hai chiến lược trên cùng đầu vào và ghi thời gian theo cùng quy ước với EC2. Thử trước một ca gây sai lệch và một đối chứng trên TeaStore. Giữ cố định phiên bản, bản sao, timeout, số lần thử và điều kiện sẵn sàng. Đảo thứ tự hai chiến lược giữa các lần lặp, kiểm tra nền và khôi phục mỗi lần. Lưu mã phiên, cấu hình, số quan hệ được chọn, số lần thăm dò thực, thời gian thăm dò, tổng thời gian và sai lệch bị bỏ sót theo cặp.

Nếu tái lập được và giải thích được mọi chênh lệch, mở rộng sang sáu ca. Báo mức giảm từng cặp bằng 100 × (toàn ma trận − nhận biết thay đổi) / toàn ma trận khi mẫu số dương, rồi lấy trung vị. Đối chứng không có lỗi dùng để kiểm tra báo động giả. Tách dữ liệu thử khỏi phép đo chính. Chưa mở rộng đa nút hoặc Train Ticket trong đợt này.
