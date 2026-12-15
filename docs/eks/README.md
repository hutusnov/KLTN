# Kiểm chứng NetPolGuard trên Amazon EKS

**Kết quả ngày 15/12/2026** · Sáu ca full-matrix khớp kỳ vọng trên TeaStore và Online Boutique. Đã thu hồi cụm. Nhãn đang chờ rà soát độc lập.

[Báo cáo thực nghiệm](runs/e1-20261214144050.md) · [Bản Word](runs/KLTN-Kiem-chung-EKS.docx) · [Hướng dẫn tái lập](reproduce-120.md) · [Kiểm kê sau thu hồi](runs/e1-20261214144050-cleanup.json)

Kết quả kiểm chứng khả năng triển khai trên EKS được phân tích riêng với 180 cặp EC2/kind. Phần dưới lưu kế hoạch ban đầu và tiêu chí nghiệm thu.

## Bắt đầu từ đây

Nhánh bàn giao dựa trên `main` tại `4043415fffd23215731f7d4bf563a1e4a34d280e`. Tạo nhánh làm việc riêng trong bản sao sạch.

```powershell
git fetch origin feature/eks-validation-plan
git switch -c feature/eks-validation origin/feature/eks-validation-plan
git rev-parse HEAD
git status --short
```

Đọc [quy ước](../../AGENTS.md), [sáu ca dự kiến](cases.csv) và [phiếu ghi kết quả](run-template.md). Bắt đầu với E0. Không cần quyền AWS để làm bước này.

**Nội dung giao việc có thể sao chép**

> Đọc docs/eks/README.md. Thực hiện E0 trên nhánh feature/eks-validation. Tạo docs/eks/readiness.md, chuẩn bị cấu hình hạ tầng tái lập được, dự toán và cách dọn tài nguyên, bổ sung kiểm thử ngoại tuyến. Dừng trước thao tác tính phí cho đến khi nhóm chốt ngân sách và quyền. Sau khi đủ điều kiện, thực hiện E1–E3 lần lượt. Mỗi lần chạy dùng thư mục mới và báo rõ bước nào có bằng chứng. Không thay đổi máy đo của Tú, không dùng thông tin đăng nhập của người khác, không sửa nhãn để khớp kết quả.

## E0 — Chuẩn bị ngoại tuyến

