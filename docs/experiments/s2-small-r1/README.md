# RQ2 – Đo S2 trên cụm một nút, quy mô nhỏ, vòng 1

Đợt chạy từ 22:49:34 ngày 16/12 đến 01:06:02 ngày 17/12/2026 (UTC+7), mã 6029999eca6669a81ca7b1d0ac4cebdcf16f0036. Đã hoàn tất 18/18 cặp của vòng này, tương ứng 18/90 cặp theo lịch quy mô nhỏ. Không gộp với 180 cặp S1. Các ca đã được dùng khi khảo sát S2 ngoại tuyến. Phép đo đánh giá chi phí trên tập đã biết.

| Ứng dụng có thay đổi | Cặp | Lần thử chính toàn ma trận | Lần thử chính S2 | Trung vị mức giảm thời gian toàn nhánh | Trung vị mức giảm thời gian thăm dò ứng dụng bị sửa |
|---|---:|---:|---:|---:|---:|
| TeaStore | 9 | 747 | 54 | 76,19% | 83,56% |
| Online Boutique | 9 | 747 | 18 | 82,79% | 85,58% |
| Cả vòng | 18 | 1.494 | 72 | 80,57% | 85,52% |

Số lần thử chính giảm 95,18%. S2 chọn hai trong 48 quan hệ mỗi ca. Cả 16 lượt sai lệch theo toàn ma trận đều được S2 phát hiện đúng chiều. Hai ca đối chứng không ghi nhận sai lệch. Không có bất đồng trên quan hệ được đo. Kết quả chỉ so sánh với toàn ma trận, không xác nhận độc lập nhãn RQ1. Mỗi ca mới đo một lần, số đích thay đổi còn giới hạn ở hai dịch vụ.

Ví dụ khi xóa quy tắc tại TeaStore, toàn ma trận mất 197,21 giây cho 83 lần thử, S2 mất 47,17 giây cho 6 lần. Cả hai ghi nhận thiếu quyền ở r010. [Bảng từng cặp](pairs.csv) lưu thời gian gốc. Mức giảm tính bằng 100 × (1 − thời gian S2 / thời gian toàn ma trận) cho từng cặp, sau đó lấy trung vị. Chín cặp chạy toàn ma trận trước có trung vị 78,52%, chín cặp chạy S2 trước có trung vị 82,16%. Hai nhóm gồm các ca khác nhau nên chưa thể quy chênh lệch cho thứ tự chạy.

## Điều kiện và bằng chứng

- EC2 m7i-flex.xlarge, 4 vCPU, 16 GiB danh định, một nút kind Kubernetes v1.33.0, Cilium v1.18.3. [Thông số và kết quả](summary.json) ghi mã ảnh và tài nguyên nút.
- TeaStore có 12 Pod ứng dụng. DB và registry mỗi thành phần một bản sao, năm thành phần còn lại mỗi thành phần hai bản sao. Online Boutique có 12 Pod gồm cả bộ tạo tải, mỗi thành phần một bản sao. Mỗi ứng dụng có thêm ba Pod hỗ trợ. Tổng cấu hình 30 Pod trước khi tính Pod thăm dò và hệ thống.
- Mỗi cặp Pod thử TCP một lần, thời hạn 1 giây, khoảng thử lại 0,2 giây không phát sinh lượt bổ sung. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi 2 giây, giới hạn CPU Pod thăm dò 1000m. Đo ba lượt nền, sau mỗi ca khôi phục rồi đo lại toàn ma trận. Hai ứng dụng chạy song song trong mỗi chiến lược. [Quy tắc tính thời gian](../rq2-s2-block.md).
- Hồ sơ tại máy gồm 22 gói dữ liệu, lệnh run.sh và mã nguồn. SSM vẫn báo InProgress khi kiểm tra cuối dù tiến trình đã nhả khóa và complete.json ghi đủ 18 cặp. Đã lấy gói cuối trực tiếp, kiểm tra SHA-256, giải nén và tính lại từ dữ liệu thô. EC2 xác nhận stopped lúc 01:14:31 ngày 17/12. Giữ ổ EBS của lab. Không coi đây là một phiên SSM đã báo Success.

## Tái lập ngoại tuyến

Dùng thư mục đích mới. Gói ZIP chứa thông tin nội bộ của cụm, không đưa lên kho công khai.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.extract_s2 ../../NetPolGuard-S2-small-R1.zip docs/experiments/s2-small-r1/SHA256SUMS ../verify-s2-1612
python -m scripts.summarize_s2 small ../verify-s2-1612/recomputed.json ../verify-s2-1612/out --verify-round docs/experiments/s2-small-r1
~~~

Tham số `--verify-round` đối chiếu toàn bộ 13 cột của từng cặp và nội dung `summary.json` trước khi lưu kết quả tính lại. Chọn đường dẫn đầu ra mới khi chạy lại.
