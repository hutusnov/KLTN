# S2 quy mô vừa – Nhật ký vòng 1 trên EC2

## Kết quả đủ 18 cặp vòng 1 ngày 18/12

Hai chiến lược ghi nhận cùng 12 ca thiếu quyền, bốn ca thừa quyền và hai ca đối chứng không có cảnh báo. S2 dùng 432 lần thử chính so với 8.514 lần của toàn ma trận, giảm 94,93%. Chỉ tính ca extra-peer bị ngắt ở lượt đo lại đầy đủ. Không gộp thời gian của các đợt.

| Chỉ số | Cặp | Toàn ma trận → S2 | Trung vị giảm thời gian toàn nhánh | Đối chứng |
|---|---:|---:|---:|---|
| 0–5 | 6 | 2.838 → 180 | 80,20% | Không có |
| [6–9](s2-medium-06-09.json) | 4 | 1.892 → 60 | 93,85% | Không có |
| [10–13](s2-medium-10-13.json) | 4 | 1.892 → 96 | 89,19% | TeaStore |
| [14–17](s2-medium-14-17.json) | 4 | 1.892 → 96 | 89,15% | Online Boutique |

Hai đợt cuối sử dụng cùng phiên bản mã và cấu hình ứng dụng, ba lượt nền mỗi đợt đều khớp 48/48. Đợt đầu trong hai đợt này bị gián đoạn theo dõi từ máy cá nhân. Lệnh trên cụm tiếp tục chạy với mã lệnh cũ. Đã kiểm tra lại dữ liệu và xác nhận máy dừng sau từng đợt. Cả vòng chỉ có một lượt mỗi ca ở quy mô vừa, chưa đủ để đánh giá biến thiên giữa các vòng.

### Thời gian thăm dò và hai ca đối chứng

[Bảng từng ca](s2-medium-stages.csv) ghi thời gian bằng giây. Cột `branchSeconds` đo toàn nhánh. Cột `windowSeconds` chỉ đo khoảng thăm dò của ứng dụng có thay đổi. Hai ứng dụng có thể chạy song song nên không cộng hai khoảng này. Trong mỗi ca, toàn ma trận thực hiện 356 lần thử chính cho TeaStore và 117 cho Online Boutique. S2 chỉ thử 42 lần ở TeaStore hoặc 6 lần ở Online Boutique tùy ứng dụng thay đổi.

Ví dụ, khi xóa quy tắc ở TeaStore (ca 0), khoảng thăm dò S2 dài 136,2 giây. Trong đó, các lần thử chính chiếm 51,0 giây và các bước kiểm tra trước, sau mỗi lần thử chiếm 71,3 giây. Phần còn lại nằm ngoài các khoảng con được ghi nhận. Vì vậy, giảm số lần thử chính không đồng nghĩa với giảm cùng tỷ lệ thời gian toàn nhánh.

Hai ca đối chứng thay đổi cách viết chính sách nhưng giữ nguyên kết nối kỳ vọng. Cả hai chiến lược đều không báo sai lệch. Các ca này vẫn có chi phí kiểm thử, khác với các bước kiểm tra trước và sau từng lần thử (`controlsSeconds`).

| Ca đối chứng | Thăm dò toàn ma trận trên ứng dụng (giây) | Thăm dò S2 (giây) | Trong đó, thử chính S2 (giây) | Kiểm tra trước và sau (giây) |
|---|---:|---:|---:|---:|
| 10 · TeaStore | 756,0 | 98,2 | 15,6 | 73,6 |
| 17 · Online Boutique | 267,6 | 22,6 | 4,3 | 10,2 |

Tái lập từ bốn thư mục gốc theo thứ tự đợt. Thư mục đầu cần có đủ bằng chứng khôi phục và dấu mốc lượt bị gián đoạn.

```sh
python -m scripts.s2_medium_stages recovered/out m06/out m10/out m14/out stages-new.csv
```

### Đối chiếu 18 ca giữa hai quy mô ở vòng 1

Mỗi ca giữ nguyên thứ tự hai chiến lược. Trong cấu hình sau thay đổi, 14 Deployment tăng gấp ba số bản sao, các trường khác giữ nguyên. Với từng chiến lược, tập sai lệch trùng nhau giữa hai quy mô ở cả 18 ca.

| Ứng dụng | Số ca | Thời gian S2 tăng (giây) | Mức tiết kiệm tăng (điểm phần trăm) |
|---|---:|---:|---:|
| TeaStore | 9 | 92,52–136,51 | 3,71–6,08 |
| Online Boutique | 9 | 12,77–21,25 | 10,89–11,67 |

