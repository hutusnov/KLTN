# Cài đặt NetPolGuard và chạy thử trước buổi bảo vệ

## Dùng gói ngoại tuyến trên Windows x64

Máy cần CPython 3.12 bản 64 bit có venv và pip. Giải nén toàn bộ gói vào thư mục mới, mở PowerShell tại thư mục chứa Install-Offline.cmd và chạy lần lượt.

~~~powershell
python --version
.\Install-Offline.cmd
.\.venv\Scripts\netpolguard.exe --help
~~~

Tệp lệnh tạo môi trường .venv mới và cài tám gói từ wheels theo mã SHA-256 trong requirements.lock. Tệp lệnh dừng nếu thư mục .venv đã tồn tại. Sau khi cài, dùng trực tiếp chương trình trong .venv. Nếu chuyển sang đường dẫn khác, giải nén lại gói và cài trong thư mục mới.

## Cài từ kho mã

Từ thư mục chứa pyproject.toml, dùng Python 3.11 trở lên. Cách này cần kết nối để tải phụ thuộc khi chưa có bộ cài. Trên Linux, thay .venv\Scripts bằng .venv/bin và dùng dấu gạch chéo phù hợp.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m pip check
~~~

## Kiểm tra hai chức năng tại máy

~~~powershell
$cli = '.\.venv\Scripts\netpolguard.exe'
& $cli diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json --format markdown
$LASTEXITCODE
& $cli plan-probes --strategy change-aware --tam examples/planner/tam.yaml --baseline-tam examples/planner/tam.yaml --before examples/changes/before.yaml --after examples/changes/after.yaml
~~~

Lệnh đầu so sánh hai quan hệ trên dữ liệu minh họa. Cả hai khớp và mã thoát bằng 0. Lệnh thứ hai dùng bộ dữ liệu khác. Xem selectedRelations để biết quan hệ được chọn và omittedRelationIds để biết quan hệ chưa kiểm tra. Giá trị not-evaluated ở ciVerdict cho biết chưa có kết luận CI. Hai lệnh này không tạo Pod, không yêu cầu kubeconfig và không cung cấp số liệu đo mới.

## Ranh giới gói cài và demo

Gói CLI gồm chương trình, lược đồ TAM/OAM và dữ liệu minh họa. Gói trình diễn RQ2 riêng dùng kết quả EC2 đã lưu. Để dùng môi trường vừa cài với gói trình diễn, đặt biến NPG_PYTHON bằng đường dẫn tuyệt đối tới .venv\Scripts\python.exe trong cùng phiên PowerShell rồi chạy Demo-RQ2.cmd từ thư mục trình diễn. Tài liệu demo và kịch bản chạy trên cụm nằm trong kho mã tại docs/demo-thesis.md và docs/experiments/rq2-s2-block.md.

## Dựng lại gói ngoại tuyến

Tại gốc kho mã trên Windows x64 với Python 3.12 và Git, dùng thư mục đầu ra mới. Bản đã kiểm tra dùng mã nguồn 032068e5. Mỗi lần dựng mới cần lưu tệp khóa riêng vì phiên bản phụ thuộc gián tiếp có thể thay đổi.

~~~powershell
$dest = New-Item -ItemType Directory -Path ../NetPolGuard-CLI-local -ErrorAction Stop
python -m pip wheel --wheel-dir "$dest/wheels" . --only-binary=:all:
Get-ChildItem "$dest/wheels/*.whl" | ForEach-Object {
    $x = $_.Name.Split('-')
    "$($x[0])==$($x[1]) --hash=sha256:$((Get-FileHash $_.FullName).Hash.ToLower())"
} | Set-Content "$dest/requirements.lock" -Encoding ascii
git archive --format=zip -o "$dest/examples.zip" HEAD examples/tam/minimal.yaml examples/oam/match.json examples/planner examples/changes
Expand-Archive "$dest/examples.zip" $dest.FullName
Copy-Item scripts/Install-Offline.cmd,docs/install-cli.md $dest.FullName
~~~

## Đóng gói CLI cho Linux amd64

Từ thư mục gốc, dùng Docker với BuildKit. Lần dựng cần mạng để tải ảnh Python, các thư viện và kubectl. Dockerfile cố định ảnh nền theo mã băm và kiểm tra SHA-256 của kubectl 1.33.0. Tệp Dockerfile.dockerignore giới hạn dữ liệu gửi tới bộ dựng ở mã Python, lược đồ và hai tệp cấu hình đóng gói. Không đưa kubeconfig hay kết quả thí nghiệm vào ảnh.

