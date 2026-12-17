# Kiểm tra khả năng tái lập E1 từ dữ liệu gốc

Ngày 15/12/2026, 21:07:38–21:07:48 UTC+7 theo dấu thời gian tệp kiểm thử và JSON cuối. Công cụ tại `5eecd77bc3ddf8293d62e32c2fe04bb24348ed48`. Mã nền lúc đo là `c99158981b984fd7cde910c83e17bdcab155c474` cùng các bổ sung cục bộ cho Cilium 1.20 và Pod điều phối. Không gán commit hậu kiểm cho lượt đo. Trường commit trong JSON chỉ phiên bản ứng dụng.

## Câu hỏi và phương pháp

Hai gói đã lưu có tái tạo được các JSON tham chiếu sau bản gộp #6 không? So sánh SHA-256 với tham chiếu riêng, chạy [verify_archive](../verify_archive.py) qua [audit](../audit.py) để kiểm kê thành viên và mã băm, kiểm tra độ phủ và hướng sai lệch rồi so sánh đối tượng JSON sau giải mã. Thứ tự khóa và khoảng trắng không ảnh hưởng. Kiểm tra ngoại tuyến này không tạo quan sát mới và không thay thế rà soát nhãn độc lập.

| Gói | SHA-256 của tgz | Tệp đã xác minh | Kết quả |
|---|---|---:|---|
| [teastore-5](e1-20261214144050-teastore-5.json) | `20be80deeafa010d21742e646912ece60cb17475b00ecaf2f2a6f0ae13e6cd82` | 5.603 | Trùng JSON |
| [online-boutique-1](e1-20261214144050-online-boutique-1.json) | `ec40b3372e0e588a40d27c8f1a8f79bca50881842a100e4b236c2c225695701d` | 7.470 | Trùng JSON |

Hai gói đều đạt, không phát hiện chênh lệch. Tổng cộng 13.073 tệp trong hai bảng kê. 11 kiểm thử EKS đạt trong 0,117 giây. Dữ liệu đo cũ gồm 24 ma trận, 576 phép thử chính và 2.880 đối chứng. Không cộng phép tái lập vào số lượt đo.

## Tái lập

Dùng [khối lệnh P0.1](../ke-hoach-tiep-theo.md#p01--tái-lập-kết-quả-từ-hai-gói-gốc) ở thư mục gốc. Lần kiểm tra này dùng Python và kho gói của worktree liền kề. Mỗi lần tạo thư mục mới. Cần giữ cả hai tệp .sha256 cùng tên với gói.

~~~powershell
$env:PYTHONPATH = 'src'
$py = '../eks-viet/.venv/Scripts/python.exe'
$id = 'e1-20261214144050'
$d = "../eks-viet/results/eks/$id"
$new = New-Item -ItemType Directory "$d/check-$([guid]::NewGuid())"
& $py -m unittest discover -s tests -p 'test_eks*.py'
if ($LASTEXITCODE) { throw 'test' }
foreach ($job in 'teastore-5','online-boutique-1') {
    $ref = "docs/eks/runs/$id-$job.json"
    $out = "$new/$job.json"
    if ((Get-FileHash "$d/$job.tgz").Hash -ne (Get-Content $ref -Raw | ConvertFrom-Json).sha256) { throw 'hash' }
    & $py docs/eks/audit.py "$d/$job.tgz" $out
    if ($LASTEXITCODE) { throw 'audit' }
    & $py -c "import json,sys; a,b=[json.load(open(p,encoding='utf8')) for p in sys.argv[1:]];sys.exit(a!=b)" $ref $out
    if ($LASTEXITCODE) { throw 'mismatch' }
}
~~~

Nhật ký và JSON tái lập lưu riêng tại `results/eks/e1-20261214144050/check-3b9da5b7-a175-45c4-b14d-7c18ef2f5bfd/` trong worktree eks-viet. Xem [hồ sơ đo](e1-20261214144050.md), [phiếu](../review/e1/README.md) và [đối chiếu](e1-vs-ec2.csv).