Bảng ghi khoảng nhỏ nhất đến lớn nhất của chênh lệch từng ca (vừa trừ nhỏ). Mức tiết kiệm tính bằng 100 × (1 − thời gian S2 / thời gian toàn ma trận) trong cùng ca và quy mô. Khi xóa một quy tắc ở TeaStore, S2 tăng từ 47,17 lên 177,58 giây. Toàn ma trận tăng từ 197,21 lên 897,94 giây nên tỷ lệ tiết kiệm tăng từ 76,08% lên 80,22%. Hai quy mô dùng hai loại máy khác nhau và mỗi ca mới có một lượt ở quy mô vừa. Chưa thể quy toàn bộ chênh lệch cho số bản sao.

[Xem từng ca](s2-matched-r1.csv). Để tái lập, truyền thư mục vòng nhỏ, tiếp theo là bốn thư mục quy mô vừa theo thứ tự trong bảng đầu và một tên tệp mới.

```sh
python -m scripts.s2_matched_round small/out recovered/out m06/out m10/out m14/out matched-new.csv
```

### Tái lập hai đợt cuối

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.extract_s2 NetPolGuard-S2-medium-R1-10-13.zip docs/experiments/s2-medium-10-13.sha256 replay10
python -m scripts.summarize_s2 medium replay10/summary.json replay10/out
python -m scripts.extract_s2 NetPolGuard-S2-medium-R1-14-17.zip docs/experiments/s2-medium-14-17.sha256 replay14
python -m scripts.summarize_s2 medium replay14/summary.json replay14/out
~~~

Bắt đầu ngày 17/12/2026 (UTC+7), dùng lại máy m7i-flex.2xlarge và cụm kind một nút của thí nghiệm [S1](ec2-180/README.md). Mã chạy `6029999eca6669a81ca7b1d0ac4cebdcf16f0036`, mã SHA-256 của schedule.json trên cụm và bản cục bộ cùng là `d1d5cf238343eb75f399e63fbbce1a300efa5d2780c27991c9c1b74c2dcf7167`. Tách dữ liệu khỏi 180 cặp S1 và 90 cặp S2 nhỏ.

## Điều kiện và giới hạn thời gian

Hai không gian tên có 35 và 33 Pod sẵn sàng trước khi đo, gồm 32 Pod TeaStore, 30 Pod Online Boutique và ba Pod hỗ trợ mỗi bên. Lượt nền đầu tiên mất 897,174 giây. Khi đọc lại bằng chứng, 21 quan hệ TeaStore khớp qua 356 lần thử, 27 quan hệ Online Boutique khớp qua 117 lần thử. Đây là kiểm tra nền, chưa phải kết quả so sánh S2.

Lệnh gốc yêu cầu 18 cặp. Sau lượt nền đầu tiên và trước khi thử bất kỳ thay đổi nào, nhóm giới hạn đợt này ở mười cặp đầu theo lịch để dành thời gian khôi phục trong giới hạn tám giờ. Mỗi cặp có một lần kiểm tra toàn ma trận, một lần chạy S2 và một lần kiểm tra toàn ma trận sau khôi phục. Với 18 cặp, riêng 36 lần toàn ma trận và ba lượt nền đã cần khoảng 9,72 giờ nếu mỗi lượt kéo dài như lần đầu.

## Đợt tiếp theo ngày 18/12, chỉ số 6–9

Đợt này hoàn thành bốn cặp từ 04:26 đến 07:20 giờ Việt Nam trên một máy m7i-flex.2xlarge. Máy đã dừng. Nhóm khôi phục chính sách app-adservice và dọn 32 Pod thăm dò đã xác minh trước khi chạy. Lệnh đo giữ nguyên mã nguồn của đợt đầu, sử dụng `--round 1 --offset 6 --count 4`. Gói đầu vào gồm 18 tệp đã được lưu riêng ngay trong lần kiểm tra nền đầu tiên. Ba lượt nền có đủ 48 quan hệ khớp và 473 lần thử mỗi lượt. Sau từng ca, toàn bộ 48 quan hệ lại khớp.

| Ca | Toàn ma trận (giây) | S2 (giây) | Lần thử chính | Kết quả chung |
|---|---:|---:|---:|---|
| Online Boutique, thêm nguồn | 877,83 | 46,50 | 473 → 6 | r017 thừa quyền |
| Online Boutique, sai bộ chọn nguồn | 880,72 | 53,92 | 473 → 6 | r008 thiếu quyền |
| Online Boutique, sai giao thức | 876,81 | 54,13 | 473 → 6 | r008 thiếu quyền |
| TeaStore, sai cổng | 922,97 | 183,68 | 473 → 42 | r010 thiếu quyền |

