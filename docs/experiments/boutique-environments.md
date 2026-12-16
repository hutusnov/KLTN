# Đối chiếu Online Boutique giữa các môi trường

**Mã phiên gửi cho người phụ trách EKS.** Dùng năm đợt EC2/kind `rq-scale-small-20261212-01` đến `rq-scale-small-20261212-05`, ứng dụng online-boutique, chiến lược full-matrix. Mỗi đợt có đủ ba ca tại bảng dưới. Đối chiếu với phiên EKS `e1-20261214144050`, gói `online-boutique-1`. Các mã này là tên đợt thực nghiệm, không phải mã lượt GitHub Actions.

| Ca | 01 | 02 | 03 | 04 | 05 | Sai lệch sau thay đổi trên cả năm vòng và trong bản tổng hợp EKS |
|---|---|---|---|---|---|---|
| peer-mismatch | case07 | case04 | case10 | case07 | case03 | r008 thiếu quyền |
| equivalent-peer | case17 | case07 | case07 | case12 | case11 | Không có |
| extra-peer | case06 | case01 | case15 | case00 | case08 | r017 thừa quyền |

Mỗi thư mục caseNN chứa data.tar.xz. Ví dụ ở đợt 01, mở out/case07/full-matrix/online-boutique/oam.json trong gói case07. Đường dẫn restored thay cho full-matrix chứa phép đo khi trả về nền. Mã băm từng gói ở [small-archives.json](ec2-180/small-archives.json). Cả 15 lượt là tập con của 180 cặp đang có. Không tăng cỡ mẫu.

## Phạm vi tương ứng

- [Bản tổng hợp EKS](../eks/runs/e1-20261214144050-online-boutique-1.json) có ba ca với 27 quan hệ TAM. Chương trình kiểm tra mã băm của mười tệp đầu vào với phiên bản gốc đã lưu. Máy thực hiện đối chiếu chưa có gói thô EKS nên chưa tính lại OAM của EKS.
- Trên EC2, chương trình kiểm tra mã băm gói đầu vào và 25 gói kết quả gồm 10 gói nền và 15 gói ca. Các tệp ứng dụng, TAM, chính sách nền, chính sách hỗ trợ và cấu hình đối chứng có nội dung JSON trùng nhau. So sánh phép sửa và mã băm sau sửa của từng ca vì bộ EC2 có chín ca còn bộ EKS có ba.
- Cả hai cấu hình dùng 12 Pod ứng dụng Online Boutique. EC2 chạy đồng thời TeaStore trong không gian tên khác. Chương trình kiểm tra nguồn và đích thuộc kltn-s4-online-boutique, đối chiếu chính sách trong không gian tên này rồi tính lại từng kết nối TCP. EC2 có ba lượt nền đầu đợt và khôi phục sau mỗi ca. EKS có thêm cửa sổ nền trước từng ca. Không thay thế một cửa sổ đo bằng cửa sổ khác.
- [Lượt kind trên Windows](../../results/s4-online-boutique-20261020-03/summary/summary.json) có cùng mười tệp đầu vào với EKS và cùng sai lệch trên cả ba trạng thái từng ca. Đây là nguồn đối chiếu riêng, không gắn nhãn EC2.

**Diễn giải.** Khi bộ chọn không khớp, frontend mất quyền truy cập adservice qua TCP 9555. Khi thêm nguồn, npg-outsider được phép truy cập ngoài kỳ vọng. Ca đối chứng không thay đổi quyền. Các phép đo nền và khôi phục đều khớp TAM. Phạm vi kết luận chỉ là tái hiện cùng tập sai lệch trên ba ca. Không so sánh tốc độ, không suy ra độ chính xác RQ1 từ sự đồng thuận giữa các môi trường và không coi đây là đánh giá S1/S2 trên EKS.

## Tái lập

Từ thư mục gốc kho mã, trỏ tham số đầu tới thư mục chứa năm đợt EC2 đã lưu. Chương trình đọc cục bộ và tạo tệp mới. Bài kiểm thử riêng đối chiếu [bảng từng đợt](boutique-environments.json) với các nguồn trong Git, không thay thế bước đọc gói EC2.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.compare_boutique_environments ../reconcile-main/results boutique-local.json
Compare-Object (Get-Content docs/experiments/boutique-environments.json) (Get-Content boutique-local.json) -SyncWindow 0
python -m unittest discover -s tests -p test_boutique_environments.py
~~~
