# Căn cứ xác định nhãn RQ1 cho 18 ca EC2

Đề cương Decuong_KLTN_23521696_23521782.pdf, trang 7 và mục 8 trang 8–9, yêu cầu gán trước sai lệch kỳ vọng, có ca đối chứng, đo lặp và tính các chỉ số phát hiện. Không thấy yêu cầu hai người đọc độc lập hay hệ số Kappa. Ngày 24/12/2026, sau khi đã biết kết quả đo, nhóm điều chỉnh cách xác minh nhãn. Giữ nguyên toàn bộ nhãn, ca và mẫu số. Không coi đây là kế hoạch phân tích đã đăng ký trước.

## Căn cứ và kết quả

1. Hai tệp cases.json tại c8cc1973 ngày 10/12 trùng về nội dung với gói đầu vào của 24 đợt đo. Kiểm tra SHA-256 của từng gói và đối chiếu chính sách sau thay đổi với dữ liệu đã lưu. Hai phiếu nộp sau thí nghiệm cùng khớp 432 ô. Giữ nguyên các cờ khác tên loại thay đổi. Các phiếu chỉ hỗ trợ rà soát, chưa xác minh cách tạo phiếu.
2. [NP-Guard v1.4.4](../docs/experiments/npguard-comparison.md) đối chiếu 47/48 quan hệ ở mỗi ca, riêng hai quy mô. Chỉ đọc trường static để so với nhãn đã xác lập. Không suy ngược nhãn từ kết quả thăm dò. Trên phạm vi này không có bất đồng. Đây là kiểm tra sau đo và cùng phụ thuộc vào cấu hình đầu vào.
3. [Kết quả tái tính](../docs/experiments/rq1-reference-confirmed.json) trên 360 OAM gồm 160 lượt đúng chiều, 0 báo nhầm, 0 bỏ sót. Đó là 16 tổ hợp ca và quan hệ qua 10 lượt, không phải 160 lỗi khác nhau. Hai ca đối chứng giữ nguyên quyền. [Chi tiết theo dạng thay đổi](../docs/experiments/rq1-replay.md).

## Phiếu xác nhận ngoại lệ

TeaStore r008 khác Online Boutique r008. Trong [TAM](../benchmarks/extended-candidates-v2/teastore/tam.json), nguồn và đích cùng là teastore-recommender, TCP 8080, kỳ vọng cho phép. NP-Guard loại kết nối cùng thành phần. Phép đo dùng Pod nguồn riêng.

- Đối chiếu [Deployment](../benchmarks/extended-candidates-v2/teastore/app.json) với [chính sách nền](../benchmarks/extended-candidates-v2/teastore/baseline.json). Đích có app=teastore và run=teastore-recommender. Nguồn cùng không gian tên có npg-application=teastore. Quy tắc app-teastore-recommender cho phép nguồn này tới TCP 8080.
- Chính sách trên không đổi qua chín ca TeaStore. Kiểm tra thêm [chính sách hỗ trợ](../benchmarks/extended-candidates-v2/teastore/control-policies.json) và chiều đi. Không có chính sách cô lập chiều đi trong bộ này. Dự kiến r008 khớp TAM. Chín ca Online Boutique giữ nguyên cấu hình TeaStore.
- Ngày 24/12/2026, Hữu Tú xác nhận thủ công có hỗ trợ rằng r008 khớp TAM (match). [Bản ghi](rq1-r008.json) gắn với gói đầu vào đã kiểm tra. Chốt nhãn theo phương pháp điều chỉnh cho 18 ca EC2 này. Hai phiếu vẫn giữ nguyên trạng thái ban đầu. Các cờ khác biệt cách đặt tên loại lỗi được lưu và không dùng để thay đổi nhãn. [Bản đối chiếu trước xác nhận](../docs/experiments/rq1-reference-audit.json) được giữ để truy vết.

## Tái lập

Từ thư mục gốc với PYTHONPATH chứa src và thư mục gốc, dùng bộ phiếu gốc, thư mục chứa 24 đợt và đường dẫn đầu ra mới. Không đưa phiếu cá nhân vào Git.

~~~powershell
python -m scripts.audit_rq1_reference ../../NetPolGuard-RQ1-review-24 ../reconcile-main/results audit-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq1-reference-confirmed.json audit-local.json
~~~

## Cảnh báo sai theo quan hệ và theo thay đổi

[Đối chiếu từ OAM toàn ma trận](../docs/experiments/rq1-clean-changes.json) dùng nhãn đã xác nhận cho 18 ca. Mỗi ca chạy năm vòng ở mỗi quy mô nhỏ và vừa. Mỗi lượt đối chiếu đủ 48 quan hệ của hai ứng dụng, kể cả ứng dụng không bị sửa.

| Đơn vị tính | Số báo sai / số có thể báo sai |
|---|---:|
| Lượt quan hệ không sai lệch trong 16 ca có lỗi | 0 / 7.520 |
| Lượt quan hệ trong hai ca đối chứng | 0 / 960 |
| Lượt chạy toàn ma trận của hai ca đối chứng | 0 / 20 |
| Ca đối chứng có ít nhất một lần báo sai | 0 / 2 |

Tỷ lệ dương tính giả theo quan hệ là 0/8.480. Trong đó, 7.520 lượt thuộc các ca có lỗi vì mỗi lượt chỉ sai một trong 48 quan hệ (16 × 10 × 47). Hai ca đối chứng là `teastore/equivalent-peer` và `online-boutique/equivalent-peer`. Cả hai cùng một loại thay đổi, mỗi ca được lặp mười lần. Kết quả chưa cho phép ước lượng tần suất cảnh báo nhầm trên các loại thay đổi hợp lệ khác. Cảnh báo ở đây là sai lệch kết nối, không bao gồm lỗi hạ tầng hay mọi nguyên nhân làm CI thất bại.

~~~powershell
python -m scripts.rq1_clean_changes ../../NetPolGuard-RQ1-review-24 ../reconcile-main/results clean-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq1-clean-changes.json clean-local.json
~~~