[Số liệu bốn cặp](s2-medium-06-09.json) cho thấy số lần thử chính giảm từ 1.892 xuống 60 (96,83%). Trung vị mức giảm thời gian toàn nhánh là 93,85%. Ba trong bốn ca thuộc Online Boutique. Dung lượng bộ nhớ nút lần này là 32.309.380 KiB, đợt đầu là 32.309.368 KiB. Giữ riêng kết quả thời gian của hai đợt. Cả mười cặp đều là ca lỗi, không đủ căn cứ để ước lượng tỷ lệ cảnh báo nhầm. Ca extra-peer chạy lại trọn vẹn, chỉ tính một lần.

Gói NetPolGuard-S2-medium-R1-06-09.zip có SHA-256 `3ef19520b5af32fecfbce39c7387e65d7fa818ddcc7ffa88523e66644badca9d`. Để kiểm tra lại, đặt tệp tại thư mục gốc và dùng đường dẫn đầu ra mới.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.extract_s2 NetPolGuard-S2-medium-R1-06-09.zip docs/experiments/s2-medium-06-09.sha256 replay06
python -m scripts.summarize_s2 medium replay06/summary.json replay06/out
```

## Đợt đầu, chỉ số 0–5 và ca bị ngắt

Nhật ký lần khởi động trước ghi netpolguard-stop.timer hoạt động lúc 16:52:43 UTC ngày 17/12 và netpolguard-stop.service hoàn tất lúc 20:52:43 UTC, đúng bốn giờ theo [cấu hình](s2-medium-timer.json). Đợt khôi phục chỉ đọc dữ liệu, không chạy thêm ca. Máy đã dừng sau 136 giây tính từ lúc yêu cầu mở lại.

Ba lượt nền khớp toàn bộ 48 quan hệ trong 897,174 giây, 856,800 giây và 857,849 giây. Đã tải về sáu cặp có kết quả xác minh và ba lượt nền. [Kiểm tra lại](s2-medium-fragments.json) cho 42 mã lượt đo khác nhau, gồm 6 bản ghi nền và 36 bản ghi của hai chiến lược cùng bước khôi phục trên hai ứng dụng. Sáu cặp có cùng sai lệch ở cả hai chiến lược, gồm năm thiếu quyền và một thừa quyền. Mỗi lần khôi phục đã xuất đều khớp 48/48 quan hệ. Các ca TeaStore tập trung vào cùng một quan hệ. Không suy rộng ra toàn bộ vòng.

| Ca | Toàn ma trận (giây) | S2 (giây) | Lần thử chính | Giảm thời gian toàn nhánh |
|---|---:|---:|---:|---:|
| teastore/missing-rule | 897,94 | 177,58 | 473 → 42 | 80,22% |
| online-boutique/target-mismatch | 859,56 | 53,04 | 473 → 6 | 93,83% |
| teastore/target-mismatch | 895,58 | 180,66 | 473 → 42 | 79,83% |
| teastore/protocol-mismatch | 901,77 | 178,74 | 473 → 42 | 80,18% |
| teastore/missing-app-policy | 899,71 | 179,84 | 473 → 42 | 80,01% |
| online-boutique/extra-open-rule | 860,46 | 45,88 | 473 → 6 | 94,67% |

Đã khôi phục block.json, cấu hình cụm, đầu vào, operations.jsonl và dữ liệu dở dang. Đã đối chiếu mã băm của chín gói cũ với bản trên máy. Sáu cặp đầu đạt kiểm tra dữ liệu, tổng số lần thử chính giảm từ 2.838 còn 180 (93,66%), trung vị giảm thời gian toàn nhánh 80,20%. Chưa có ca đối chứng trong sáu cặp, chưa đủ một vòng và chưa có hai lượt đọc nhãn độc lập. Kết quả chỉ mô tả sáu cặp này.

**Tình trạng trước khi khôi phục**. Cần xử lý ca 07 (chỉ số 6, online-boutique/extra-peer). Máy dừng trong lượt toàn ma trận sau khi S2 đã chạy. Tệp chụp sau khởi động khớp chính sách lỗi app-adservice, chưa trở về nền. Trong TeaStore còn 32 Pod mang tiền tố npg-bc4f6d446f1e-. Phải xác minh quyền sở hữu Pod, khôi phục chính sách chuẩn, dọn riêng Pod của lượt bị ngắt và kiểm tra lại nền trước khi đo. Tại thời điểm đó còn 84 vị trí, gồm ca này. Không dùng kết quả lẻ của S2 để ghép với một lần đo khác.

### Tái lập sau khôi phục

Gói cục bộ NetPolGuard-S2-medium-recovered06.zip có SHA-256 `e3b078266f90eca061e924fdb872a6f5402ace2eae798461fd8ae06bc2c4d2e1`. Dữ liệu thô nằm ngoài Git.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.extract_s2 NetPolGuard-S2-medium-recovered06.zip docs/experiments/s2-medium-recovered.sha256 recovered
python -m scripts.summarize_s2 medium summary.json recovered/out --recovered-medium-r1 recovered/out
```

