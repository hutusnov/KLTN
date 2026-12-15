# Tái lập phép đo full-matrix trên EKS 1.35 với Cilium 1.20.5

## Phạm vi

Chỉ áp dụng cho lab một nút riêng, hai gói cố định trong [benchmarks/applications](../../benchmarks/applications) và sáu ca trong [cases.csv](cases.csv). Mỗi ứng dụng chiếm một namespace chưa tồn tại. Không đưa khóa AWS vào Pod. Thư mục kết quả chỉ lưu cục bộ. Cần có ngân sách, hồ sơ AWS và thời hạn thu hồi riêng cho mỗi lần tái lập.

## E1. Điều kiện môi trường

Dùng [cấu hình](cluster.yaml) và quy trình [readiness](readiness.md). Tạo thư mục mới results/eks/e1-YYYYMMDDHHMMSS theo UTC. Thay tên cụm, thẻ Run và IP quản trị trong bản sao cấu hình. Phiên bản add-on của lượt 14/12 là vpc-cni v1.23.3-eksbuild.2, kube-proxy v1.35.3-eksbuild.75 và coredns v1.13.2-eksbuild.82. Dùng eksctl 0.234.0 với --write-kubeconfig=false. Đợi EKS và nhóm nút ACTIVE. Tạo kubeconfig riêng bằng aws eks update-kubeconfig, xác minh bằng [target.py](target.py). Kiểm tra đúng account và tag trước mỗi bước thay đổi.

Khi IP thay đổi, dùng phiên AWS-StartPortForwardingSessionToRemoteHost qua đúng node SSM của lab tới DNS riêng của API, cổng 443. Trên bản sao kubeconfig thay server bằng https://127.0.0.1:18443, giữ nguyên CA, đặt tls-server-name bằng hostname EKS gốc. Kiểm tra readyz, ID instance, VPC, nhãn, quyền và context. Không mở CIDR toàn Internet. Cài chart Cilium 1.20.5 với [giá trị Helm](cilium.yaml). Kiểm tra trạng thái daemon, Hubble, CPU, IP, số chỗ Pod, chính sách tùy chỉnh và tắt thực thi policy của VPC CNI. Không tiếp tục nếu hạ tầng chưa đạt.

Các lệnh PowerShell dưới đây dùng ID lượt mới, AWS_PROFILE riêng, KUBECONFIG đã xác minh, Python 3.12 với requirements.lock, kubectl, tar và thư mục làm việc gốc. Mỗi lệnh phải thành công trước khi tiếp tục.

~~~powershell
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion -lt [version]"7.4") { throw "Dùng PowerShell 7.4 trở lên" }
$PSNativeCommandUseErrorActionPreference = $true
$env:PYTHONPATH = "src"
if ($run -notmatch '^e1-[0-9]{14}$' -or !$env:AWS_PROFILE -or !$env:KUBECONFIG) { throw "Kiểm tra mã lượt, profile và kubeconfig" }
$py = ".venv/Scripts/python.exe"
$d = (Resolve-Path "results/eks/$run").Path
$lab = "measure-$run"
& $py -c "import sys; from pathlib import Path; from docs.eks.target import verified_client; verified_client(Path(sys.argv[1]))" $d
$ctx = kubectl config current-context
& $py -m netpolguard.runtime.preflight --context $ctx --kubeconfig $env:KUBECONFIG --output "$d/preflight"
& $py docs/eks/control.py $d
& $py docs/eks/measure_pod.py $d
kubectl wait -n $lab --for=condition=Ready pod/runner --timeout=150s
kubectl cp requirements.lock "${lab}/runner:/work/requirements.lock"
kubectl exec -n $lab runner -- sh -ec 'python3 -m venv venv; venv/bin/pip install -r requirements.lock; wget -q https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl; wget -q https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl.sha256; echo $(cat kubectl.sha256) kubectl | sha256sum -c -; chmod +x kubectl'
$pkg = "results/eks/$run/package.tgz"
tar.exe -czf $pkg --exclude __pycache__ src/netpolguard docs/eks/in_pod.py docs/eks/run_120.py benchmarks/applications/teastore/generated benchmarks/applications/online-boutique/generated benchmarks/applications/teastore/source-lock.json benchmarks/applications/online-boutique/source-lock.json benchmarks/applications/teastore/image-lock.json benchmarks/applications/online-boutique/image-lock.json
kubectl cp $pkg "${lab}/runner:/work/package.tgz"
kubectl exec -n $lab runner -- tar -xzf package.tgz
$hash = & $py -c "from docs.eks.target import check;import hashlib,base64;print(hashlib.sha256(base64.b64decode(check('$env:AWS_PROFILE','kltn-eks-viet-$run')['certificateAuthority']['data'])).hexdigest())"
~~~

