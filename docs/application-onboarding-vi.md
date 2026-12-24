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