Với đợt mới, từ thư mục chứa out, khi baseline0 xuất hiện, chạy `python -m scripts.s2_context context.tar.xz` bằng mã có công cụ này hoặc gọi trực tiếp tệp s2_context.py. Sao chép gói và kiểm tra SHA-256 ngay. Gói chỉ chứa 18 tệp cố định. Lưu operations.jsonl và run.log riêng lúc kết thúc. Công cụ đã thử trên dữ liệu lưu cả hai quy mô, chưa tích hợp vào lệnh chạy từ xa.

### Tái lập sáu cặp từ bản lưu cục bộ

Gói NetPolGuard-S2-medium-R1-partial06.zip có SHA-256 `a79bc6a23fa74cb5625d81ea631fdaee76219a01a0bce0276ba82d845cf0f3e9`. Đặt gói ở thư mục gốc mã nguồn, dùng thư mục đích mới.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.extract_s2 NetPolGuard-S2-medium-R1-partial06.zip docs/experiments/s2-medium-partial06.sha256 review-medium
python -m scripts.replay_medium_fragments review-medium/out
```

## Điểm dừng dự kiến chưa đạt

Quy trình sau không áp dụng cho sáu cặp đã tải.


Chương trình chạy cũ tạo thư mục từng ca trước khi thay đổi chính sách. Nhóm tạo trước thư mục `out/case10` với một tệp đánh dấu `budget-stop` chứa thời điểm UTC tính bằng giây Unix. Khi đến đây, thao tác tạo thư mục phải dừng với FileExistsError trước khi áp dụng thay đổi thứ 11. Giữ nguyên lỗi trong run.log và trạng thái lệnh từ xa. Không ghi complete.json cho đợt thiếu ca.

Chỉ dùng tùy chọn sau khi có nhật ký dừng đúng điểm, dữ liệu gốc của ba lượt nền và đủ bằng chứng từng cặp trước đó. Thư mục out và run.log nằm cạnh nhau trong thư mục đã giải nén.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.summarize_s2 medium summary.json out --bounded out
```

Bộ tổng hợp kiểm tra lại lịch, cấu hình, kết quả thăm dò và khôi phục. Nếu dừng sớm vì nguyên nhân khác, không dùng dấu mốc này để hợp thức hóa dữ liệu. Chỉ tính các vị trí đã xác minh. Khi chạy tiếp phải dùng phần lịch còn thiếu và kiểm tra nền lại.

## Ước lượng trước đợt tiếp theo

Kiểm tra nhật ký lần khởi động trước và thời hạn thực tế ngay khi máy sẵn sàng. Chỉ thực hiện sau khi được phép mở lại lab.

```sh
journalctl -b -1 -u netpolguard-stop.service -u netpolguard-stop.timer --no-pager
systemctl list-timers --all netpolguard-stop.timer
systemctl cat netpolguard-stop.timer netpolguard-stop.service
cat /run/systemd/shutdown/scheduled
```

Dùng thời gian còn lại đến hạn sớm nhất trong các bộ hẹn giờ và giới hạn của đợt. Ví dụ, nếu còn 13.800 giây và 12 ca trong vòng, chạy trên dữ liệu đã giải nén ở trên.

```powershell
python -m scripts.s2_medium_budget review-medium/out --seconds-left 13800 --remaining 12
```

Ước lượng ba lượt nền cần 2.961 giây, mỗi cặp cần 2.141 giây kể cả đo lại sau khôi phục. Hai giá trị lấy từ mức lớn nhất quan sát được, cộng 10% rồi làm tròn lên. Dành thêm 900 giây cho xuất dữ liệu và dừng máy. Các khoảng dự phòng là lựa chọn vận hành, chưa bảo đảm thời gian thực tế. Ví dụ trên cho phép lập lịch **bốn cặp**. Truyền số này vào `--count` ngay từ đầu, dùng `--offset` theo ca chưa hoàn thành đầu tiên sau đối chiếu. Nếu kết quả bằng 0, không bắt đầu đợt đo. Lưu cấu hình chung ngay khi qua kiểm tra đầu vào và xuất riêng từng cặp để hạn chế mất dữ liệu.

## Đối chiếu sáu ca cùng vị trí ở vòng 1

Cả sáu ca giữ nguyên thứ tự chiến lược, TAM, tham số thăm dò và tập sai lệch ở hai quy mô. Trong các tệp cấu hình sau thay đổi, 14 Deployment tăng gấp ba số bản sao, các trường khác giữ nguyên. Bảng ghi thời gian toàn nhánh bằng giây.