## E2. Đo tuần tự

Thực hiện trước cho teastore, sau đó online-boutique. Mỗi lần chọn tên job mới. Xác minh namespace của lần trước đã biến mất. [open_paths.py](open_paths.py) kiểm tra các đường TCP allow bằng Pod đại diện trước khi triển khai policy. Kết quả này độc lập với ba lần đo nền. Runner dùng ServiceAccount tạm, có thể tạo namespace và xóa hai namespace thí nghiệm. Quyền ghi workload được cấp bằng RoleBinding sau khi đối chiếu UID và runId. Quyền exec tại kube-system giới hạn ở Pod Cilium được xác định khi khởi tạo. Chỉ sử dụng trên cụm chuyên biệt.

~~~powershell
$app = "teastore"
$job = "$app-1"
& $py docs/eks/open_paths.py $d $app
if ($LASTEXITCODE) { throw "Dừng trước baseline" }
kubectl exec -n $lab runner -- sh -ec "test ! -e $job.log; export PATH=/work:/work/venv/bin:/usr/local/bin:/usr/bin:/bin PYTHONPATH=src; nohup venv/bin/python -u docs/eks/in_pod.py $app $job $ctx $hash > $job.log 2>&1 </dev/null &"
Start-Sleep -Seconds 5
$own = kubectl exec -n $lab runner -- cat "$job/namespace-ownership.json" | ConvertFrom-Json
if (!$own.uid) { throw "Kiểm tra log và UID" }
& $py docs/eks/measure_pod.py $d $own.namespace $own.uid $own.runId
if ($LASTEXITCODE) { throw "Dừng cấp quyền" }
kubectl exec -n $lab runner -- touch "bound-$job"
~~~

Theo dõi summary/progress.json và nhật ký của job. Pod chờ cấp quyền tối đa 180 giây. Hạn sống của Pod là ba giờ tính từ lúc tạo, không tự xóa cụm. Phải tải xong mọi lượt trước khi xóa Pod. Khi có summary/summary.json và artifact-hashes.json, thực hiện các bước sau.

~~~powershell
& $py docs/eks/fetch_run.py $d $job
if ($LASTEXITCODE) { throw "Kiểm tra lại gói bằng chứng" }
& $py docs/eks/audit.py "$d/$job.tgz" "docs/eks/runs/$run-$job.json"
~~~

[fetch_run.py](fetch_run.py) chia gói thành đoạn 512 KiB, hỗ trợ tiếp tục tải khi mất kết nối. [verify_archive.py](verify_archive.py) đối chiếu SHA-256 toàn gói và từng tệp. [audit.py](audit.py) chỉ xuất bảng tổng hợp khi đủ ba nền và các phép đo trước, trong, sau từng ca, đúng nhãn, không thừa hoặc thiếu quan hệ và cleanup đạt. Không sửa gói thất bại.

## E3. Thu hồi

Kiểm tra UID namespace, các Service LoadBalancer, Ingress, PVC/PV và tag Run. Đối chiếu runner-resources.json với tài nguyên thực tế. Xóa Pod, namespace đo và RBAC riêng theo danh sách này. Kết thúc đúng phiên SSM. Xóa stack nhóm nút, đợi DELETE_COMPLETE rồi xóa stack cụm tương ứng. Kiểm tra cả instance, EBS, ENI, VPC, log và tài nguyên còn thẻ. Ghi giờ UTC và kết quả đối chiếu. Không dùng xóa theo vùng hoặc account.

Tham khảo [kế hoạch](README.md), [AWS Session Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html) và [Cilium AWS CNI chaining](https://docs.cilium.io/en/stable/installation/cni-chaining-aws-cni/).
