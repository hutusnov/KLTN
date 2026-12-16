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