| Ca | Nhỏ, toàn bộ | Nhỏ, S2 | Vừa, toàn bộ | Vừa, S2 |
|---|---:|---:|---:|---:|
| teastore/missing-rule | 197,21 | 47,17 | 897,94 | 177,58 |
| online-boutique/target-mismatch | 191,22 | 32,76 | 859,56 | 53,04 |
| teastore/target-mismatch | 194,24 | 47,16 | 895,58 | 180,66 |
| teastore/protocol-mismatch | 192,58 | 45,85 | 901,77 | 178,74 |
| teastore/missing-app-policy | 197,75 | 46,87 | 899,71 | 179,84 |
| online-boutique/extra-open-rule | 198,10 | 33,11 | 860,46 | 45,88 |

Ở cả sáu ca, S2 mất nhiều giây hơn khi tăng quy mô, nhưng thời gian toàn ma trận tăng nhanh hơn về tỷ lệ. Ví dụ, khi xóa quy tắc ở TeaStore, S2 tăng từ 47,17 lên 177,58 giây trong khi mức giảm so với toàn ma trận tăng từ 76,08% lên 80,22%. Hai quy mô dùng hai loại máy khác nhau và mỗi ca chỉ có một lượt ở quy mô vừa. Chưa thể quy toàn bộ chênh lệch cho số bản sao.

Để tái lập, thêm `--small review-small/out` vào lệnh phát lại sáu cặp. Thư mục review-small/out là dữ liệu [vòng nhỏ thứ nhất](s2-small-r1/README.md) đã giải nén. Trường matchedSmall chỉ dùng để đối chiếu mô tả.

## Đối chiếu trước khôi phục

Chính sách app-adservice trong bản chụp sau gián đoạn còn cho phép nguồn có nhãn npg-helper=npg-outsider vào TCP 9555. Bản nền chỉ cho phép nguồn có nhãn npg-application=online-boutique trong cùng không gian tên theo quy tắc này. Đối chiếu bản lưu từ gói đã khôi phục bằng lệnh sau.

```powershell
python -m scripts.check_medium_recovery recovered/out recovered/recovery18/online-boutique.json
```

Kết quả bản lưu là `mutant`. Danh sách Pod cũ chỉ có tên và trạng thái, nên `podOwnershipChecked` là false. Khi được phép mở lại lab, chụp mới bằng đúng ngữ cảnh của cụm, dùng tệp mới cho mỗi lần. Không đưa dữ liệu thô lên Git.

```bash
set -eC
kubectl --context kind-netpolguard-aws -n kltn-s4-online-boutique get networkpolicy -o json > policies-live.json
kubectl --context kind-netpolguard-aws -n kltn-s4-teastore get pods -o json > pods-live.json
python -m scripts.check_medium_recovery recovered/out policies-live.json --pods pods-live.json
```

Công cụ chỉ đọc dữ liệu. Nó kiểm tra mã lượt thăm dò, UID nguồn từ lần khôi phục liền trước, nhãn, nút, ảnh và lệnh chạy. Nếu UID nguồn đã đổi hoặc thông tin không khớp, dừng để kiểm tra lại. Không dùng tên hoặc tiền tố làm điều kiện duy nhất để xóa. Trước thao tác thật phải đối chiếu lại UID và resourceVersion. Chỉ tiếp tục đo sau khi xác minh toàn bộ chính sách nền và kiểm tra kết nối.

## Dự toán vòng 2–5 sau khi đối chiếu đủ vòng đầu

[Lịch dự kiến](s2-medium-schedule.json) giữ thứ tự của 72 cặp đã ấn định. Mỗi vòng có chín ca chạy toàn ma trận trước và chín ca chạy S2 trước. Mỗi đợt bắt đầu bằng ba lượt đo nền. Mỗi ca vẫn có cả hai chiến lược và một lượt đo sau khôi phục.

| Giới hạn mỗi đợt | Số cặp theo thứ tự trong mỗi vòng | Tổng số đợt | Giờ đo dự kiến |
|---|---|---:|---:|
| 4 giờ | 4, 4, 4, 4, 2 | 20 | 51,70 |
| 8 giờ | 9, 9 | 8 | 42,93 |

Thời gian mỗi ca tính từ khi kết thúc đo nền hoặc khôi phục trước đó đến khi kết thúc khôi phục của ca này, dùng đồng hồ đơn điệu trong cùng đợt. Dự toán dùng thời gian từng ca ở vòng đầu và trung vị thời gian ba lượt nền của bốn đợt. Mức chênh dự kiến 8,77 giờ đến từ 12 đợt đo nền bớt đi. Đây là ước lượng tổ chức thí nghiệm, không tính vào mức giảm thời gian của S2 trong RQ2. Chưa bao gồm khởi động, xuất dữ liệu hay sự cố.

