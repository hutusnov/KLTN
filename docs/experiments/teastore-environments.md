# Đối chiếu TeaStore giữa EC2 và EKS

[Phiên EC2 48738106362](https://github.com/hutusnov/KLTN/actions/runs/48738106362) có gói dữ liệu 16498834962. Phía EKS sử dụng [bản tổng hợp TeaStore E1](../eks/runs/e1-20261214144050-teastore-5.json). Cả hai đều là lượt kiểm tra bổ sung. Không gộp vào 180 cặp S1.

| Ca | Trước thay đổi | Khi áp dụng thay đổi | Sau khôi phục |
|---|---|---|---|
| peer-mismatch | 21/21 khớp | r010 thiếu quyền | 21/21 khớp |
| extra-peer | 21/21 khớp | r015 thừa quyền | 21/21 khớp |
| equivalent-peer | 21/21 khớp | 21/21 khớp | 21/21 khớp |

Cả ba lượt kiểm tra nền đầu đợt cũng khớp 21/21. Tổng cộng mỗi môi trường có 12 ma trận, 252 lần đo chính và 1.260 phép đối chứng. Ghép theo mã ca và giai đoạn vì thứ tự thực thi khác nhau. Cả 12 ma trận khớp về số phép đo và tập sai lệch, gồm cả chiều thừa hoặc thiếu quyền. Không so sánh thời gian và không tính các phép đo lặp là ca lỗi độc lập.

## Mức kiểm chứng

- Đã đối chiếu SHA-256 của gói EC2 với bản ghi GitHub và mười tệp đầu vào cục bộ với mã băm trong bản tổng hợp EKS. Tám tệp có cùng nội dung JSON giữa hai môi trường. Danh sách ca và bảng mã băm khác nhau vì bộ EC2 khai báo chín ca, EKS khai báo ba ca. Ba ca thực thi trùng toàn bộ nội dung, kể cả phép sửa và nhãn dự kiến.
- Phía EC2 đã dựng lại OAM từ từng mẫu, kiểm tra danh tính Pod, các kết nối đối chứng và chính sách quan sát. Mỗi ma trận có 21 cặp nguồn và đích theo cổng, mỗi cặp thử một lần, thời hạn một giây và giới hạn CPU của Pod thăm dò 100m.
- Phía EKS mới đối chiếu bản tổng hợp. Chưa dựng lại OAM từ tệp thô của EKS. Kết quả chỉ cho thấy khả năng tái hiện ba ca đã chọn. Xem riêng [Online Boutique](boutique-environments.md) vì dữ liệu EC2 của ứng dụng này thuộc bộ 180 cặp.

## Tái lập

[Chương trình](../../scripts/compare_teastore_environments.py) đọc trực tiếp tệp lab.zip. [Kết quả từng giai đoạn](teastore-environments.json) lưu mã phiên, mã kiểm tra và cấu hình thực thi.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.compare_teastore_environments ../reconcile-main/results/rq-batch-48738106362 teastore-local.json
Compare-Object (Get-Content docs/experiments/teastore-environments.json) (Get-Content teastore-local.json) -SyncWindow 0
```
