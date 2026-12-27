# Kế hoạch P0 đến hết 29/12/2026

## Kết quả ngày 27/12

Đã hoàn tất [12 cặp theo lịch rút gọn](large-progress.md), gồm hai cặp ban đầu và mười cặp bổ sung. Sáu đợt A–F dùng tổng cộng 35 giờ 23 phút 18 giây trong hạn mức 40 giờ, tính riêng với hai cặp đầu. Máy đã dừng. Các mục bên dưới lưu lại quá trình điều chỉnh kế hoạch.

Để đối chiếu ngoại tuyến, đặt bảy ZIP có tên và mã SHA-256 trong [danh mục](large-archives.json) cùng một thư mục. Từ thư mục gốc kho mã, chạy `python -m scripts.replay_large_archives "D:/STUDY/KLTN"` nếu các ZIP nằm ở đường dẫn này. Chương trình giải nén vào thư mục tạm, kiểm tra từng khối, ghép theo ca, vòng và thứ tự chạy, rồi so sánh với large-progress.json. Giữ nguyên bảy ZIP để tái lập.

## Quyết định về quy mô lớn

Đề cương, trang 3, 7 và 9, nêu ba mức quy mô và yêu cầu lặp phép đo trên cùng cấu hình. Lịch 90 cặp là thiết kế thực nghiệm của nhóm. Đề xuất dùng 12 cặp để khảo sát tác động của tăng bản sao ở quy mô lớn, giữ nguyên 90 cặp mỗi mức nhỏ và vừa. Cần trình bày với giảng viên vì đây là điều chỉnh sau khi đã xem hai kết quả đầu. Nếu phải giữ 90 cặp, báo cáo phần còn thiếu và không thay mẫu số.

Giữ hai ca thiếu quyền đã chạy. Mỗi ứng dụng bổ sung ca bỏ chính sách bảo vệ đích (missing-app-policy, kỳ vọng thiếu quyền trong cấu hình này) và ca thay đổi bộ chọn tương đương (equivalent-peer, kỳ vọng giữ nguyên). Mỗi ca chạy hai lần, một lần toàn ma trận trước, một lần S2 trước. Tổng cộng 2 ứng dụng × 3 ca × 2 thứ tự = 12 cặp, gồm 8 cặp thiếu quyền và 4 đối chứng. Một lần theo mỗi thứ tự chỉ đủ so sánh mô tả. Không ước lượng tác động thứ tự độc lập với thời điểm chạy.

Chọn các đoạn liên tiếp trong lịch đã khóa theo khả năng chạy cả hai ứng dụng trong một đợt. Không chọn theo thời gian hay mức tiết kiệm quan sát được. Hai lỗi thiếu quyền khác loại giữa hai ứng dụng nên không quy chênh lệch riêng cho ứng dụng. Báo cáo từng lần cùng khoảng nhỏ nhất và lớn nhất. Khi so sánh ba mức chỉ dùng đúng 12 vị trí tương ứng ở mức nhỏ và vừa và chỉ rõ khác biệt phần cứng. Giữ riêng kết quả toàn chuỗi 90 cặp.

## Lịch dự kiến theo giờ Việt Nam

| Đợt | Cửa sổ | Vòng | Chỉ số từ 0 | Nội dung theo thứ tự |
|---|---|---:|---|---|
| Đã đo | 25/12 | 1 | 0–1 | TeaStore thiếu quy tắc, Boutique sai đối tượng áp dụng |
| A | 26/12, 07–15 giờ | 2 | 15–16 | Bỏ chính sách ở Boutique rồi TeaStore |
| B | 26/12, 16–24 giờ | 2 | 7–8 | Đối chứng Boutique rồi TeaStore |
| C | 27/12, 07–15 giờ | 2 | 9–10 | Hai ca thiếu quyền, đảo thứ tự chiến lược |
| D | 27/12, 16–24 giờ | 3 | 4–5 | Đối chứng TeaStore, bỏ chính sách ở Boutique |
| E | 28/12, 07–15 giờ | 5 | 10–11 | Bỏ chính sách ở TeaStore, đối chứng Boutique |
| Dự phòng | 28/12 chiều | | | Kiểm tra lại dữ liệu, xử lý gián đoạn trong phạm vi được phép |
| Chốt | 29/12 | | | Tính lại số liệu, chốt chương 5, kết luận, phụ lục, PDF và demo |