Để kiểm tra giới hạn, lấy mức lớn nhất từng phần của vòng đầu, cộng thêm 10% và làm tròn lên theo giây, dành thêm 25 phút cho chuẩn bị và thu hồi. Chín cặp cần dự trù 24.116 giây, vượt hẹn giờ bốn tiếng. Trước khi đo phải xác nhận hạn dừng thực tế. Nếu đổi độ dài đợt, ghi rõ mốc đổi, vị trí ca trong đợt và so sánh từng vòng riêng vì trạng thái cụm có thể thay đổi theo thời gian chạy. Chưa chạy vòng 2–5.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.s2_medium_schedule recovered/out m06/out m10/out m14/out schedule-new.json
~~~

## Phân biệt chi phí của chiến lược và chi phí của thí nghiệm

[Bảng thời gian 10 đợt](s2-shared-costs.csv) tách 90 cặp quy mô nhỏ và 18 cặp quy mô vừa. Cột baselineSeconds là tổng ba lần kiểm tra toàn ma trận trước mỗi đợt. Hai cột fullSeconds và selectedSeconds là tổng thời gian từng nhánh của các cặp hợp lệ. Cột restoredSeconds chỉ tính các lần kiểm tra toàn ma trận sau khi trả chính sách về cấu hình nền. Hai ứng dụng chạy song song nên mỗi giai đoạn dùng đồng hồ chung. Không cộng thời gian của từng ứng dụng.

Ví dụ vòng 1 quy mô nhỏ gồm 18 ca. Nhóm dành 584,504 giây kiểm tra nền, 3.456,509 giây chạy toàn ma trận, 697,576 giây chạy S2 và 3.441,767 giây kiểm tra sau khôi phục. Có hai cách đặt câu hỏi khác nhau.

- Nếu chỉ xét tổng thời gian của từng chiến lược, mức giảm là 79,82%. Trung vị của 18 tỷ lệ giảm theo cặp là 80,57%. Hai cách tổng hợp có trọng số khác nhau.
- Nếu giả định mỗi phương án đều phải chịu cùng 4.026,271 giây kiểm tra nền và kiểm tra sau khôi phục, mức giảm ước tính còn 36,87%, tính bằng 100 × (3.456,509 − 697,576) / (4.026,271 + 3.456,509). Đây là phép tính giả định. Trong thí nghiệm thực tế, hai nhánh dùng chung các lần kiểm tra này và chỉ thực hiện chúng một lần.

Các khoảng trên chưa bao gồm dựng cụm, triển khai, thao tác áp dụng hay khôi phục chính sách, thời gian gián đoạn và xuất bằng chứng. Chưa thể suy ra mức giảm thời gian của toàn bộ quy trình CI. Không gộp các đợt để tính trung vị quy mô vừa. Vòng 3 quy mô nhỏ tách thành hai đợt, mỗi đợt có ba lần kiểm tra nền riêng.

### Tái lập

Gói NetPolGuard-S2-Timing-108-1812.zip chứa các bản ghi cần dùng từ 10 đợt theo thứ tự trong bảng. SHA-256 là cb418684ee65382a3fc9e77b45a07cc0f7f42629a349772c0385b8dfe7e6a39e. Giữ gói này ngoài Git vì báo cáo có thông tin Pod. Chạy từ thư mục gốc của kho sau khi giải nén vào timing. Chương trình đối chiếu thứ tự và thời gian với từng cặp đã công bố, kiểm tra các khoảng không chồng lấn và yêu cầu đủ 48 quan hệ khớp trong cả 30 lượt nền và 108 lượt sau khôi phục.

~~~sh
python -m scripts.s2_shared_costs timing/b01 timing/b02 timing/b03 timing/b04 timing/b05 timing/b06 timing/b07 timing/b08 timing/b09 timing/b10 timing-new.csv
~~~

### Ảnh hưởng của thời gian kiểm tra chung

Mỗi vòng có 18 cặp. Ba cột thời gian ghi tổng số giây trong vòng. Cột giảm riêng so sánh tổng thời gian hai chiến lược. Cột giảm khi tính chung giả định mỗi chiến lược đều phải thực hiện đầy đủ các lần kiểm tra nền và sau khôi phục như trong vòng đó. Chạy `python -m scripts.s2_round_costs` để tạo lại các dòng từ bảng thời gian trên.

