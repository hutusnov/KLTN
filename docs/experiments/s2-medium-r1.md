# S2 quy mô vừa – Nhật ký vòng 1 trên EC2

Bắt đầu ngày 17/12/2026 (UTC+7), dùng lại máy m7i-flex.2xlarge và cụm kind một nút của thí nghiệm [S1](ec2-180/README.md). Mã chạy `6029999eca6669a81ca7b1d0ac4cebdcf16f0036`, mã SHA-256 của schedule.json trên cụm và bản cục bộ cùng là `d1d5cf238343eb75f399e63fbbce1a300efa5d2780c27991c9c1b74c2dcf7167`. Tách dữ liệu khỏi 180 cặp S1 và 90 cặp S2 nhỏ.

## Điều kiện và giới hạn thời gian

Hai không gian tên có 35 và 33 Pod sẵn sàng trước khi đo, gồm 32 Pod TeaStore, 30 Pod Online Boutique và ba Pod hỗ trợ mỗi bên. Lượt nền đầu tiên mất 897,174 giây. Khi đọc lại bằng chứng, 21 quan hệ TeaStore khớp qua 356 lần thử, 27 quan hệ Online Boutique khớp qua 117 lần thử. Đây là kiểm tra nền, chưa phải kết quả so sánh S2.

Lệnh gốc yêu cầu 18 cặp. Sau lượt nền đầu tiên và trước khi thử bất kỳ thay đổi nào, nhóm giới hạn đợt này ở mười cặp đầu theo lịch để dành thời gian khôi phục trong giới hạn tám giờ. Mỗi cặp có một lần kiểm tra toàn ma trận, một lần chạy S2 và một lần kiểm tra toàn ma trận sau khôi phục. Với 18 cặp, riêng 36 lần toàn ma trận và ba lượt nền đã cần khoảng 9,72 giờ nếu mỗi lượt kéo dài như lần đầu.

## Kết quả tạm thời ngày 18/12

Máy đã tắt sau khoảng bốn giờ. EC2 ghi Client.InstanceInitiatedShutdown. [Cấu hình khởi tạo của máy](s2-medium-timer.json) bật netpolguard-stop.timer với OnBootSec=4h ở dòng 22 và lệnh tắt ở dòng 16. Thời điểm dừng phù hợp với bộ hẹn giờ này. Cần nhật ký systemd để xác nhận nguyên nhân. Lịch tắt dự phòng lúc 07:36 chưa tới hạn. Lần xác nhận này chưa có dấu hiệu cho thấy máy đã tới điểm dừng trước ca thứ 11.

Ba lượt nền khớp toàn bộ 48 quan hệ trong 897,174 giây, 856,800 giây và 857,849 giây. Đã tải về sáu cặp có kết quả xác minh và ba lượt nền. [Kiểm tra lại](s2-medium-fragments.json) cho 42 mã lượt đo khác nhau, gồm 6 bản ghi nền và 36 bản ghi của hai chiến lược cùng bước khôi phục trên hai ứng dụng. Sáu cặp có cùng sai lệch ở cả hai chiến lược, gồm năm thiếu quyền và một thừa quyền. Mỗi lần khôi phục đã xuất đều khớp 48/48 quan hệ. Các ca TeaStore tập trung vào cùng một quan hệ. Không suy rộng ra toàn bộ vòng.

| Ca | Toàn ma trận (giây) | S2 (giây) | Lần thử chính | Giảm thời gian toàn nhánh |
|---|---:|---:|---:|---:|
| teastore/missing-rule | 897,94 | 177,58 | 473 → 42 | 80,22% |
| online-boutique/target-mismatch | 859,56 | 53,04 | 473 → 6 | 93,83% |
| teastore/target-mismatch | 895,58 | 180,66 | 473 → 42 | 79,83% |
| teastore/protocol-mismatch | 901,77 | 178,74 | 473 → 42 | 80,18% |
| teastore/missing-app-policy | 899,71 | 179,84 | 473 → 42 | 80,01% |
| online-boutique/extra-open-rule | 860,46 | 45,88 | 473 → 6 | 94,67% |

Chưa có block.json, thông tin môi trường đầy đủ, operations.jsonl và nhật ký kết thúc trong gói đã tải. Chưa xác minh trạng thái chính sách khi máy tắt. Sáu cặp này chưa được đưa vào tổng hợp chính thức. Còn 84 vị trí chưa có dữ liệu tải về. Khi được phép mở lại máy, cần lấy thư mục gốc trước khi thay đổi cụm, kiểm tra ca tiếp theo, đối chiếu chính sách nền và kiểm tra nhật ký bộ hẹn giờ. Không chạy lại ca đã đủ bằng chứng.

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
