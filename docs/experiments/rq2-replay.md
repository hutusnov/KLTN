# Đối chiếu S2 với kết quả toàn ma trận đã lưu

**Kết quả.** Trong 180 cặp EC2, S2 chọn đủ 160 lượt quan hệ có sai lệch từng được toàn ma trận ghi nhận. Tuy nhiên, 160 lượt này chỉ liên quan đến **bốn quan hệ khác nhau**. Mỗi ca sửa chính sách của một trong hai dịch vụ. Kết quả cho thấy S2 chọn đúng phạm vi trên bộ ca này, chưa chứng minh mức bao phủ trên dịch vụ khác.

| Ứng dụng thay đổi | Quan hệ thiếu quyền | Số lượt | Quan hệ thừa quyền | Số lượt |
|---|---|---:|---|---:|
| TeaStore | r010 | 60 | r015 | 20 |
| Online Boutique | r008 | 60 | r017 | 20 |

Có thêm 20 lượt đối chứng không phát sinh sai lệch. Mỗi cấu hình được lặp năm vòng ở hai quy mô. Đây là phân tích hồi cứu của [180 cặp đã đo](ec2-180/README.md), không tạo thêm mẫu cho RQ1. Nhãn vẫn sơ bộ. Bộ chọn S2 được phát triển sau khi có dữ liệu nên cần kiểm chứng trên các đích độc lập.

## Đọc kết quả

Ví dụ ở dòng đầu [bảng đối chiếu](rq2-replay.csv), ca missing-rule trên TeaStore làm r010 thiếu quyền. Từ cấu hình trước và sau khi xóa quy tắc, S2 chọn cả r010 và r015 vì có cùng đích. Trong 83 lần thử chính của toàn ma trận, 6 lần thuộc hai quan hệ này. Cột missed trống cho biết mọi sai lệch quan sát được đều nằm trong phạm vi chọn. Các quan hệ ngoài phạm vi vẫn là chưa thử đối với S2.

| Quy mô | Cặp | S0 đã đo | S1 đã đo | Số lần thử thuộc phạm vi S2 trong dữ liệu S0 | Sai lệch ngoài phạm vi S2 |
|---|---:|---:|---:|---:|---:|
| Nhỏ | 90 | 7.470 | 3.735 | 360 | 0/80 |
| Vừa | 90 | 42.570 | 21.285 | 2.160 | 0/80 |

Mỗi lượt chọn 2 trong 48 quan hệ. Ở quy mô vừa, hai quan hệ TeaStore có 42 cặp Pod, còn hai quan hệ Online Boutique có 6 cặp. Số lần thử dự kiến phụ thuộc số bản sao. Không suy ra thời gian tiết kiệm từ số lần thử. Chưa chạy S2 trên cụm, chưa kiểm chứng việc thay đổi thứ tự và tải thăm dò có làm thay đổi kết quả kết nối hay không.

## Tái lập và demo

Từ thư mục gốc của kho mã, có thể trình bày ngay bằng CSV. Câu lệnh đầu kiểm tra dữ liệu EC2 đã tổng hợp, câu lệnh cuối kiểm tra cách nhận biết bỏ sót khi cố ý bỏ một quan hệ trong ví dụ giả lập.

~~~powershell
$env:PYTHONPATH = 'src'
python docs/experiments/ec2-180/verify.py
$rows = Import-Csv docs/experiments/rq2-replay.csv
$rows[0] | Format-List
$rows | Group-Object observed | Select-Object Count,Name
$rows | Where-Object { $_.missed -or $_.fallback -ne '{}' }
python -m unittest discover -s tests -p test_replay_s2_ec2.py
~~~

Để tính lại từng dòng, cần thư mục gốc chứa các khối dữ liệu thô, gồm input.tgz, out/before.json và caseNN/data.tar.xz trong mỗi khối. Máy lưu dữ liệu dùng đường dẫn tương đối dưới đây. Tệp đầu ra phải chưa tồn tại.

~~~powershell
python -m scripts.replay_s2_ec2 ../reconcile-main/results rq2-replay-local.csv
Compare-Object (Get-Content docs/experiments/rq2-replay.csv) (Get-Content rq2-replay-local.csv) -SyncWindow 0
~~~

[Chương trình](../../scripts/replay_s2_ec2.py) kiểm tra SHA-256 của đầu vào và từng gói ca, dựng lại đột biến, đối chiếu cấu hình với mã băm trong kế hoạch đã lưu và so sánh chính sách thực tế. S2 chỉ nhận TAM và hai cấu hình. Sau khi chọn, chương trình đối chiếu danh sách cặp Pod, kiểm tra điều kiện thăm dò rồi phân loại từ từng lần kết nối của S0. Khóa ghép gồm ứng dụng và mã quan hệ. Kết quả lưu riêng với runtimeS2=False. Phép kiểm tra CSV không thay thế bước đọc lại gói dữ liệu gốc.

## Kiểm tra từng cặp đo S2 mới

Chạy từ thư mục gốc sau khi đặt `PYTHONPATH=src`. Đầu vào gồm thư mục ca mới và thư mục chứa mỗi TAM tại `<ứng dụng>/tam.json`. Lệnh đọc `before.json` từ thư mục cha của ca, `after.json` trong ca và hai thư mục `full-matrix`, `change-aware`. Mỗi nhánh phải lưu `elapsed.json`, `<ứng dụng>.time.json` và toàn bộ đầu ra của lệnh `probe` cho từng ứng dụng.

```text
python -m scripts.audit_s2_pair out/case00 inputs
```

Bộ kiểm tra lập lại kế hoạch, dựng OAM từ mẫu đo, kiểm tra các bản sao nguồn và đích, rồi so sánh từng quan hệ theo ứng dụng. `omittedDrift` liệt kê sai lệch mà S2 không chọn. `disagreementOnTested` liệt kê kết quả khác nhau trên quan hệ đã chọn. `sameDirectionRecall` tính tỷ lệ sai lệch toàn ma trận được S2 phát hiện đúng chiều, để trống khi mẫu số bằng 0. Đây là đối chiếu RQ2, không dùng thay nhãn độc lập RQ1.

Kết quả có mã 3 do chưa thử toàn bộ TAM vẫn có thể chứa phép đo hợp lệ trong phạm vi đã chọn. Không dùng mã này để kết luận CI đạt. Thời gian tính riêng cho hai nhánh, gồm thời gian lập kế hoạch trong lệnh thăm dò, không cộng thời gian triển khai và khôi phục. Chỉ dùng với cấu hình TCP một lần thử đã chốt. Kiểm tra nền, khôi phục, thứ tự và nguồn gốc ca vẫn phải thực hiện ở cấp đợt đo. Không ghép kết quả này với 180 cặp S1 hoặc số ước tính từ phát lại.
