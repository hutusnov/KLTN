# Online Boutique trên EC2/kind – đối chiếu EKS E1

Phiên `rq-scale-small-20261212-01`, vòng 1, ngày 12/12/2026. Mã lệnh SSM `3fdc7e6f-e972-4882-b37a-41c26442daf8` tại ap-southeast-2. Đây là lệnh chạy trực tiếp trên EC2, không có mã GitHub Actions tương ứng.

Online Boutique có 12 Pod ứng dụng, một bản sao mỗi Deployment. Cụm kind một nút dùng Kubernetes v1.33.0 và Cilium 1.18.3. TeaStore chạy cùng cụm trong namespace khác. Trên EKS hai ứng dụng chạy tuần tự. Chỉ so sánh sai lệch trên 27 quan hệ TCP của Online Boutique, không gộp thời gian hoặc số lần thăm dò giữa hai nền tảng.

| Phiếu | Ca | Trước thay đổi | Toàn ma trận | Sai lệch | Khôi phục |
|---|---|---|---|---|---|
| B3 | extra-peer | case05/restored | case06 | r017 thừa quyền | case06/restored |
| B2 | peer-mismatch | case06/restored | case07 | r008 thiếu quyền | case07/restored |
| B1 | equivalent-peer | case16/restored | case17 | Không có | case17/restored |

Lấy lần khôi phục ngay trước ca làm trạng thái trước thay đổi. Cả ba ca đều khớp 27/27 quan hệ trước thay đổi và sau khôi phục. Hai ca liên tiếp dùng chung một mốc khôi phục. Không tính mốc chung thành hai phép đo độc lập.

## Kiểm tra từ thư mục gốc kho mã

~~~powershell
python docs/eks/runs/ec2-boutique/verify.py
~~~

[Quan sát EC2](observations.json) gồm tập quan hệ, kết quả từng quan hệ, trường from của chính sách app-adservice và SHA-256 của báo cáo gốc. Công cụ so mã băm của năm đầu vào với [EKS E1](../e1-20261214144050-online-boutique-1.json), tính lại sai lệch từ TAM và quan sát EC2 rồi đối chiếu ba trạng thái. Đối chiếu thêm trường from với các phiếu B1–B3 ở [PR #7](https://github.com/hutusnov/KLTN/pull/7). Chưa dùng các nhãn này để đánh giá chính thức.

Khi có thư mục results gốc của Tú, chạy thêm lệnh sau để tái tạo và đối chiếu bản trích. Thư mục này cần chứa phiên nêu trên với input.tgz và out. Bản trích không đủ để tự xác thực nội dung các tệp gốc khi thiếu thư mục đó.

~~~powershell
python docs/eks/runs/ec2-boutique/verify.py --results results
~~~
