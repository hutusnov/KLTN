# Áp dụng NetPolGuard cho ứng dụng mới

## Chuẩn bị

Dùng Python 3.11 trở lên trong môi trường ảo. Từ thư mục gốc chạy lần lượt các lệnh sau.

```powershell
python -m pip install -r requirements.lock
python -m pip install --no-deps -e .
python -m netpolguard validate-tam examples/runtime/tam.yaml
python -m netpolguard probe --help
```

Hai lệnh cuối không truy cập cụm. Kết quả `valid: true` chỉ xác nhận cấu trúc và tham chiếu. Người quản lý ứng dụng vẫn cần xác nhận từng quyền kết nối.

## Chuyển từ ví dụ sang ứng dụng cần kiểm thử

1. Chọn cụm thử nghiệm có hỗ trợ thực thi NetworkPolicy. Xác nhận ngữ cảnh bằng `kubectl config current-context`. Kiểm tra quyền đọc tài nguyên liên quan và tạo, theo dõi, thu kết quả, xóa Pod thăm dò trong các không gian tên thử nghiệm. Không dùng quyền quản trị toàn cụm làm yêu cầu mặc định.
2. Sao chép [TAM mẫu](../examples/runtime/tam.yaml) sang thư mục riêng. Đối chiếu tên, loại tài nguyên, không gian tên và nhãn với bản triển khai. Ví dụ, frontend được kết nối tới api qua TCP 8080, outsider phải bị chặn. Thay các quan hệ theo yêu cầu của ứng dụng mới, không suy ra kỳ vọng từ chính sách đang kiểm thử.
3. Chuẩn bị [cấu hình đối chứng](../examples/runtime/controls.json) và [tài nguyên đối chứng](../examples/runtime/controls-app.yaml) tương ứng. Kiểm tra khả năng tiếp nhận kết nối tại đích để tránh quy mọi lần hết thời gian chờ cho chính sách mạng.
4. Kiểm tra TAM mới. Trên cụm cô lập, xác nhận ứng dụng sẵn sàng và đường truyền hoạt động trước khi áp dụng chính sách nền. Chạy toàn ma trận sau khi chính sách có hiệu lực. Chỉ chấp nhận mốc đối chiếu khi mọi quan hệ đều khớp và đủ bằng chứng.
5. Sau thay đổi, dùng thư mục kết quả mới. Với cách chọn theo thay đổi, lưu thêm cấu hình trước và sau. Định kỳ chạy toàn ma trận để kiểm tra quan hệ bị bỏ qua.

Ví dụ lệnh sau dùng các biến PowerShell trỏ tới hai tệp đầu vào, tên ngữ cảnh đã xác nhận và đường dẫn kết quả mới. Lệnh tạo Pod trên cụm.

```powershell
python -m netpolguard validate-tam "$Tam"
python -m netpolguard probe --tam "$Tam" --controls "$Controls" --context "$LabContext" --strategy full-matrix --output "$Output"
```

## Giới hạn diễn giải

Pod thăm dò mô phỏng nguồn qua không gian tên và nhãn. Cần kiểm tra lại nếu ứng dụng phụ thuộc vào danh tính hoặc cơ chế chuyển tiếp khác. Kết nối TCP thành công không chứng minh giao dịch nghiệp vụ thành công. Kết quả chỉ bao phủ các quan hệ đã khai báo và thực sự quan sát. Cấu hình EC2 trong thực nghiệm chưa xác lập yêu cầu phần cứng tối thiểu.

## Kiểm tra riêng gói cài đặt

Để kiểm tra chương trình khi tách khỏi kho mã nguồn, nhóm đóng gói phiên bản 3ac8bf35 thành wheel và cài vào môi trường Python 3.12.14 mới trên Windows. Chương trình chạy trong thư mục tạm, không dùng PYTHONPATH. Đầu vào gồm TAM, cấu hình trước và sau thay đổi cùng OAM đã ghi. Bộ đối chiếu đọc báo cáo gốc riêng để kiểm tra mã thoát và phân loại từng quan hệ.

[Kết quả 12 lần phát lại](experiments/installed-cli.json) khớp với báo cáo gốc của phần dịch vụ Train Ticket ở 10, 25 và 50 Pod. Mỗi quy mô có cùng kết quả dưới đây.

| Giai đoạn | Khớp | Thiếu quyền | Chưa đo | Mã thoát |
|---|---:|---:|---:|---:|
| Chính sách nền | 13 | 0 | 0 | 0 |
| Sau thay đổi, toàn ma trận | 12 | 1 (r110) | 0 | 1 |
| Sau thay đổi, S2 | 1 | 1 (r110) | 11 | 1 |
| Sau khôi phục | 13 | 0 | 0 | 0 |

Để tái lập, chạy từ thư mục gốc với Python, Git, tar và uv. Đặt $Archives trỏ tới thư mục chứa ba tệp ZIP gốc có tên và mã băm trong bản ghi. Dùng thư mục làm việc mới cho mỗi lần chạy.

~~~powershell
$Work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$Record = Get-Content docs/experiments/installed-cli.json -Raw | ConvertFrom-Json
git archive $Record.source --format=tar -o "$Work/src.tar" pyproject.toml src requirements.lock
tar -xf "$Work/src.tar" -C $Work
python -m pip wheel --no-deps -w "$Work/dist" "$Work"
uv venv --python 3.12 "$Work/clean"
$Bin = "$Work/clean/Scripts"
uv pip install --python "$Bin/python.exe" -r "$Work/requirements.lock"
uv pip install --no-deps --python "$Bin/python.exe" "$Work/dist/$($Record.wheel)"
foreach ($Run in $Record.runs) {
    & "$Bin/python.exe" -I scripts/replay_installed_cli.py "$Bin/netpolguard.exe" (Join-Path $Archives $Run.archive) $Run.sha256 "$Work/$($Run.archive).out"
    if ($LASTEXITCODE -ne 0) { throw "Không tái lập được $($Run.archive)" }
}
~~~

Mỗi thư mục đầu ra có summary.json và bốn báo cáo. Mã 1 của lệnh kiểm thử biểu thị sai lệch, còn mã 0 của chương trình đối chiếu xác nhận kết quả phát lại đúng với hồ sơ. Mã băm wheel nhận diện bản đã thử, có thể khác khi đóng gói lại do thời điểm tạo tệp. Kiểm tra này xác nhận khả năng dùng gói cài đặt để đọc dữ liệu đã lưu. Nó không tạo kết nối mới, không đánh giá thời gian thăm dò và không chứng minh ứng dụng bất kỳ có thể triển khai mà không cần chuẩn bị TAM và cấu hình đối chứng.
