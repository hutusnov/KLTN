# Lượt đầu cohort mở rộng: TeaStore, lô 1, full-matrix

Lượt [48673419156](https://github.com/hutusnov/KLTN/actions/runs/48673419156), nguồn `c47db3d314b0f64974526d257d87453abbef31ef`, kết thúc **failure ở bootstrap**. Chưa triển khai TeaStore, chưa chạy baseline hoặc mutation; không có kết quả accuracy/hiệu năng từ lượt này.

## Cấu hình dự kiến và thực tế

Suite `rq-batch`, ứng dụng TeaStore, chiến lược full-matrix, lô 1. Thứ tự ca được khóa bằng seed 20261211: equivalent-peer → peer-mismatch → extra-peer. Dự kiến 21 quan hệ TAM, ba baseline đầu và baseline trước/mutant/khôi phục cho từng ca, tổng 12 cửa sổ đo. Đây là kế hoạch, không phải số phép đo đã thực hiện.

Máy cấp phát `i-0ef0bb8ccb7ccd4a6`, ổ `vol-01b93e61382ad731b`; yêu cầu EC2 m7i-flex.large, 2 vCPU, RAM danh nghĩa 8 GiB, gp3 30 GiB. Kubernetes 1.33.0, Cilium 1.18.3 và 10 Pod nền TeaStore là cấu hình dự kiến; bootstrap chưa hoàn tất nên không ghi đây là inventory đã quan sát.

## Nguyên nhân quan sát được

Log ghi lỗi HTTP 502 Bad Gateway từ snapshot Ubuntu `20261203T000000Z` khi tải `python3.12-venv_3.12.3-1ubuntu0.18_amd64.deb`. APT báo không tải đủ archive; trình dựng cụm ghi FAILED. Giai đoạn tải archive ghi 7 phút 7 giây, 84,2 MB; không phải thời gian probe.

Không dùng lỗi này làm false negative của NetPolGuard. Không thay snapshot hoặc package version để bỏ qua ràng buộc môi trường. Lượt thất bại được giữ trong hồ sơ hao hụt thực nghiệm; lần thử lại phải có run ID và thư mục mới.

## Bằng chứng và thu hồi

- Đã tải artifact và kiểm tra kích thước 1.962 byte, SHA-256 `035ec08ef49e7bf65ebcd9bf621bc31cd5df103421d41ecb462b67a5eca672d1`.
- Biên nhận workflow ghi exported=true, EC2 terminated, liệt kê ổ gốc tương ứng. Chưa xác nhận độc lập EBS vì phiên CLI hết hạn; đăng nhập lại đang chờ người dùng.
- Quyền nhánh tạm `70435877` đã gỡ sau khi workflow kết thúc.
- Hồ sơ local: `results/rq-batch-48673419156/`, có `collect.ps1`, `observe.py`, gói lab/cleanup, metadata GitHub và quan sát SSM. Hồ sơ khởi chạy: `results/rq-batch-launch-20261211-01/`.

## Lệnh đã dùng

`collect.ps1` tải đúng run/commit, từ chối ghi đè và đối chiếu SHA-256. Đọc `tar -tzf results/rq-batch-48673419156/lab/evidence.tar.gz` và `tar -xOzf results/rq-batch-48673419156/lab/evidence.tar.gz bootstrap/bootstrap.log` để xác định lỗi. `observe.py` kiểm tra tag Run/Project và chỉ đọc tiến trình của đúng máy; không khởi động lại máy đã dừng.

## Tiếp theo

Hoàn tất kiểm kê độc lập EC2/EBS; kiểm tra tải gói từ cùng snapshot và khả năng thử lại có giới hạn. Sau đó chạy lại đúng TeaStore/lô 1/full-matrix trước khi chuyển chiến lược. Không mở đồng thời nhiều lab và không cộng lượt lỗi bootstrap vào các phép đo đã hoàn tất.

## Sửa bước cài gói sau lỗi tải

Bootstrap được bổ sung tối đa hai lần cài cùng tập gói từ snapshot cũ, dùng chung ngân sách 600 giây (timeout có tối đa 10 giây để kết thúc tiến trình), nghỉ 5 giây trước lần hai. Giữ cache APT đã tải và kiểm tra chữ ký; không chuyển sang kho không khóa phiên bản. Thời hạn dựng cụm và vòng đời lab hiện có không được tăng.

Ba kiểm thử shell dùng lệnh giả xác nhận: thành công ngay không retry, lỗi lần đầu thử lại đúng snapshot, lỗi liên tục dừng sau lần hai. Không cài gói thật trong kiểm thử. Kiểm tra cú pháp Bash đã thực hiện với LF; phiên bản làm việc Windows ban đầu có CRLF gây lỗi kiểm tra shell và đã được chuẩn hóa. Chưa có bằng chứng lần thử lại trên AWS thành công; đăng nhập còn chờ.