~~~bash
docker build --platform linux/amd64 -t netpolguard:local .
python3 scripts/check_cli_image.py netpolguard:local
docker run --rm --network none --read-only --cap-drop ALL -v "$PWD/examples:/examples:ro" netpolguard:local diff --tam /examples/tam/minimal.yaml --oam /examples/oam/match.json
~~~

Ảnh chạy bằng UID và GID 65532. Lệnh mặc định là netpolguard. Có thể gọi mô-đun khắc phục bằng `docker run --rm --network none --entrypoint python netpolguard:local -m netpolguard.remediation --help`. Ảnh này chạy công cụ điều phối. Pod thăm dò trong cụm vẫn dùng ảnh và giới hạn tài nguyên riêng. Không cần cấp quyền quản trị cụm cho các lệnh ngoại tuyến.

### Nạp lại gói do GitHub Actions tạo

Giải nén gói cli của quy trình Package and test CLI vào một thư mục mới. Chạy các lệnh sau tại đó trên Linux.

~~~bash
sha256sum -c SHA256SUMS
docker load -i netpolguard-linux-amd64.tar.gz
docker run --rm --network none "netpolguard:$(cat commit.txt)" --help
~~~

Tệp commit.txt xác định phiên bản mã nguồn, image.txt ghi mã ảnh, dung lượng tính bằng byte, danh tính người dùng và kiến trúc. Tệp checks.txt ghi kết quả từ CLI đã đóng gói. Có thể cài riêng tệp .whl bằng pip trong môi trường Python có đủ thư viện từ requirements.lock. Gói .whl không chứa kubectl. Cần cài công cụ này trên máy chạy lệnh thăm dò trực tiếp.

### Kết quả kiểm tra bản đóng gói

[Lượt 50571107167](https://github.com/hutusnov/KLTN/actions/runs/50571107167) tại 667cccf4 đã dựng ảnh Linux amd64 dung lượng 250.735.768 byte. Gói NetPolGuard-CLI-667cccf4.zip có dung lượng 92.275.610 byte. [Bảng kiểm](experiments/cli-package.json) lưu mã băm của gói và từng tệp. Tệp trên GitHub Actions được giữ 14 ngày.

Ba phép thử dùng cùng TAM mẫu với hai quan hệ. OAM gốc cho hai kết quả khớp và mã 0. Khi đổi tất cả kết quả thử thành kết nối được, công cụ báo một quan hệ thừa quyền và trả mã 1. Khi đổi tất cả thành hết thời gian chờ với đối chứng hợp lệ, công cụ báo một quan hệ thiếu quyền và trả mã 1. CLI từ wheel cũng đã chạy thành công trên Windows với OAM gốc trong môi trường riêng. Ba phép thử này chỉ kiểm tra xử lý dữ liệu ngoại tuyến.

## Kiểm thử trực tiếp trên Kubernetes

[Lần chạy 50572124028](https://github.com/hutusnov/KLTN/actions/runs/50572124028) dùng ảnh từ lần đóng gói 50571107167. Quy trình kiểm tra mã băm tệp nén và mã ảnh trước khi chạy. Container chỉ đọc cấu hình cụm kind, kịch bản và dữ liệu mẫu. Thư mục mã nguồn không được gắn vào container. Tiến trình dùng UID và GID của máy chạy để ghi kết quả.

| Chính sách | Khớp | Thừa quyền | Thiếu quyền | Mã thoát |
|---|---:|---:|---:|---:|
| Ban đầu | 3 | 0 | 0 | 0 |
| Mở rộng quyền | 2 | 1 | 0 | 1 |
| Thu hẹp quyền | 2 | 0 | 1 | 1 |
| Khôi phục | 3 | 0 | 0 | 0 |

Mỗi trạng thái có ba quan hệ, mỗi quan hệ thử đến hai bản sao đích, mỗi bản sao thử ba lần. Tổng cộng có 72 lần thử kết nối. Không có quan hệ nào thiếu bằng chứng. [Nhật ký tóm tắt](experiments/cli-runtime.json) lưu thời điểm, mã phiên bản và số liệu.

Để kiểm tra lại, giải nén regression-50572124028-1.zip vào thư mục evidence rồi chạy từ gốc kho đã cài CLI.

```bash
python -c "from scripts.pr_gate import replay_suite, Path; raise SystemExit(0 if replay_suite(Path('evidence')) else 1)"
```

Để thử phiên bản mới, chọn **Regression restoration on kind → Run workflow**, chọn nhánh và bật tùy chọn **Run lab from the packaged CLI image**. Quy trình này dựng lại ảnh từ nhánh đã chọn. Khi bỏ chọn, quy trình chạy trực tiếp trên máy chạy GitHub Actions.