| Quy mô | Vòng | Số đợt | Toàn ma trận | S2 | Kiểm tra chung | Giảm riêng (%) | Giảm khi tính chung (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| small | 1 | 1 | 3456,509 | 697,576 | 4026,271 | 79,82 | 36,87 |
| small | 2 | 1 | 3455,121 | 695,596 | 4037,466 | 79,87 | 36,83 |
| small | 3 | 2 | 3480,620 | 699,386 | 4610,059 | 79,91 | 34,38 |
| small | 4 | 1 | 3510,75 | 711,482 | 4163,285 | 79,73 | 36,48 |
| small | 5 | 1 | 3466,502 | 703,604 | 4027,875 | 79,70 | 36,87 |
| medium | 1 | 4 | 15831,573 | 1946,415 | 26129,679 | 87,71 | 33,09 |

Vòng nhỏ thứ ba chia thành hai đợt nên phải kiểm tra nền hai lần, mỗi lần gồm ba lượt. Vòng vừa chia thành bốn đợt với tổng cộng 12 lượt kiểm tra nền. Vì số đợt khác nhau, chưa thể quy chênh lệch ở cột cuối cho số Pod. Các tỷ lệ này không bao gồm thời gian khởi động máy, triển khai ứng dụng và các khoảng chờ ngoài phép đo. Không dùng chúng để suy ra mức giảm chi phí hóa đơn AWS.

### Danh tính mạng giữa hai lượt đo

Nhóm đọc lại 648 tệp evidence.json của 108 cặp, gồm hai ứng dụng và ba giai đoạn toàn ma trận, S2 và sau khôi phục. Với mỗi UID Pod gốc và Pod đối chứng sentinel, nhóm so sánh tên nút, UID của Pod Cilium trên nút, mã điểm cuối và mã danh tính mạng. Trong từng lượt có đo, bản ghi trước và sau phải trùng nhau và phiên bản chính sách tại điểm cuối phải đạt phiên bản kho chính sách của nút. Pod thăm dò được tạo riêng ở mỗi lượt nên không yêu cầu chúng có cùng UID qua hai lượt.

| Quy mô | Cặp | Lượt điểm cuối so giữa toàn ma trận và S2 | Lượt điểm cuối so giữa toàn ma trận và sau khôi phục |
|---|---:|---:|---:|
| Nhỏ | 90 | 1.350 | 2.700 |
| Vừa | 18 | 612 | 1.224 |

Cả 1.962 lượt đối chiếu giữa hai chiến lược và 3.924 lượt đối chiếu sau khôi phục đều trùng khớp. Cột thứ ba chỉ tính ứng dụng được sửa. Trong 108 lượt còn lại của S2, ứng dụng không bị sửa có kế hoạch rỗng và không được đo. Cột cuối tính cả hai ứng dụng vì bước khôi phục chạy toàn ma trận. Một Pod có thể xuất hiện nhiều lần. Các con số này không phải số Pod riêng biệt hay số lần kết nối.

Kết quả giúp loại trừ chênh lệch danh tính quan sát được ở các mốc kiểm tra. Chưa thể loại trừ biến động giữa các mốc hoặc khác biệt tải máy. Đây là phân tích hồi cứu trên cùng 108 cặp. [Bảng từng cặp](s2-endpoint-identity.csv) dùng các đợt gốc theo thứ tự DIRS trong [tập lệnh](../../scripts/s2_endpoint_identity.py), mỗi thư mục có dạng s2-MÃ_ĐỢT/out/caseNN. Vòng nhỏ thứ ba chỉ lấy ca 00–11 ở đợt đầu và 12–17 ở đợt tiếp theo.

~~~sh
python -m scripts.s2_endpoint_identity /path/to/raw-parent endpoints-new.csv
python -m unittest discover -s tests -p "test_s2_endpoint_identity.py"
~~~

### Phần thời gian thăm dò tiết kiệm được đến từ đâu?

Trong cả 18 cặp ở vòng 1, chênh lệch lớn nhất trong khoảng thăm dò của ứng dụng có thay đổi đến từ các bước kiểm tra trước và sau từng lần thử. S2 chọn ít quan hệ hơn nên số lần phải thực hiện các bước này cũng giảm.

| Ứng dụng | Số cặp | Trung vị thời gian thăm dò tiết kiệm | Tỷ trọng trung vị của kiểm tra trước và sau | Khoảng tỷ trọng quan sát được |
|---|---:|---:|---:|---:|
| TeaStore | 9 | 640,84 giây | 84,47% | 84,24–84,65% |
| Online Boutique | 9 | 254,69 giây | 77,52% | 77,26–77,64% |

Với từng ca, lấy thời gian toàn ma trận trừ thời gian S2 cho từng thành phần. Chia chênh lệch của các bước kiểm tra trước và sau cho chênh lệch của cả khoảng thăm dò, sau đó lấy trung vị của chín tỷ lệ theo ứng dụng. Phần còn lại gồm thời gian thử chính và thời gian chưa quy vào hai thành phần trên.

Các tỷ lệ này mô tả cơ cấu thời gian tiết kiệm trong ứng dụng có thay đổi. Không dùng chúng làm mức giảm thời gian của toàn bộ CI hoặc cộng thời gian hai ứng dụng chạy song song. Cả hai chiến lược đều giữ các bước kiểm tra trước và sau. Thí nghiệm chưa đánh giá tác động của việc bỏ các bước này.

Chạy `python -m scripts.s2_window_savings` từ thư mục gốc để tính lại [kết quả từng cặp](s2-window-savings.json) từ [bảng thời gian](s2-medium-stages.csv). Số thứ tự đợt đo được giữ riêng cho từng cặp.

### Kiểm tra trước vòng 2–5

[Lịch 72 cặp](s2-medium-remaining.csv) là kế hoạch, chưa có kết quả đo. Trong mỗi vòng, chỉ số bắt đầu từ 0. Cột first và second giữ thứ tự hai nhánh. Cột offset4h và offset8h là vị trí bắt đầu của đợt theo từng phương án. Chọn một cách chia, không chạy cả hai. Sau gián đoạn phải đối chiếu những cặp đã có đủ bằng chứng trước khi dùng lại lịch.

Bản rời `s2-src-6029999e.tar.gz` thiếu `scripts/replay_s2_ec2.py`. Hai gói `source.tar.gz` lưu cùng vòng 1 quy mô nhỏ và vừa **đều có tệp này** và cùng SHA-256 `c46342c4fdfe53c739e46f43726d0e6d3ef698717bbe8760d31a846498c90701`. Đã chạy kiểm tra gói gốc quy mô vừa và gói dựng từ Git. Cả hai cho cùng tệp lịch 72 cặp. Gói dựng lại giữ đủ 64 tệp mã và dữ liệu của gói gốc sau khi chuẩn hóa xuống dòng, bỏ năm tệp desktop.ini. [Bảng băm](s2-source-lock.json) sử dụng kết thúc dòng LF. Cần lịch sử Git chứa commit này nếu muốn dựng lại gói.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.preflight_s2_medium NetPolGuard-S2-6029999e.tar.gz remaining.csv --build
```

Bỏ `--build` để kiểm tra gói có sẵn, dùng tên CSV mới. Lệnh kiểm tra từng tệp trước khi nạp, thử mở trợ giúp của lệnh chạy đợt và lệnh thăm dò rồi dựng lịch trong thư mục tạm. Lịch 90 vị trí trùng với bốn bản lưu vòng 1, gồm một bản dự kiến và ba bản xuất theo đợt. Cả hai cách chia bao phủ đúng 72 vị trí còn lại. Gói dùng để kiểm tra ngoại tuyến, không chứa lịch sử Git hay môi trường Kubernetes. Khi chạy thật cần dùng đúng bản Git ở đầu mục vì chương trình đo ghi lại HEAD.

Theo [ước lượng từ vòng 1](s2-medium-schedule.json), 20 đợt ngắn cần khoảng 51,70 giờ đo, tám đợt dài cần 42,93 giờ do giảm số lần kiểm tra nền. Chênh lệch 8,77 giờ là dự báo chi phí tổ chức thí nghiệm, không tính vào mức giảm thời gian của S2. Không gộp các lượt đo khi thay phiên bản, cách bấm giờ hoặc cấu hình.

### Đối chiếu các vị trí đã hoàn thành

[Đối chiếu bốn gói bằng chứng](s2-medium-completion.json) xác nhận lần lượt 6, 4, 4 và 4 cặp. Ở đợt đầu, máy dừng trong lúc đo toàn ma trận của ca Online Boutique extra-peer (chỉ số 6). Không ghép kết quả S2 trước gián đoạn với lần chạy sau. Cặp ở chỉ số 6 lấy trọn từ đợt thứ hai.

Tổng số 132 mã lượt chạy riêng biệt gồm 24 lượt kiểm tra nền (4 đợt × 3 lượt × 2 ứng dụng) và 108 lượt trong các cặp (18 cặp × 3 bước × 2 ứng dụng). Ba bước gồm hai chiến lược và kiểm tra sau khôi phục. Mỗi mã ứng với một lượt đo của một ứng dụng. Đơn vị phân tích vẫn là 18 cặp.

Kubernetes ghi nhận dung lượng bộ nhớ của nút lần lượt là 32.309.368, 32.309.380, 32.309.364 và 32.309.380 KiB. Giữ nguyên thông số từng đợt và kiểm tra riêng, không gộp thời gian. Công cụ từ chối nếu trùng mã lượt chạy hoặc trùng vị trí trong cùng vòng. Sau khi giải nén và xác minh từng gói bằng `scripts.extract_s2`, chạy lệnh sau với tên đầu ra mới.

```powershell
python -m scripts.audit_s2_completion completion.json recovered/out m06/out m10/out m14/out --recovered recovered/out
```