Đã được phép chạy tối đa năm đợt. Đợt A được đưa lên sớm từ 23 giờ 06 ngày 25/12 để có thêm thời gian dự phòng. Các cửa sổ trên là kế hoạch ban đầu, chưa phải thời gian đo thực tế. Cần xác nhận quyền sử dụng EC2 và phiên đăng nhập. Nếu trễ, ưu tiên A và B để có đủ ba nhóm trước, sau đó C, D và E. Không bỏ qua bước khôi phục để đạt số lượng. Đợt đầu mất khoảng 5 giờ 44 phút, dự trù 6–7 giờ/đợt kể cả thời gian thu dữ liệu, tối đa 8 giờ mỗi đợt. Một máy cho năm đợt mới dự kiến 30–35 giờ, trần 40 giờ. Không tự động cấp thêm máy.

## Cách chạy và nghiệm thu

Giữ phiên bản thử nghiệm 11b57f06c84e07374e7cbbfd5631f42f70f0f9f6, một nút 16 vCPU và 64 GiB, Kubernetes 1.33.0, Cilium 1.18.3, 230 chỗ Pod. Kiểm tra đầy đủ theo [đợt đầu](large25-progress.md). Mỗi đợt dùng thư mục mới, ba lượt nền, hai chiến lược và toàn ma trận sau khi khôi phục từng ca. Lệnh mẫu cho A trên máy lab sau khi kiểm tra kết nối mở và gỡ chính sách tạm, với thư mục out chưa tồn tại.

~~~bash
python -m scripts.run_s2_block large out --context kind-netpolguard-aws --kubeconfig "$KUBECONFIG" --round 2 --offset 15 --count 2 --execute-isolated-lab
~~~

Dùng phiên bản phân tích bbb63f12 trở lên để đọc kết quả đã tải. Lệnh sau giả định mỗi đợt có thư mục out đã giải nén. R1 chứa hai cặp đầu tiên và dấu dừng trước ca 02. Nếu một đợt sau dừng ở biên tương tự thì thêm --bounded cho thư mục đó. Không tính cặp dở dang.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.large_reduced reduced.json R1/out A/out B/out C/out D/out E/out --bounded R1/out
~~~

[Trạng thái ban đầu](large-reduced.json) ghi 2/12. Chỉ công nhận chuỗi rút gọn khi reducedComplete bằng true, missing rỗng, mỗi vị trí duy nhất và đủ 12 cặp. originalComplete vẫn bằng false. Không loại các ca S2 chậm hơn hoặc bỏ sót. Ghi rõ thay đổi thiết kế, phiên bản, tài nguyên và phạm vi kết luận trước khi nộp.

### So sánh theo cùng vị trí

Sau khi có đủ dữ liệu, chạy `python -m scripts.large_matched matched.json R1/out A/out B/out C/out D/out E/out`. Công cụ đối chiếu cả ứng dụng, ca, vòng, vị trí và thứ tự chiến lược trước khi tính lại từ thời gian gốc. Không ghép đợt có cấu hình khác. Các phép đo cùng tên ca trên phần cứng khác nhau chỉ dùng để mô tả.

### Tổng hợp theo lần khởi động

Đợt A bắt đầu sớm hơn lịch, khoảng 23 giờ 07 ngày 25/12. Các đợt kế tiếp chỉ khởi động khi đã kiểm tra gói dữ liệu và xác nhận máy dừng. Giữ nguyên thứ tự, vòng và vị trí ca. Mốc giờ trong bảng là dự kiến.

Kubernetes ghi nhận 64.771.448 KiB ở đợt đầu và 64.771.456 KiB ở A. Sau khi thấy chênh lệch 8 KiB, nhóm đặt giới hạn chênh tối đa 1 MiB cho bảng mô tả giữa các lần khởi động. Đây là điều kiện ghép số liệu của nhóm, chưa chứng minh hai môi trường có hiệu năng tương đương. Chương trình kiểm tra riêng từng đợt bằng collect, đối chiếu phiên bản mã, Kubernetes, kubelet, Cilium và mọi trường dung lượng còn lại. Nếu sai khác vượt giới hạn, trình bày riêng. Lưu dung lượng từng đợt và kiểm tra trùng mã lượt chạy giữa các đợt.

