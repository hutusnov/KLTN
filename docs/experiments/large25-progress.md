# NetPolGuard – kết quả ngày 25/12/2026

## RQ2 – hai ứng dụng cùng cụm, quy mô lớn

Đã xác minh 2/90 cặp ở vòng 1. Cả hai chiến lược phát hiện cùng hai sai lệch thiếu quyền. Chưa có ca thừa quyền hoặc đối chứng âm ở quy mô này. Tổng số phép thử chính giảm từ 2.896 xuống 144 (95,03%). Trung vị của hai tỷ lệ giảm thời gian là 88,73%. Chưa dùng con số này để kết luận cho toàn bộ chuỗi lớn.

| Ca | Thứ tự | Quan hệ | Toàn ma trận | S2 | Giảm thời gian |
|---|---|---|---:|---:|---:|
| TeaStore, missing-rule | Toàn ma trận trước | r010 | 1.448 lần, 2.571,61 giây | 132 lần, 489,83 giây | 80,95% |
| Online Boutique, target-mismatch | S2 trước | r008 | 1.448 lần, 2.434,02 giây | 12 lần, 84,82 giây | 96,52% |

Đo thời gian thực của từng chiến lược trên hai ứng dụng đồng thời, không cộng thời gian riêng từng ứng dụng. Chưa tính khởi động cụm, xác nhận nền và khôi phục. S2 chỉ thăm dò tập được chọn. Không diễn giải phần không đo là khớp.

Máy m7i-flex.4xlarge tại Sydney, 16 vCPU, 64 GiB RAM, Kubernetes 1.33.0, Cilium 1.18.3, containerd 2.0.2. Giới hạn 230 Pod. TeaStore có 5 dịch vụ ở 11 bản sao, 2 dịch vụ giữ một bản sao. Online Boutique có 9 dịch vụ ở 6 bản sao và 3 dịch vụ giữ một bản sao. Tổng cộng 114 Pod ứng dụng, 6 Pod hỗ trợ, 12 Pod hệ thống, thêm tối đa 79 Pod thăm dò. Mỗi cặp bản sao thử một lần, thời hạn 1 giây, chờ sẵn sàng 240 giây, kiểm tra mỗi 2 giây, giới hạn CPU của Pod thăm dò 1.000m.

Kiểm tra mở kết nối bằng chính sách cho phép bổ sung tạm thời ở các cổng thử trong từng namespace. Sau khi gỡ, cả ba lượt nền đều khớp 48 quan hệ, lần lượt mất 2.435,90, 2.417,50 và 2.420,69 giây. Sau mỗi cặp đều kiểm tra lại nền. Lịch tự dừng chính lúc 17 giờ 09 phút và dự phòng lúc 17 giờ 15 phút, giờ Việt Nam. Bộ giới hạn chủ động tạo dấu budget-stop trước ca 02 khi thời gian dự phòng cho ca tiếp theo và xuất dữ liệu không còn đủ theo ước lượng. Tiến trình báo FileExistsError ở biên này. Đã kiểm tra chưa áp dụng thay đổi cho ca 02, lưu hai cặp, trả giới hạn Pod về 150, giảm số bản sao về mức vừa và yêu cầu dừng lúc 15 giờ 04 phút. Đã xác nhận trạng thái stopped và loại máy m7i-flex.2xlarge.

### Đối chiếu ngoại tuyến

Mã nguồn 11b57f06. Giải nén NetPolGuard-Large25-R1-00-01.zip vào thư mục mới. Kiểm tra SHA-256 rồi giải nén từng data.tar.xz tại thư mục gốc của gói. Từ kho mã chạy lệnh sau với $data là đường dẫn tuyệt đối tới thư mục gói.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.summarize_s2 large "$data/replay.json" "$data/out" --bounded "$data/out"
~~~

Kết quả phải có scheduleComplete bằng false, verifiedPrefix bằng 2 và nextIndex bằng 2. Nếu đo tiếp, dùng vòng 1, chỉ số 2. Không chạy lại hai cặp đã lưu. Cần tính riêng thời gian xác nhận nền khi lên lịch đợt mới.

## RQ3 – đối chứng Gemini

Gemini 3.1 Flash-Lite đạt 4/4 trên hai lỗi Ledger và hai lỗi Relay. Cả bốn bản vá được Kubernetes chấp nhận, sửa đúng mục tiêu và không phát sinh sai lệch khác trong TAM. Quy tắc cũng đạt 4/4. Không suy rộng từ bốn ca. Chi tiết và lệnh đối chiếu nằm trong [báo cáo Gemini](gemini-verified.md), gói dữ liệu NetPolGuard-Gemini-25.zip và Phụ lục H. Cụm WSL2 được dọn sau từng ca.