1. Tạo môi trường Python riêng. Dùng phiên bản theo [pyproject.toml](../../pyproject.toml) và [tệp khóa](../../requirements.lock). Chạy các lệnh dưới đây từ gốc kho mã. Ghi lệnh, mã thoát và phiên bản vào phiếu.
2. Đối chiếu [TeaStore](../../benchmarks/applications/teastore/generated/cases.json) và [Online Boutique](../../benchmarks/applications/online-boutique/generated/cases.json) với TAM, chính sách nền và cột mã quan hệ trong CSV. Giữ các giá trị băm và trạng thái duyệt gốc.
3. Kiểm tra các phụ thuộc vào cụm cục bộ, ảnh container, vùng tên, RBAC, quyền đọc bằng chứng Cilium, giới hạn Pod/IP và chi phí. Không chạy quy trình EC2/kind để tạo EKS.
4. Lập dự toán ở ap-southeast-2 gồm thời gian tồn tại cụm, EC2, EBS, IPv4, NAT nếu dùng, lưu lượng và nhật ký. Đề xuất một cụm tạm, một nút chạy ứng dụng, lần lượt từng ứng dụng ở mức nhỏ. Chọn loại máy sau khi cộng tài nguyên hệ thống, ứng dụng, Pod thăm dò và phần dự phòng. Nêu thời lượng, mức chi tối đa, người chịu trách nhiệm thu hồi và giờ xóa dự kiến. Không mặc định EKS miễn phí.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe -m netpolguard.runtime.preflight --help
.\.venv\Scripts\python.exe scripts/run_s4_experiment.py --help
```

## E1 — Kiểm tra hạ tầng và khả năng quan sát

- Chỉ tạo tài nguyên khi có quyền và dự toán được chấp thuận. Dùng danh tính riêng của Việt. Với project chung KLTN, xác nhận STS trả về `121378765151`, vùng `ap-southeast-2`. Dừng nếu sai đích. Dùng tên riêng, thẻ môi trường, tệp kubeconfig và context riêng. Không dùng chung máy, khóa, vùng tên, cấu hình mạng hoặc bộ hẹn giờ của đợt EC2. Không sửa quyền cấp project.
- Ghi phiên bản EKS, loại nút, số nút Ready, CNI, chế độ thực thi NetworkPolicy và cấu hình Hubble. Chọn cấu hình Cilium tương thích EKS, kiểm tra khả năng quan sát trên nút chạy Pod. Không bật đồng thời hai bộ thực thi chính sách. Xác minh phiên bản và giới hạn trước khi cài.
- [Kiểm tra đầu vào](../../src/netpolguard/runtime/preflight.py) đọc DaemonSet Cilium. [Mã thăm dò](../../src/netpolguard/runtime/probe.py) dùng Hubble để xác nhận lưu lượng bị chặn. Nếu chỉ có VPC CNI và thiếu bằng chứng tương ứng, ghi chặn ở E1. Không bỏ bước kiểm tra, không coi timeout hoặc HTTP 5xx là bằng chứng chính sách từ chối.
- Kiểm tra một kết nối được phép và một kết nối bị chặn giữa các Pod thử nghiệm tách biệt. Xác nhận địa chỉ, định danh Pod, giao thức, cổng và bằng chứng chặn. Đảm bảo thăm dò không nhận lưu lượng của Service ứng dụng. Chỉ chuyển E2 khi đối chứng đạt và quyền tối thiểu đã được kiểm tra.

## E2 — Kiểm tra nền và sáu ca chẩn đoán

[Trình chạy](../../src/netpolguard/experiments/runner.py) trên nhánh này dùng toàn ma trận và tự quản lý vòng đời vùng tên. Kiểm tra vùng tên đích chưa tồn tại. Không chạy trên cụm dùng chung hoặc môi trường sản xuất. Dùng định danh mới cho mỗi lượt. Đoạn sau là mẫu cho PowerShell sau E1, không phải bộ lệnh đã chạy trên EKS.

```powershell
$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "src"
$py = ".\.venv\Scripts\python.exe"
$cfg = $env:KLTN_EKS_KUBECONFIG
$ctx = $env:KLTN_EKS_CONTEXT
if (!$cfg -or !$ctx -or !$env:AWS_PROFILE) { throw "Thiếu cấu hình EKS riêng" }
$project = aws sts get-caller-identity --profile $env:AWS_PROFILE --region ap-southeast-2 --query Account --output text
if ($LASTEXITCODE -or $project -ne "121378765151") { throw "Sai project" }
if ($ctx -notmatch '^arn:aws:eks:ap-southeast-2:121378765151:cluster/kltn-eks-viet-[a-z0-9-]+$') { throw "Sai context lab" }
$endpoint = aws eks describe-cluster --name ($ctx.Split('/')[-1]) --profile $env:AWS_PROFILE --region ap-southeast-2 --query cluster.endpoint --output text
if ($LASTEXITCODE -or !$endpoint) { throw "Không xác minh được EKS" }
$server = kubectl --kubeconfig $cfg --context $ctx config view --minify -o jsonpath='{.clusters[0].cluster.server}'
if ($LASTEXITCODE -or $server -ne $endpoint) { throw "Sai API server" }
$run = "results/eks/" + [DateTime]::UtcNow.ToString("yyyyMMddTHHmmssZ")
New-Item -ItemType Directory -Path $run | Out-Null
& $py -m netpolguard.runtime.preflight --context $ctx --kubeconfig $cfg --output "$run/preflight"
if ($LASTEXITCODE) { throw "Dừng tại E1" }
foreach ($app in @("teastore","online-boutique")) {
    & $py scripts/run_s4_experiment.py --bundle "benchmarks/applications/$app/generated" --output "$run/$app" --context $ctx --kubeconfig $cfg --baseline-repeats 3 --attempts 1 --wait-timeout 240 --probe-cpu-limit 1000m --seed 20261020
    if ($LASTEXITCODE) { throw "Dừng để kiểm tra bằng chứng và dọn tài nguyên" }
}
```

Trước khi siết chính sách, xác nhận ứng dụng sẵn sàng và kết nối cần thiết thông suốt. Ba lần toàn ma trận tại nền phải khớp với TAM. Sau đó mỗi ca chỉ thay đổi một chính sách, ghi OAM, so với nhãn trước khi chạy, khôi phục và kiểm tra lại. Nếu nền sai, thiếu quan sát, dọn dẹp lỗi hoặc sai định danh, dừng và lưu bằng chứng. Kiểm tra lại cả quan hệ ngoài danh sách dự kiến bị ảnh hưởng.

## E3 — Bàn giao và thu hồi

- Điền [phiếu](run-template.md) thành `docs/eks/runs/<run-id>.md`. Giữ dữ liệu gốc, cung cấp đường dẫn kho riêng và mã băm. Không đẩy khóa, kubeconfig, token, nhật ký nhạy cảm hoặc tệp lớn. Đưa báo cáo đã rà soát, mã tái lập và kiểm thử vào PR.
- Kiểm tra xóa vùng tên của lần chạy, dịch vụ tạo bộ cân bằng tải, tài nguyên lưu trữ của lab, nhóm nút và cụm theo đúng thứ tự phụ thuộc. Đối chiếu các tài nguyên còn lại theo thẻ và ID, lưu biên bản kể cả khi chạy thất bại. Không xóa tài nguyên dùng chung. Dừng EC2 riêng lẻ không đủ để kết thúc chi phí EKS.
- Tiêu chí bàn giao gồm hai bộ nền đạt ba lần, sáu ca có kết quả và bằng chứng khôi phục, ghi nhận sai khác nếu có, cùng xác nhận thu hồi. Nếu bị chặn, báo rõ lần chạy cuối và điều kiện còn thiếu. Không đánh dấu hoàn tất dựa trên kiểm thử cục bộ.

## Ranh giới với RQ2

Sáu ca này kiểm tra tính khả thi trên EKS. Trình chạy hiện tại ghi `canonical-runtime/full-matrix`, nhãn có `evaluationEligible=false`. Không suy ra độ chính xác chính thức hoặc mức giảm thời gian từ đây. Chỉ mở bước so sánh hai chiến lược sau khi nhóm thống nhất cùng gói dữ liệu, phiên bản, lựa chọn quan hệ, kế hoạch ghép cặp và cách đo. Lúc đó tách riêng theo nền tảng, CNI và quy mô. Không trộn EC2/kind với EKS, không dùng sáu ca để thay 18 ca mỗi vòng.

## Tài liệu để kiểm tra trước khi triển khai

- [Cilium trên AWS với VPC CNI](https://docs.cilium.io/en/stable/installation/cni-chaining-aws-cni/) — đối chiếu mô hình mạng và giới hạn.
- [Chi phí EKS](https://aws.amazon.com/eks/pricing/) — dự toán theo phiên bản và thời lượng.
- [Thu hồi cụm EKS](https://docs.aws.amazon.com/eks/latest/userguide/delete-cluster.html) — kiểm tra phụ thuộc trước khi xóa.