Từ thư mục gốc của mã nguồn, đặt PYTHONPATH gồm src và thư mục hiện hành. Chạy lệnh sau với các thư mục đã hoàn tất, theo thứ tự. Chọn tên tệp đầu ra mới mỗi lần.

```powershell
python -m scripts.large_matched ../matched-all25.json ../large25-r1/out ../reduced25-a/out ../reduced25-b/out ../reduced25-c/out ../reduced25-d/out ../reduced25-e/out
```


### Đính chính sau đợt A

Bản đầu ghi sai chiều của missing-app-policy. Chính sách npg-witness-access tiếp tục chọn Pod đích nên xóa chính sách cho phép của ứng dụng làm mất kết nối hợp lệ. Xem [đối chiếu RQ1](rq1-replay.md), r010 của TeaStore và r008 của Online Boutique. Giữ nguyên các vị trí đã chọn. Không suy rộng cho thừa quyền ở mức lớn.

Đợt A có hai lần kiểm tra nền không ổn định trước khi áp dụng đột biến. Hai lượt TeaStore trả mã 3, với thông báo Workloads changed during measurement. Hai Pod teastore-image có trạng thái OOMKilled. Lưu dữ liệu riêng trong NetPolGuard-Large25-A-excluded.zip và NetPolGuard-Large25-A-excluded2.zip. Sau đó chỉ tăng giới hạn bộ nhớ mỗi bản sao teastore-image từ 768 lên 1.536 MiB, giữ nguyên yêu cầu 256 MiB, đo lại mạng mở và ba lượt nền. Cấu hình mới áp dụng cho các đợt tiếp theo, khôi phục giới hạn gốc khi kết thúc. Không gộp thống kê thời gian giữa hai cấu hình.

Đã đo vị trí 15 vòng 2. Cả hai chiến lược xác định thiếu quyền tại r008. Thời gian tương ứng 2.328,41 và 80,40 giây. Vị trí 16 vòng 2 chưa được chạy trong giới hạn tám giờ. Chuỗi rút gọn còn thiếu ca này dù các đợt B–E chạy đủ. Xem thêm [đối chứng đầu vào thiếu](ledger-partial.md).

### Nhật ký đợt C

Dịch vụ bị khởi động lại lúc 14 giờ 05 ngày 26/12 trong lượt nền đầu, cùng thời điểm cập nhật hệ điều hành. Chưa chạy đột biến. Lần khởi động lại tự dừng vì phát hiện tệp cấu hình đã tồn tại. Sau khi kiểm tra mã lượt chạy, tên, không gian tên, Pod chủ quản và tên container, nhóm dọn 57 Pod thăm dò TeaStore và 22 Pod thăm dò Online Boutique. Gói NetPolGuard-Large25-C-interrupted.zip chứa nhật ký và danh sách. Giữ phép thử mạng mở đã hoàn tất, đo lại ba lượt nền và cả hai ca. Không tính thời gian gián đoạn vào thời gian kiểm thử. Đã khôi phục cấu hình và dừng máy lúc 19 giờ 19.

[Xem bảng từng cặp](large-progress.md) và [số liệu theo ba quy mô](large-progress.json). Để tính lại dữ liệu JSON, dùng lệnh large_matched ở trên và chỉ đưa vào các khối đã hoàn tất. Khối hai cặp gốc luôn đứng đầu. Giữ tệp memory.sh của A và prepare.sh của các khối tiếp theo cạnh thư mục out để xác định giới hạn RAM.

### Đợt D đến F

Đợt D đo hai ca vòng 3, E đo vị trí 10 và 11 vòng 5. F hoàn tất vị trí 16 vòng 2 còn thiếu từ A (TeaStore, missing-app-policy, toàn ma trận trước). Cả ba giữ giới hạn 1.536 MiB mỗi bản sao teastore-image. Xem thời điểm bắt đầu và kết thúc từng đợt trong danh mục ZIP.
