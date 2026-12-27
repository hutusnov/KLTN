# Train Ticket – thử nghiệm ghép cặp trên một nút

Nhóm đã đo 27/216 quan hệ riêng biệt trên bốn cấu hình rút gọn, chưa chạy toàn ứng dụng. Cấu hình mở rộng với ts-basic-service bổ sung bốn quan hệ. [Cấu hình giá vé và tàu](#kiểm-thử-dịch-vụ-giá-vé-và-tàu) bổ sung 10 quan hệ. Trước đó nhóm đã đo [13 quan hệ giữa các dịch vụ và cơ sở dữ liệu](#kiểm-thử-đường-truy-cập-dịch-vụ-quản-trị) và kiểm tra riêng [sáu quan hệ trên hai dịch vụ và hai cơ sở dữ liệu](#kiểm-thử-sáu-quan-hệ-trên-cụm-kind). Dùng bộ [Train Ticket đã cố định](../../benchmarks/applications/train-ticket/generated/profile.json), TAM gốc 216 quan hệ và ba ca từ [cases.json](../../benchmarks/applications/train-ticket/generated/cases.json). Bộ 225 quan hệ đề xuất và 204 thay đổi mô phỏng thuộc phân tích riêng.

## Câu hỏi và phạm vi của nhóm quản trị

Khi thay đổi nguồn được phép đến ts-admin-basic-info-service qua TCP/18767, S2 có phát hiện cùng sai lệch với toàn ma trận không? Cả ba ca cùng tác động đến một dịch vụ. Mỗi ca chạy hai lượt ghép cặp, đảo thứ tự chiến lược. Sáu cặp này để thử quy trình. Chưa đủ để ước lượng hiệu năng trên toàn ứng dụng.

| Ca | Dự kiến từ cấu hình | Quan hệ cần chú ý |
|---|---|---|
| peer-mismatch | Thiếu quyền | r110 từ ts-ui-dashboard |
| extra-peer | Thừa quyền | r150 từ npg-outsider |
| equivalent-peer | Không đổi quyền | Kiểm tra cả hai quan hệ |

Toàn ma trận dự kiến thử 216 kết nối chính mỗi ca. S2 chọn r110 và r150, mỗi quan hệ có một cặp Pod. Ngoài ra mỗi lần thử chính có năm phép đối chứng khi quy trình hoàn tất. Chỉ ghi nhận kết quả sau khi kiểm tra OAM. Nhãn dự kiến không được đưa vào quyết định chọn quan hệ.

## Chuẩn bị ngoại tuyến

Chạy tại thư mục gốc với môi trường Python của dự án. Chọn thư mục đầu ra chưa tồn tại.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.pre_policy_scale train-ticket open-plan
python -m scripts.prepare_s2 train-ticket paired-plan
python -m unittest discover -s tests -p test_s2_ticket.py
```

Hai lệnh đầu chỉ xuất cấu hình. Đối chiếu tam.json, controls.json và app.json giữa hai thư mục. Xem schedule.json để biết ca, thứ tự và số lần thử dự kiến.

## Khi có cụm thử nghiệm được phép sử dụng

1. Dùng cụm kind một nút có Cilium, tách khỏi môi trường khác. Tạo riêng không gian tên kltn-s4-train-ticket có nhãn netpolguard-lab=rq-single, chỉ có chính sách đối chứng npg-sentinel-ingress từ open-plan/inputs/train-ticket/sentinel.json. Kiểm tra [sức chứa](replica-demand.md). Cần thêm 111 vị trí Pod ngoài tải hệ thống. Không dùng nút giới hạn 110 Pod.
2. Thực hiện kiểm tra trước chính sách theo [hướng dẫn triển khai mới](pre-policy-scale.md). Chương trình kiểm tra dự toán trước khi tạo ứng dụng và sức chứa theo vị trí sau khi triển khai. Trước chính sách, yêu cầu kết nối được cho cả 148 quan hệ dự kiến cho phép lẫn 68 quan hệ sẽ bị từ chối. Nếu không đạt, lưu lỗi và dừng.
3. Sau khi kiểm tra thành công, áp dụng control-policies.json và baseline.json từ paired-plan/inputs/train-ticket vào đúng không gian tên. Kiểm tra ba lượt nền trước mỗi đợt và toàn ma trận sau khi hoàn nguyên mỗi ca. Không thay đổi cấu hình giữa hai nhánh.
4. Lệnh dưới đây minh họa từng giai đoạn. Dừng khi gặp lỗi. Hoàn thành bước áp chính sách giữa hai khối lệnh. Các lệnh không tạo hạ tầng, không tự thu hồi ứng dụng.

```powershell
python -m scripts.pre_policy_scale train-ticket open-run --context $LabContext --kubeconfig $LabConfig --deploy-fresh
```

```powershell
python -m scripts.run_s2_block train-ticket ticket-r1 --context $LabContext --kubeconfig $LabConfig --round 1 --offset 0 --count 3 --execute-isolated-lab
python -m scripts.run_s2_block train-ticket ticket-r2 --context $LabContext --kubeconfig $LabConfig --round 2 --offset 0 --count 3 --execute-isolated-lab
python -m scripts.summarize_s2 train-ticket ticket-summary.json ticket-r1 ticket-r2
```

Chỉ kết luận đủ lịch khi scheduleComplete là true. Kiểm tra referenceDrift, selectedDrift, omittedDrift và disagreementOnTested từng cặp. Đối chiếu riêng với nhãn dự kiến, giữ kết quả khác dự kiến và các lần chạy lỗi. Không gộp với 180 cặp S1 hoặc lịch S2 của hai ứng dụng khác. Sao lưu thư mục triển khai, các đợt đo, mã phiên bản và kết quả tổng hợp trước khi thu hồi lab.

## Phân biệt đồng thuận và phát hiện đúng

Trước khi đo, `schedule.json` lưu `caseDigest`, mã băm của ba ca kèm nhãn dự kiến. Khi tổng hợp, chương trình đối chiếu mã băm này với bộ ca đang dùng. Nếu khác, cần dùng đúng phiên bản đã lưu khi chạy. Không bổ sung mã băm vào dữ liệu cũ sau khi đo.

Sau khi xác minh từng cặp, xem `diagnostic.comparisons` trong `ticket-summary.json`. Hai cờ `fullAlertsMatch` và `selectedAlertsMatch` cho biết tập cảnh báo và chiều sai lệch có trùng với nhãn dự kiến hay không. `missedByBoth` liệt kê sai lệch dự kiến mà cả hai đều không báo. `untestedExpectedDrift` ghi các sai lệch dự kiến nằm ngoài tập được S2 thử.

Ví dụ giả định, nếu cả hai không phát cảnh báo trong ca peer-mismatch, chúng đồng thuận nhưng cùng bỏ sót r110 theo nhãn dự kiến. Trong ca đối chứng equivalent-peer, tập cảnh báo rỗng phù hợp với kỳ vọng. Khi S2 chỉ thử hai quan hệ, 214 quan hệ còn lại vẫn được đếm trong `untestedCount`. Chúng không được tính là đã quan sát thành công. Kết quả đối chiếu này chỉ dùng để chẩn đoán và luôn mang cờ `mainEvaluationEligible=false`.

## Ca bổ sung đề xuất sau thử nghiệm ba ca

Trong [204 thay đổi ngoại tuyến](../../research-design/evidence-scope.md#phạm-vi-kiểm-chứng-trên-train-ticket), chọn ca có nhiều quan hệ sai lệch dự đoán nhất trên TAM gốc để kiểm tra khả năng phát hiện thiếu một phần. Đây là ca được chọn theo kết quả phân tích tĩnh, cần báo cáo riêng với sáu cặp đã lên lịch. Chưa chạy trên cụm.

- Xóa quy tắc theo ca `missing-rule` của `app-ts-station-service`. Đối chiếu trường afterSha256 với `e573d896cad667e17505c7d59cb757d43f36f2f72926111f8e0fdef84efeb494` trong [bảng lập kế hoạch](train-ticket-static.csv).
- [NP-Guard](npguard-ticket.csv) dự đoán thiếu quyền tại r004, r016, r034, r042, r044, r053, r064, r073, r077, r094 và r138. S2 chọn 12 quan hệ, gồm 11 quan hệ trên và r200. Kiểm tra riêng r200 vì dự đoán kết nối này giữ nguyên.
- Sau khi nền khớp TAM, chạy toàn ma trận và S2 trên cùng thay đổi, khôi phục nền và đảo thứ tự ở lượt kế tiếp. Lưu kết quả chưa xác định riêng. Đối chiếu toàn ma trận với dự đoán trước khi diễn giải bất đồng.
- Với RQ2, lấy số quan hệ có cùng sai lệch và cùng chiều ở hai chiến lược chia cho số quan hệ sai lệch toàn ma trận ghi nhận. Nếu mẫu số bằng 0, ghi không áp dụng. Liệt kê cả cảnh báo chỉ có ở S2. Ví dụ giả định, nếu toàn ma trận ghi nhận 11 sai lệch nhưng S2 chỉ khớp 10 thì cả hai đều báo lỗi ở cấp ca, còn độ bao phủ theo quan hệ là 10/11 (90,91%).

### Tái lập ca dịch vụ nhà ga

Chuẩn bị riêng lịch đo ngoại tuyến từ thư mục gốc. Tên thư mục đầu ra phải mới.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.prepare_s2 train-ticket-station station-plan
python -m unittest discover -s tests -p "test_s2_ticket.py"
~~~

Kiểm tra station-plan/schedule.json. Hai lượt dùng cùng ca station-missing-rule. Lượt đầu chạy toàn ma trận trước, lượt sau chạy S2 trước. Cột afterDigest áp dụng cho toàn bộ cấu hình sau thay đổi, còn afterSha256 ở bảng ngoại tuyến chỉ áp dụng cho danh sách chính sách ứng dụng. Ca này dùng 216 quan hệ của TAM gốc, 12 quan hệ được S2 chọn và 204 quan hệ chưa được S2 thử.

Chỉ thực hiện các lệnh sau trong lab đã được phép chạy. Dùng quy trình triển khai và kiểm tra nền của hồ sơ train-ticket ở trên. Xác nhận cụm và chính sách đã trở về trạng thái nền trước mỗi lượt. Giữ riêng thư mục của từng lượt và kiểm tra khôi phục thành công trước khi chuyển sang lượt sau.

~~~powershell
python -m scripts.run_s2_block train-ticket-station station-r1 --context $LabContext --kubeconfig $LabConfig --round 1 --offset 0 --count 1 --execute-isolated-lab
if ($LASTEXITCODE -ne 0) { throw "Kiểm tra trạng thái cụm sau lượt 1" }
python -m scripts.run_s2_block train-ticket-station station-r2 --context $LabContext --kubeconfig $LabConfig --round 2 --offset 0 --count 1 --execute-isolated-lab
if ($LASTEXITCODE -ne 0) { throw "Kiểm tra trạng thái cụm sau lượt 2" }
python -m scripts.summarize_s2 train-ticket-station station-summary.json station-r1 station-r2
~~~

Trong diagnostic.comparisons, đọc matchedFullCount và fullDriftCount để tính độ bao phủ theo quan hệ từng lượt. selectedOnly liệt kê mã quan hệ chỉ S2 báo sai lệch. Đọc thêm fullAlertsMatch để phát hiện trường hợp kết quả toàn ma trận khác dự đoán tĩnh. Kết quả kiểm thử giả lập 10/11 chỉ xác minh phép đếm.

## Hai chính sách cùng thay đổi trên Train Ticket

Ngày 18/12/2026, nhóm dùng TAM gốc 216 quan hệ, giữ nguyên nhãn và sắp 68 tên chính sách theo thứ tự từ điển. Ở mỗi ca, nhóm xóa quy tắc cho phép của chính sách thứ nhất và thêm nguồn ngoài ứng dụng vào chính sách kế tiếp. Tên cuối ghép với tên đầu. Mỗi chính sách xuất hiện đúng một lần trong từng vai trò. Đây là 68 cặp có thứ tự trong 4.556 cặp khác đích có thể tạo.

NP-Guard phân tích lại từng cấu hình ghép từ đầu. Cấu hình nền khớp TAM. Trong [68 ca ghép](ticket-cycle.json), 61 ca có cả hai hướng sai lệch, 7 ca chỉ có thừa quyền. Tổng cộng có 148 lượt thiếu quyền và 68 lượt thừa quyền dự đoán. Kết quả mỗi ca trùng với hợp của hai [dự đoán đơn](npguard-ticket.csv) tương ứng. Vì vậy, các ca ghép kiểm tra khả năng chọn đồng thời nhiều đích nhưng chưa cho thấy tương tác mới giữa hai lỗi.

S2 chọn 432 lượt quan hệ trong 68 × 216 = 14.688 lượt có thể chọn, bao gồm cả 216 lượt sai lệch dự đoán. Ví dụ, khi sửa đồng thời app-ts-station-service và app-ts-ticket-office-mongo, S2 chọn 13 quan hệ, trong đó NP-Guard dự đoán 12 quan hệ sai lệch. Các con số này mô tả phạm vi được chọn trên cấu hình tĩnh. Chưa có OAM, số lần kết nối thực tế hoặc thời gian chạy trên cụm. Không gộp với số liệu EC2 hay coi đây là 216 lỗi độc lập mới.

Tái lập từ mã nền 4eaa11fe kèm tập lệnh trong cùng bản cập nhật này. Dùng đúng tệp netpolicy có SHA-256 trong [siêu dữ liệu gốc](npguard-ticket.json). Thư mục đầu ra phải mới. Đối chiếu trường cases của cycle.json với ticket-cycle.json vì thời điểm chạy sẽ thay đổi.

```sh
python -m scripts.ticket_cycle /path/to/netpolicy ticket-cycle-new
python -m unittest discover -s tests -p "test_ticket_cycle.py"
```


## Truy nguồn 216 quan hệ trước khi đo

Tại thư mục gốc, chạy `python -m scripts.ticket_trace train-ticket-216.csv` với tên tệp mới. Chương trình đối chiếu SHA-256 của 55 tệp với [bản khóa v0.2.1](../../benchmarks/applications/train-ticket/source-lock.json), dựng lại cấu hình trong thư mục tạm rồi so sánh app.json, tam.json và connectivity.json với bản đã lưu. Mỗi dòng CSV tương ứng một quan hệ của TAM s4-candidate-1.

| Căn cứ | Số quan hệ | Cách đọc |
|---|---:|---|
| Địa chỉ dịch vụ trong mã hoặc cấu hình | 128 | Cột links trỏ tới dòng chứa địa chỉ và cổng. |
| Cấu hình MongoDB | 18 | Xem khóa spring.data.mongodb trong application.yml. |
| Giá trị mặc định MongoDB | 2 | Cần kiểm tra lại nếu thay biến môi trường khi triển khai. |
| Đối chứng từ npg-outsider | 68 | Nhóm đặt kỳ vọng từ chối cho từng đích và cổng. |

Có 253 vị trí tham chiếu trong 46 tệp cho 148 quan hệ dự kiến cho phép. Chẳng hạn, [nginx.conf, dòng 343](https://github.com/FudanSELab/train-ticket/blob/350f62000e6658e0e543730580c599d8558253e7/ts-ui-dashboard/nginx.conf#L343) và bốn dòng khác cùng dẫn đến ts-admin-basic-info-service qua TCP 18767. Cả năm chỉ tạo một quan hệ r110 từ ts-ui-dashboard. Ca r150 giữ nguyên đích và cổng nhưng đổi nguồn thành npg-outsider.

Việc dựng lại xác nhận tính nhất quán với mã nguồn đã lưu. Một địa chỉ có trong cấu hình chưa chứng minh ứng dụng thực sự gọi dịch vụ đó hoặc nghiệp vụ yêu cầu quyền này. Cần rà soát ý định và đo toàn ma trận trên cụm trước khi chấp nhận cấu hình cơ sở. Bộ 225 quan hệ đề xuất được xét riêng.

## Kiểm thử sáu quan hệ trên cụm kind

[Lượt 50485946444](https://github.com/hutusnov/KLTN/actions/runs/50485946444) chạy mã nguồn `6e1045d2` trên hai cụm tạm độc lập. Mục tiêu là kiểm tra xem quy trình TAM, thăm dò, OAM và so sánh có hoạt động với một phần triển khai thật của ứng dụng thứ ba hay không. Nhóm giữ nguyên các Deployment, Service, ảnh đã cố định theo mã băm và chính sách cơ sở của các thành phần được chọn. TAM con giữ nguyên mã và kỳ vọng của sáu quan hệ gốc, gồm hai quan hệ cho phép dịch vụ truy cập MongoDB và bốn quan hệ từ chối nguồn npg-outsider đến bốn đích.

Mỗi cụm kind 0.28.0 có một nút Kubernetes 1.33.0, Cilium 1.18.3. Nút báo 2 CPU, khoảng 7,59 GiB bộ nhớ có thể phân bổ và giới hạn 110 Pod. Trong không gian tên kltn-s4-train-ticket có bảy Deployment, mỗi Deployment một bản sao. Bốn Pod ứng dụng gồm ts-config-service, ts-station-service và hai MongoDB tương ứng. Ba Pod hỗ trợ là npg-witness, npg-outsider và npg-sentinel. Danh sách cuối mỗi lượt ghi 19 Pod toàn cụm sau khi dọn Pod thăm dò. Trong mỗi phép đo, toàn ma trận tạo thêm bốn Pod thăm dò, S2 tạo ba. Mỗi quan hệ thử một lần, thời hạn TCP một giây, chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi hai giây, giới hạn CPU mỗi Pod thăm dò 1000m.

| Chính sách bị thay đổi | Sai lệch cùng phát hiện | Quan hệ S2 chọn | Toàn ma trận | S2 |
|---|---|---|---:|---:|
| MongoDB cấu hình chỉ cho phép nguồn ứng dụng ts-station-service thay cho nhóm dịch vụ | r023 thiếu quyền từ ts-config-service | r023, r162 | 40,15 giây | 25,01 giây |
| MongoDB nhà ga cho phép thêm npg-outsider | r199 thừa quyền từ npg-outsider | r089, r199 | 37,09 giây | 23,05 giây |

Cả hai sai lệch liên quan đến TCP 27017. Trước khi áp dụng chính sách hạn chế, cả sáu kết nối đều thành công. Cấu hình cơ sở và cấu hình sau khôi phục đều khớp 6/6. Ở mỗi ca, S2 thử hai quan hệ thay vì sáu, giảm 66,67% số lần thử chính. Bốn quan hệ còn lại chưa được S2 xác nhận. Mỗi cụm thực hiện 6 + 6 + 6 + 2 + 6 = 26 lần thử chính qua năm bước, chưa tính lưu lượng đối chứng.

Thời gian trong bảng chỉ tính lệnh thăm dò khi có lỗi. Toàn ma trận chạy trước S2 ở cả hai ca. Mỗi ca chỉ chạy một lần. Các phép đo kiểm tra khả năng kết nối TCP, chưa kiểm tra giao dịch nghiệp vụ hay đủ 216 quan hệ. Không gộp với chuỗi EC2, không dùng để kết luận hiệu năng của Train Ticket ở quy mô lớn.

### Tái lập kết quả của hai dịch vụ

Chạy quy trình `Train Ticket service slice` với lựa chọn `database` trên GitHub Actions. Để kiểm tra lại [kết quả từng bước](ticket-slice.json), giải nén hai gói gốc vào config và station. Từ gốc kho mã, chạy các lệnh sau.

```powershell
$env:PYTHONPATH = 'src;.'
python -m unittest discover -s tests -p test_ticket_slice.py
python -m scripts.audit_ticket_slice config/trial station/trial replay.json
```

SHA-256 của các gói gốc

- config `fc2af4e74a6b644de7ecbc7fa81d73dcab78d0b65d56e4c91f56507d6c593ff5`
- station `0db504c445f01f2c8723b260a55a10d90001fe69f2a4fe74dfac59bd4dc9d184`

## Kiểm thử đường truy cập dịch vụ quản trị

[Lượt 50487524663](https://github.com/hutusnov/KLTN/actions/runs/50487524663), phiên bản `63068a79`, áp dụng ba thay đổi từ [cases.json](../../benchmarks/applications/train-ticket/generated/cases.json) cho chính sách app-ts-admin-basic-info-service. Mỗi ca chạy trên một cụm kind một nút riêng, Kubernetes 1.33.0, Cilium 1.18.3. Mỗi quan hệ thử một lần với thời hạn TCP một giây, chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi hai giây và giới hạn CPU mỗi Pod thăm dò 1000m.

Nhóm giữ bốn thành phần của lần thử cơ sở dữ liệu, thêm ts-ui-dashboard và ts-admin-basic-info-service. Mỗi thành phần và mỗi công cụ hỗ trợ có một bản sao. Khi dọn xong Pod thăm dò, mỗi cụm còn 21 Pod gồm 6 Pod ứng dụng, 3 Pod hỗ trợ và 12 Pod hệ thống. Nhóm tạo 68 Service nội bộ để giữ tên dịch vụ. Chỉ sáu thành phần ứng dụng có Deployment đang chạy. TAM con giữ nguyên 13 quan hệ gốc có cả hai đầu trong tập triển khai, bao gồm sáu quan hệ đã thử trước đó.

| Ca | Kết quả trên TCP 18767 | Toàn ma trận | S2 |
|---|---|---:|---:|
| peer-mismatch | r110 thiếu quyền từ ts-ui-dashboard | 78,44 giây | 32,03 giây |
| extra-peer | r150 thừa quyền từ npg-outsider | 69,61 giây | 28,00 giây |
| equivalent-peer | Lặp lại cùng nguồn được phép, không ghi nhận sai lệch | 72,30 giây | 31,15 giây |

Toàn ma trận dùng 6 Pod thăm dò cho 13 quan hệ. S2 dùng 3 Pod cho r110 và r150, giảm 84,62% số lần thử chính. Hai chiến lược cùng trả mã 1 ở hai ca lỗi. Ở ca đối chứng, toàn ma trận trả mã 0 và S2 trả mã 3 vì 11 quan hệ chưa được thử. Không bật xác nhận tự động trong lần đo này.

Mỗi cụm ghi 54 lần thử chính gồm 13 lần trước chính sách, 13 lần ở cấu hình cơ sở, 13 lần toàn ma trận và 2 lần S2 sau thay đổi, cuối cùng 13 lần sau khôi phục. Cả ba cụm đều khớp 13/13 khi kiểm tra cơ sở và sau khôi phục. Thời gian chỉ tính từng lệnh khi thử thay đổi. Toàn ma trận luôn chạy trước. Bảng trên chỉ ghi lượt toàn ma trận chạy trước. Lượt đảo thứ tự trình bày bên dưới. Chưa kiểm tra giao dịch nghiệp vụ hoặc toàn bộ 216 quan hệ.

### Bằng chứng và lần chạy bị loại

Hai lượt trước dừng khi tạo Service ([50486798973](https://github.com/hutusnov/KLTN/actions/runs/50486798973)) và khi đọc danh sách điểm cuối rỗng ([50487092273](https://github.com/hutusnov/KLTN/actions/runs/50487092273)). Cả hai được giữ riêng và không tính vào số liệu. Bộ kiểm tra hiện đọc từng phản hồi tạo Service, bỏ qua danh sách điểm cuối null và tiếp tục kiểm tra các danh sách có dữ liệu.

Chọn `web` trong quy trình `Train Ticket service slice`. Để đối chiếu [kết quả](ticket-web.json), giải nén ba gói theo tên ca và chạy từ gốc kho mã.

```sh
python -m scripts.audit_ticket_slice peer-mismatch/trial extra-peer/trial equivalent-peer/trial replay.json
```

SHA-256 của ba gói gốc

- peer-mismatch `20e6b0282cef0f215951b828e65102df3a1b476bc59adcbef3a09aad2a7ab115`
- extra-peer `761e8baa92eb95ea8cd2c7c04d2f565a6d81e53bfbf1638c2f909f86403de014`
- equivalent-peer `e6648931acad782dcc32fa4617d0afd99ef9891d59ecc5122181f1d57f63d686`

## Kiểm tra khi đảo thứ tự thăm dò

[Lượt 50488921820](https://github.com/hutusnov/KLTN/actions/runs/50488921820), phiên bản `91568199`, chạy S2 trước trên ba cụm mới. Nhóm đối chiếu từng cặp với lượt 50487524663, gồm TAM, cấu hình đối chứng, chính sách trước và sau thay đổi, kế hoạch chọn quan hệ, phiên bản Kubernetes và Cilium. Thứ tự thực tế được xác nhận từ thời điểm bắt đầu và kết thúc của từng lệnh. Không áp dụng lại chính sách giữa hai chiến lược trong cùng cặp.

| Ca | S2 chạy trước (giây) | Toàn ma trận chạy sau (giây) | Kết quả ở cả hai thứ tự |
|---|---:|---:|---|
| peer-mismatch | 26,74 | 66,20 | Cùng báo thiếu quyền r110 |
| extra-peer | 27,45 | 70,23 | Cùng báo thừa quyền r150 |
| equivalent-peer | 32,97 | 82,31 | S2 chưa kết luận, toàn ma trận đạt |

Sáu cặp đo gồm ba ca lặp lại theo hai thứ tự. S2 phát hiện đủ bốn lượt sai lệch so với toàn ma trận, thuộc hai quan hệ phân biệt. Hai lượt đối chứng có mã 3 ở S2 và mã 0 ở toàn ma trận. Cả sáu lần khôi phục đều khớp 13/13. Tổng số lần thử chính trên cấu hình đã thay đổi là 12 với S2 và 78 với toàn ma trận. Tính cả các bước kiểm tra ban đầu, cấu hình cơ sở và khôi phục, sáu cụm thực hiện 324 lần thử chính. Các cụm chạy trên máy khác nhau, mỗi thứ tự chỉ đo một lần mỗi ca nên không thể tách ảnh hưởng thứ tự khỏi khác biệt giữa các máy.

Để chạy lại, chọn hồ sơ `web` và lần lượt chọn `reference` rồi `selected` cho trường `first`. Để tái lập [bảng đối chiếu](ticket-order.json), giải nén các gói vào thư mục theo thứ tự và tên ca, sau đó chạy từ gốc kho mã.

```sh
python -m scripts.ticket_order reference/peer-mismatch/trial reference/extra-peer/trial reference/equivalent-peer/trial selected/peer-mismatch/trial selected/extra-peer/trial selected/equivalent-peer/trial replay.json
```

SHA-256 của các gói đảo thứ tự

- peer-mismatch `b50f3fbf449a4ba0886dd9512ed60bd85bb0791a0457960b81d637661f87a3ab`
- extra-peer `866748224a71bbdaa3b31a72926d703afcd5436abeb3419c4b24c30f3d841207`
- equivalent-peer `5a3e6b8b43cfd6f1b05f4aaa717f87f77204e60ee29e3df0afca32e53bdd47cb`

## RQ1 và phạm vi kết luận từ cấu hình rút gọn

Nhóm dùng NP-Guard để dự đoán kết nối theo cấu hình đã triển khai và theo cấu hình đủ 68 thành phần ứng dụng với cùng thay đổi chính sách. Với từng ca, nhóm đối chiếu mã quan hệ và chiều sai lệch với OAM toàn ma trận dựng lại từ phép đo trên cụm rút gọn. Không tính các lượt kiểm tra trước chính sách, cấu hình cơ sở hoặc khôi phục vào bảng này.

| Phạm vi đo | Số ca | Lượt quan hệ | Sai lệch đúng chiều | Khớp kỳ vọng ở cả hai cách |
|---|---:|---:|---:|---:|
| 6 quan hệ, hai cơ sở dữ liệu | 2 | 12 | 2 | 10 |
| 13 quan hệ, toàn ma trận trước | 3 | 39 | 2 | 37 |
| 13 quan hệ, S2 trước | 3 | 39 | 2 | 37 |

Ba dòng gồm năm ca khác nhau. Dòng cuối lặp lại ba ca ở dòng thứ hai. Trong từng nhóm, nếu lấy dự đoán NP-Guard làm tham chiếu, độ chính xác của cảnh báo, độ bao phủ sai lệch và F1 đều đạt 1, tỷ lệ dương tính giả bằng 0. Mỗi nhóm chỉ có hai lượt sai lệch. Cả hai phương pháp dùng chung TAM và cấu hình đầu vào. Kết quả thể hiện mức đồng thuận với mô hình tĩnh, chưa thay thế đánh giá bằng nhãn độc lập.

Trên TAM đủ 216 quan hệ, mô hình không dự đoán thêm sai lệch nào ngoài các quan hệ đã đo cho năm ca này. Tuy nhiên, khi xét cả các quyền ngoài TAM, hai thay đổi thu hẹp quyền có phạm vi ảnh hưởng lớn hơn.

| Ca | Quyền TCP thay đổi theo mô hình đầy đủ | Trong TAM | Ngoài TAM |
|---|---:|---|---:|
| config | Mất 66 | r023 | 65 |
| station | Thêm 1 | r199 | 0 |
| peer-mismatch | Mất 67 | r110 | 66 |
| extra-peer | Thêm 1 | r150 | 0 |
| equivalent-peer | 0 | Không có | 0 |

Mỗi quyền được đếm theo nguồn, đích, giao thức và cổng. Chẳng hạn, trước ca peer-mismatch, chính sách cho phép các nguồn ứng dụng khác truy cập dịch vụ quản trị qua TCP 18767. Bộ chọn mới không khớp nguồn nào trong nhóm đó. Trong 67 quyền bị mất, TAM chỉ yêu cầu kết nối từ ts-ui-dashboard. Chưa có căn cứ xem 66 quyền ngoài TAM là nhu cầu nghiệp vụ hay lỗi bị bỏ sót. Các con số ngoài TAM là dự đoán tĩnh, chưa được đo trên cụm đủ 68 thành phần.

### Tái lập đối chiếu RQ1

Dùng đúng tệp NP-Guard có mã SHA-256 trong [kết quả từng ca](ticket-projection.json). Giải nén hai gói cơ sở dữ liệu và sáu gói dịch vụ theo cấu trúc ở trên. Chạy lệnh sau từ gốc kho mã với thư mục đầu ra mới. Chương trình lưu cấu hình YAML, nhật ký, bảng kết nối và scores.json.

```sh
python -m scripts.ticket_projection path/to/netpolicy.exe new-output config/trial station/trial reference/peer-mismatch/trial reference/extra-peer/trial reference/equivalent-peer/trial selected/peer-mismatch/trial selected/extra-peer/trial selected/equivalent-peer/trial
```

## Kiểm thử dịch vụ giá vé và tàu

Dùng cấu hình fares của [bộ chạy](../../scripts/run_ticket_slice.py) từ cùng bộ Train Ticket đã cố định. Giữ giao diện và dịch vụ quản trị, thay dịch vụ cấu hình và nhà ga bằng dịch vụ giá vé và tàu cùng hai MongoDB tương ứng. Mỗi cụm kind một nút chạy Kubernetes 1.33.0 và Cilium 1.18.3. Có 68 Service, sáu Pod ứng dụng và ba Pod hỗ trợ, mỗi Deployment có một bản sao. Sau khi dọn Pod thăm dò, cả sáu cụm đều còn 12 Pod hệ thống và chín Pod trong không gian tên thử nghiệm. Thăm dò trực tiếp IP Pod, một lần cho mỗi cặp, thời hạn một giây.

Chạy [S2 trước](https://github.com/hutusnov/KLTN/actions/runs/50641534152) rồi lặp lại với [toàn ma trận trước](https://github.com/hutusnov/KLTN/actions/runs/50642984717). Mỗi cặp có năm giai đoạn gồm kiểm tra trước khi giới hạn, xác nhận nền, hai chiến lược sau thay đổi và kiểm tra khôi phục. Mỗi ca chạy trong cụm tạm riêng. Các ca bổ sung dùng lại cách sửa bộ chọn nguồn và thêm nguồn ngoài của bộ thử cũ. Nhãn kỳ vọng được khai báo trong FARES trước khi chạy và vẫn là nhãn sơ bộ.

| Ca | Thay đổi | Kết quả ở cả hai thứ tự | Giây toàn ma trận / S2 khi S2 trước | Giây toàn ma trận / S2 khi toàn ma trận trước |
|---|---|---|---:|---:|
| price-peer | Chỉ cho giao diện đến dịch vụ giá vé, TCP 16579 | r003 thiếu quyền từ dịch vụ quản trị, cả hai mã 1 | 82,31 / 41,19 | 82,27 / 40,06 |
| train-extra | Cho phép nguồn ngoài đến dịch vụ tàu, TCP 14567 | r205 thừa quyền, cả hai mã 1 | 73,23 / 34,28 | 80,35 / 38,04 |
| price-equivalent | Thêm nguồn đã nằm trong tập được phép đến dịch vụ giá vé | Toàn ma trận đạt, S2 trả mã 3 vì chưa đo 10 quan hệ | 74,32 / 36,29 | 64,92 / 31,04 |

[Kết quả phát lại](ticket-fares.json) khớp ở cả hai thứ tự. S2 dùng bốn Pod thăm dò thay vì sáu, thử 3/13 quan hệ mỗi ca. Tổng số lần thử chính trong sáu cặp sau thay đổi giảm từ 78 xuống 18, tương ứng 76,92%. Trung vị của sáu mức giảm thời gian từng cặp là 51,74%, tính theo thời gian lệnh thăm dò, chưa tính dựng cụm, kiểm tra nền, khôi phục hoặc đo lại khi chưa đủ bằng chứng. Bốn lượt gây lỗi chỉ gồm hai lỗi lặp hai lần. Hai lượt đối chứng chưa đủ bằng chứng để S2 kết luận đạt.

Hai cấu hình 13 quan hệ trùng r110, r150 và r211. Hợp hai tập là 23 quan hệ trong TAM gốc 216 quan hệ. Chưa đo 193 quan hệ còn lại. Không suy rộng tỷ lệ phát hiện hoặc thời gian cho toàn bộ Train Ticket.

### Phát lại sáu cặp

Kiểm tra [SHA-256](ticket-fares-sha256.json) của từng ZIP và giải nén mỗi tệp vào thư mục mang tên tệp bỏ đuôi .zip bên dưới raw. Từ gốc kho mã, chạy các lệnh sau. Trường runtimeExecuted bằng false trong tệp tổng hợp cho biết lệnh phát lại không tạo lần đo mới. Mã lượt và commit thí nghiệm nằm trong origins.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.ticket_fare_replay raw fares-new.json
python -m unittest discover -s tests -p test_ticket_fares.py
~~~

### Phạm vi ảnh hưởng khi khôi phục đủ dịch vụ

[Đối chiếu NP-Guard](ticket-projection-extended.json) giữ nguyên tám lượt trước và bổ sung sáu lượt ở nhóm giá vé và tàu. Với từng lượt, chương trình kiểm tra TAM và hai bộ tài nguyên trước, sau thay đổi trong hồ sơ gốc. Hai nhóm web và giá vé mỗi nhóm có 13 quan hệ, trùng ba quan hệ nên chỉ bao phủ 23 quan hệ khác nhau. Trong cả 14 lượt kể cả hai lượt cơ sở dữ liệu, dự đoán trong phạm vi từng cấu hình trùng với sai lệch quan sát bằng toàn ma trận của cấu hình đó.

| Ca bổ sung | Quan sát trên cụm rút gọn ở cả hai thứ tự | Dự đoán thêm trong TAM 216 quan hệ |
|---|---|---|
| price-peer | Thiếu quyền r003 | Thiếu quyền r014 |
| train-extra | Thừa quyền r205 | Không có |
| price-equivalent | Không có sai lệch | Không có |

Cả r003 và r014 đều yêu cầu kết nối tới ts-price-service qua TCP 16579. Cụm rút gọn có nguồn ts-admin-basic-info-service của r003 nhưng thiếu nguồn ts-basic-service của r014. Vì vậy, chưa thể tính r014 là lỗi S2 bỏ sót. Thử nghiệm tiếp theo bổ sung nguồn này và giữ nguyên thay đổi chính sách. Chưa chạy đủ 216 quan hệ trên cụm.

Để tái lập, giữ nguyên tám thư mục đầu vào của lệnh ticket_projection ở trên, dùng thư mục đầu ra mới rồi nối thêm sáu đường dẫn theo thứ tự dưới đây. Mỗi đường dẫn trỏ tới thư mục trial sau giải nén.

~~~powershell
$extra = foreach ($run in '50642984717','50641534152') {
    foreach ($case in 'price-peer','train-extra','price-equivalent') {
        "raw/ticket-$case-$run-1/trial"
    }
}
python -m scripts.ticket_projection path/to/netpolicy.exe extended-output config/trial station/trial reference/peer-mismatch/trial reference/extra-peer/trial reference/equivalent-peer/trial selected/peer-mismatch/trial selected/extra-peer/trial selected/equivalent-peer/trial @extra
~~~

### Kiểm chứng r014 khi bổ sung ts-basic-service

[Lượt 50645625007](https://github.com/hutusnov/KLTN/actions/runs/50645625007) tại `9a278afa` chạy trên hai cụm kind một nút độc lập, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi cụm có bảy Deployment ứng dụng và ba Deployment hỗ trợ. So với price-peer, cấu hình price-wide thêm một Deployment, chính sách chuẩn tương ứng và bốn quan hệ r014, r017, r118, r160. Thay đổi ở app-ts-price-service giữ nguyên. S2 chọn r003, r014, r133 và r191.

| Thứ tự | Toàn ma trận (17 lần thử, 7 Pod thăm dò) | S2 (4 lần thử, 5 Pod thăm dò) | Sai lệch cả hai cùng phát hiện |
|---|---:|---:|---|
| Toàn ma trận trước | 80,78 giây | 40,06 giây | Thiếu quyền r003 và r014 |
| S2 trước | 84,24 giây | 41,60 giây | Thiếu quyền r003 và r014 |

Cả hai cụm đều đạt khi mở kết nối, áp chính sách chuẩn và khôi phục. Sau thay đổi, cả hai chiến lược trả mã 1 đúng dự kiến. S2 giảm 13/17 lần thử (76,47%). Thời gian trong bảng chỉ tính từng lần chạy chiến lược. Hai lần đảo thứ tự trên một ca chưa đủ để suy rộng mức giảm thời gian cho Train Ticket. Kết quả xác nhận dự đoán về r014 trong cấu hình 17 quan hệ. Không gộp số liệu với đợt EC2 hoặc coi đây là phép đo toàn bộ ứng dụng.

[Tệp kết quả](ticket-wide.json) lưu cấu hình, mã băm và từng giai đoạn. Đặt hai ZIP theo mẫu `NetPolGuard-TrainTicket-verified-ticket-price-wide-{reference|selected}-50645625007-1.zip` trong archives, giải nén từng ZIP vào raw theo tên gói GitHub bắt đầu bằng ticket-price-wide. Chạy `python -m scripts.ticket_wide_replay raw archives wide-new.json` với PYTHONPATH như trên.

### Độ bao phủ sau khi loại trùng

[Phát lại 16 cặp đo](ticket-coverage.json) gồm hai cặp cơ sở dữ liệu, sáu cặp web, sáu cặp giá vé và tàu, hai cặp mở rộng nguồn. Cùng một quan hệ xuất hiện ở nhiều cấu hình hoặc thứ tự chạy chỉ tính một lần khi xác định độ bao phủ. Các số dưới đây chỉ xét bước kiểm thử sau thay đổi.

| Phạm vi | Toàn ma trận từng cấu hình | S2 |
|---|---:|---:|
| Quan hệ khác nhau đã thử | 27/216 (12,5%) | 13/216 |
| Kỳ vọng cho phép / từ chối | 16 / 11 | 8 / 5 |
| Tổng số lần thử kể cả lặp | 202 | 42 |

Hai chiến lược cùng ghi nhận 14 lượt sai lệch trên bảy quan hệ khác nhau trong 12 cặp gây lỗi. Bốn cặp đối chứng còn lại có toàn ma trận đạt nhưng S2 trả mã 3 do chưa đủ bằng chứng. Nếu chạy lại toàn ma trận cho bốn cặp này, cần thêm 52 lần thử, đưa tổng dự kiến lên 94 thay vì 42. Đây là phép tính từ kích thước từng TAM, chưa đo thời gian chạy lại. Mức giảm số lần thử tương ứng là 53,47% sau khi tính bước xác nhận giả định và 79,21% nếu chỉ tính S2. Các tỷ lệ này phụ thuộc vào tỷ trọng ca đối chứng.

Còn 189 quan hệ chưa được đo trong 16 cặp này. Không dùng tỷ lệ phát hiện trên bảy quan hệ có sai lệch để kết luận về toàn bộ 216 quan hệ. Để tái lập, giải nén các gói vào thư mục raw theo tên trong hàm trials của [chương trình tổng hợp](../../scripts/ticket_runtime_coverage.py), chạy `python -m scripts.ticket_runtime_coverage raw coverage-new.json`. Mỗi dòng coverage ghi lần lượt số lượt toàn ma trận, số lượt S2 và số lượt ghi nhận sai lệch.

### RQ2 theo thời gian của 16 cặp đo

| Khoảng đo | Toàn ma trận | S2 | Mức giảm theo tổng | Trung vị mức giảm từng cặp |
|---|---:|---:|---:|---:|
| Lệnh kiểm thử | 1.138,76 giây | 528,97 giây | 53,55% | 52,42% |
| Riêng giai đoạn thăm dò | 659,17 giây | 179,05 giây | 72,84% | 73,02% |

Thời gian lệnh lấy từ `synthetic.time.json`, gồm cả chuẩn bị và dọn Pod thăm dò. Khoảng `stageSeconds.probeWindow` trong `synthetic/evidence.json` nằm trong thời gian lệnh. Cả hai đều loại thời gian dựng cụm, triển khai ứng dụng, kiểm tra cấu hình chuẩn và hoàn tác. Tổng thời gian là tổng các lệnh riêng, kể cả khi các cụm chạy song song.

Với mỗi cặp, lấy thời gian toàn ma trận trừ thời gian S2 rồi chia cho thời gian toàn ma trận. Trung vị của 16 tỷ lệ này cho mỗi cặp trọng số như nhau. Mức giảm theo tổng dành trọng số lớn hơn cho cặp có thời gian toàn ma trận dài hơn. Trong bảy ca có đảo thứ tự, trung vị mức giảm thời gian lệnh là 52,66% khi chạy toàn ma trận trước và 53,19% khi chạy S2 trước. Hai ca cơ sở dữ liệu chỉ chạy một thứ tự nên được loại khỏi phép so sánh này.

**Chi phí xác nhận giả định.** Nếu mỗi lượt S2 trả mã 3 phải chạy lại toàn ma trận, lấy thời gian toàn ma trận cùng cặp làm ước lượng cho lần chạy thêm. Bốn lượt cần thêm khoảng 293,86 giây. Tổng thời gian lệnh ước tính là 822,83 giây, giảm 27,74%. Riêng bốn lượt đối chứng, chạy cả hai bước sẽ lâu hơn khoảng 44,73% so với chỉ chạy toàn ma trận. Do đó, tỷ lệ thay đổi không gây sai lệch trong thực tế ảnh hưởng đến lợi ích của S2. Trong 16 cặp trên, nhóm chưa bật xác nhận tự động. Phép đo dưới đây sử dụng một đợt riêng.

### Đối chiếu với hai lượt đã chạy S2 trước rồi chạy toàn ma trận

Trong bảy cặp chạy S2 trước, hai ca đối chứng trả mã 3 rồi toàn ma trận trả mã 0. Nhật ký điều phối chỉ ghi một lệnh đọc namespace giữa hai lần kiểm thử. Hai lần có cùng ảnh chụp chính sách, danh sách Pod và ngữ cảnh Kubernetes. Thời gian nối tiếp đo từ lúc bắt đầu S2 đến lúc kết thúc toàn ma trận, kể cả khoảng chuyển tiếp.

| Ca | S2 | Chuyển tiếp | Toàn ma trận | Tổng nối tiếp |
|---|---:|---:|---:|---:|
| [equivalent-peer](https://github.com/hutusnov/KLTN/actions/runs/50488921820) | 32,97 s | 0,086 s | 82,31 s | 115,37 s |
| [price-equivalent](https://github.com/hutusnov/KLTN/actions/runs/50641534152) | 36,29 s | 0,068 s | 74,32 s | 110,68 s |

Hai chuỗi lệnh mất tổng cộng 226,06 giây, dài hơn 44,32% so với tổng thời gian của hai lệnh toàn ma trận trong chính các cặp này (156,64 giây). Các tổng dùng số liệu trước làm tròn. Kịch bản đã ấn định chạy cả hai chiến lược bất kể mã trả về.

Nếu dừng ở mã 1 trong năm cặp còn lại và giữ cả hai lệnh khi nhận mã 3, tổng thời gian dựng lại cho bảy cặp là 397,31 giây so với 532,83 giây toàn ma trận, giảm 25,43%. Đây là kết quả tính lại từ nhật ký, chưa bao gồm chi phí ra quyết định của CI. Hai ca đối chứng trên đã nằm trong 16 cặp ban đầu. Không cộng thêm vào cỡ mẫu. Xem các trường `selectedFirst` và `trials[].sequence` trong [dữ liệu tổng hợp](ticket-coverage.json).

### Tái lập 16 cặp đo

Đặt gói lưu cục bộ trong thư mục gốc kho mã hoặc sửa biến $zip theo vị trí đã lưu. Gói `NetPolGuard-TrainTicket-16pairs-2673d30e.zip` gồm 1.024 tệp từ 16 thư mục trial, danh sách mã băm sha256.json và kết quả tổng hợp expected.json. Gói phục vụ phân tích lại dữ liệu đã lưu, không chứa toàn bộ nhật ký dựng cụm. Mã SHA-256 dưới đây xác định bản đóng gói sau thí nghiệm. Dùng mã nguồn tại `2673d30e`, môi trường Python của dự án và chạy từ thư mục gốc kho mã.

~~~powershell
$zip = 'NetPolGuard-TrainTicket-16pairs-2673d30e.zip'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne 'a803323cf0188b2f3e4ba2ab631b8cdfab4c3ae8d26362fe69dc5520f3ef199e') { throw 'Sai mã băm' }
$raw = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
Expand-Archive -LiteralPath $zip -DestinationPath $raw
$env:PYTHONPATH = 'src;.'
python -m scripts.ticket_runtime_coverage $raw "$raw/replay.json"
if ($LASTEXITCODE -ne 0) { throw 'Không tái lập được' }
python -c "import json,sys,pathlib; d=pathlib.Path(sys.argv[1]); read=lambda n:json.loads((d/n).read_bytes()); sys.exit(read('replay.json') != read('expected.json'))" $raw
if ($LASTEXITCODE -ne 0) { throw 'Kết quả khác bản lưu' }
~~~

### Kiểm tra S2 có phụ thuộc vào tên ứng dụng hay không

Từ 16 cặp đo, nhóm lấy nhãn Pod và không gian tên đã lưu, thay đồng bộ tên tài nguyên, mã định danh, khóa và giá trị nhãn trong TAM, Deployment và NetworkPolicy. Nhóm đảo thứ tự tài nguyên, quan hệ và danh sách Pod, giữ nguyên cổng, giao thức và quyền kỳ vọng. Sau khi quy đổi mã định danh về bản gốc, S2 chọn cùng tập quan hệ trong cả 16 lượt. Phân tích tĩnh dự đoán cùng các sai lệch đã quan sát trong từng cấu hình. Chương trình dừng nếu bộ lập kế hoạch phải chuyển về toàn ma trận do thiếu đầu vào.

[Phép thử trên TAM gốc](ticket-rename.json) lặp lại cùng thay đổi chính sách trên 216 quan hệ, dùng nhãn từ mẫu Deployment. Ở ca train-extra, S2 chọn 6 quan hệ trên cấu hình đầy đủ so với 3 trên cấu hình rút gọn. Ở ca price-peer, S2 chọn 4 thay vì 3 và dự đoán thêm r014. Khi nhóm triển khai thêm ts-basic-service trong ca price-wide, cả hai chiến lược đã xác nhận r014.

Kết quả cho thấy đổi tên đồng bộ không làm thay đổi lựa chọn ở các đầu vào đã xét. Phạm vi vẫn phụ thuộc vào cấu trúc liên kết của ứng dụng. Không triển khai các tài nguyên đã đổi tên, không kiểm tra phân giải DNS và không suy ra thời gian chạy của 216 quan hệ. Để tái lập sau khi giải nén gói 16 cặp, chạy `python -m scripts.ticket_rename $raw rename-new.json` từ thư mục gốc kho mã có [chương trình đối chiếu](../../scripts/ticket_rename.py).

### Đo trực tiếp xác nhận tự động trên ba cụm riêng

[Lượt 50651637186](https://github.com/hutusnov/KLTN/actions/runs/50651637186) chạy tại 0dcdaba2, mỗi ca trên một cụm kind một nút với Kubernetes 1.33.0 và Cilium 1.18.3. Sau khi kiểm tra kết nối mở và chính sách chuẩn, nhóm áp dụng thay đổi rồi chạy S2 với `--confirm-partial`. Khi các quan hệ đã thử đều khớp, còn quan hệ chưa đo và điều kiện an toàn cho phép, chương trình chạy toàn ma trận để xác nhận. Khi phát hiện sai lệch, chương trình kết thúc với mã 1. Sau đó nhóm chạy một lệnh toàn ma trận độc lập để so sánh và khôi phục chính sách chuẩn. Mỗi phép thử TCP có thời hạn một giây, thử một lần. Giới hạn CPU mỗi Pod thăm dò là 1000m, chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi hai giây.

| Ca | Mã S2 → mã cuối | Phép thử chính S2 + xác nhận | Thời gian lệnh có xác nhận tự động | Toàn ma trận độc lập |
|---|---|---:|---:|---:|
| equivalent-peer | 3 → 0 | 2 + 13 | 86,08 giây | 62,15 giây |
| price-equivalent | 3 → 0 | 3 + 13 | 100,95 giây | 68,19 giây |
| price-wide | 1 → 1 | 4 + 0 | 45,26 giây | 92,37 giây |

Hai ca đối chứng chậm hơn 38,52% và 48,03%. Ca price-wide phát hiện thiếu quyền ở r003 và r014, nhanh hơn 51,00%. Cả ba mã cuối trùng với toàn ma trận độc lập. Tổng số phép thử chính giảm từ 43 xuống 35, nhưng tổng thời gian lệnh tăng từ 222,71 lên 232,29 giây (4,30%). Việc giảm số phép thử chính chưa đủ để kết luận giảm thời gian CI. Thời gian lệnh bao gồm cả chuẩn bị, đối chứng và dọn Pod, loại thời gian tạo cụm, triển khai và khôi phục.

Mỗi ca chỉ đo một lần, luôn chạy S2 trước. Tỷ lệ hai ca đối chứng trên ba ca do nhóm lựa chọn. Không cộng vào 16 cặp ban đầu hoặc thay thế ước lượng 27,74% cho tập khác. Để chạy mới, chọn profile confirmation trong ticket-slice.yml. Để phát lại, giải nén NetPolGuard-TrainTicket-confirm-50651637186.zip rồi chạy `python -m scripts.replay_ticket_confirmation raw confirm-new.json` với raw là thư mục chứa ba ZIP. [Kết quả](ticket-confirmation.json) gồm mã băm gốc và thời gian từng bước. Hai lệnh đo riêng và bước khôi phục đều được kiểm tra lại từ dữ liệu thăm dò.

### Đảo thứ tự kiểm thử có xác nhận tự động

[Lượt 50652978078](https://github.com/hutusnov/KLTN/actions/runs/50652978078) tại 057d3ef1 chạy lệnh toàn ma trận độc lập trước lệnh S2 có xác nhận. Nhóm giữ nguyên ba ca, nội dung chính sách, TAM và thông số thăm dò. Lần đầu của price-equivalent gặp HTTP 429 khi tải ảnh từ Docker Hub. Pod chưa sẵn sàng nên lượt này dừng trước phép đo. Nhóm lưu cả gói lỗi và chỉ chạy lại ca đó. Không tính lượt lỗi vào thời gian kiểm thử hoặc số sai lệch.

| Ca | Toàn ma trận chạy trước | S2 có xác nhận chạy sau | Chênh lệch thời gian của S2 |
|---|---:|---:|---:|
| equivalent-peer | 65,99 giây | 91,32 giây | Chậm hơn 38,39% |
| price-equivalent | 70,66 giây | 105,32 giây | Chậm hơn 49,06% |
| price-wide | 92,69 giây | 47,11 giây | Nhanh hơn 49,17% |

Ở cả hai thứ tự, hai ca đối chứng chuyển từ mã 3 sang 0 và ca thiếu quyền dừng ở mã 1. Sáu cặp hợp lệ có cùng quyết định với toàn ma trận. Tính cả hai thứ tự, số phép thử chính giảm từ 86 xuống 70, nhưng thời gian tăng từ 452,04 lên 476,04 giây (5,31%). Đây là ba ca lặp ở hai thứ tự, chưa đủ để kết luận thứ tự không ảnh hưởng đến hiệu năng. Sáu cặp đã bao gồm ba cặp của lượt 50651637186 và được báo cáo riêng với 16 cặp không bật xác nhận.

Giải nén NetPolGuard-TrainTicket-confirm-6pairs-50652978078.zip rồi chạy `python -m scripts.replay_ticket_confirmation raw orders-new.json --paired` với raw là thư mục chứa cả bảy ZIP. [Kết quả](ticket-confirmation-orders.json) giữ riêng hai thứ tự và lượt bị loại.

### Thời gian theo giai đoạn trên GitHub Actions

Các trung vị dưới đây tính trên sáu công việc hoàn tất của [đợt chạy S2 trước](https://github.com/hutusnov/KLTN/actions/runs/50651637186) và [đợt chạy toàn ma trận trước](https://github.com/hutusnov/KLTN/actions/runs/50652978078). Mỗi công việc thực hiện cả hai chiến lược trên một cụm tạm.

| Giai đoạn | Trung vị (giây) | Mốc đo |
|---|---:|---|
| Toàn bộ công việc | 573,00 | Từ khi công việc bắt đầu đến khi kết thúc, không tính thời gian xếp hàng |
| Dựng cụm | 81,00 | Tạo kind, cài Cilium và chờ nút sẵn sàng |
| Thực nghiệm | 469,00 | Toàn bộ bước triển khai, đo và khôi phục |
| Gửi cấu hình ban đầu | 12,00 | Từ lệnh tạo namespace đến lúc gọi kiểm tra kết nối mở |
| Chờ ứng dụng sẵn sàng | 80,76 | Giai đoạn workloadReadiness trong lần kiểm tra mở |
| S2 có xác nhận | 88,70 | Thời gian lệnh, trong đó trung vị riêng giai đoạn thăm dò là 43,74 giây |
| Toàn ma trận độc lập | 69,42 | Thời gian lệnh, trong đó trung vị riêng giai đoạn thăm dò là 39,84 giây |
| Ghi trạng thái và dọn cụm | 8,00 | Bước cuối trước khi tải gói kết quả lên GitHub |

Các bước từ gửi cấu hình đến đo hai chiến lược nằm trong thời gian thực nghiệm. Ảnh container có thể được tải ngay khi gửi cấu hình. Không cộng các trung vị để suy ra tổng. Con số 573 giây mô tả một công việc thí nghiệm có cả hai lệnh, chưa phải thời gian một yêu cầu hợp nhất chỉ chạy một chiến lược. Lượt không tải được ảnh kéo dài 341 giây, được báo cáo riêng.

[Nhật ký thời gian](ticket-ci-jobs.json) trích từ GitHub Actions API tại đường dẫn repos/hutusnov/KLTN/actions/runs/{run_id}/attempts/{run_attempt}/jobs. Ở lần thử thứ hai chỉ giữ price-equivalent vì hai ca khác không chạy lại. Mốc GitHub có độ phân giải một giây. Các khoảng nhỏ trong bước thực nghiệm lấy từ commands.jsonl, synthetic.time.json, confirmation.time.json và stageSeconds trong evidence.json. Chạy `python -m scripts.ticket_ci_stages raw stages-new.json` với cùng bảy ZIP để đối chiếu [kết quả](ticket-ci-stages.json).

### Kế hoạch kiểm tra phần TAM còn thiếu

Trong 16 cặp ở trên, 189/216 quan hệ chưa được thăm dò (132 cho phép, 57 từ chối). [Danh sách theo đích](ticket-pending.csv) chia 61 đích còn thiếu thành 10 nhóm. Mỗi đích đi cùng mọi nguồn đã khai báo cho đích đó trong TAM. Vì vậy 201 dòng gồm 189 quan hệ cần kiểm tra (`pending`) và 12 quan hệ đã có trong 16 cặp (`repeat`). Chỉ tính một lần mỗi mã quan hệ khi tổng hợp độ bao phủ.

Thuật toán xét đích cần nhiều thành phần nhất trước, sau đó ưu tiên nhóm cần bổ sung ít thành phần nhất. Giới hạn 15 Deployment mỗi nhóm gồm cả witness, outsider và sentinel, chưa tính Pod thăm dò. Đây là kế hoạch cho các điểm cuối rút gọn. Chưa chạy 10 nhóm này, chưa xác nhận kết nối của ứng dụng Train Ticket đầy đủ. Việc giữ đủ nguồn theo TAM cũng chưa bảo đảm giữ đủ phụ thuộc nghiệp vụ.

Tạo lại danh sách từ `ticket-coverage.json` sau khi phát lại 16 cặp bằng lệnh dưới đây với đường dẫn đầu ra mới.

```powershell
python -m scripts.ticket_pending ticket-pending-check.csv
python -m unittest discover -s tests -p test_ticket_pending.py
```

### Đối chiếu tĩnh trước khi chạy 10 nhóm

Mỗi nhóm giữ nguyên Deployment, Service và chính sách nền tương ứng từ bộ đã cố định. Khi hai đầu của một quan hệ cùng có mặt, nhóm giữ cả quan hệ đó dù đích đã được phân cho nhóm khác. Vì vậy 201 dòng phân công trở thành 337 lượt quan hệ trên 10 TAM, tương ứng 204 mã khác nhau. Hợp với 27 mã đã thử trước đây bao phủ 216 mã về mặt thiết kế.

Mỗi nhóm thay đổi một chính sách. Nhóm lẻ xóa toàn bộ quy tắc cho phép lưu lượng vào một đích nhưng vẫn giữ loại Ingress. Nhóm chẵn thêm nguồn npg-outsider vào quy tắc hiện có. Chọn đích có nhiều quan hệ chưa thử nhất theo chiều tương ứng, nếu bằng nhau thì chọn theo tên tăng dần. Đây là mẫu có chủ đích, thiên về đích nhiều nguồn.

[Đối chiếu NP-Guard](ticket-groups.json) cho thấy cấu hình mở và cấu hình nền từng nhóm khớp kỳ vọng tĩnh. Với từng thay đổi, tập mã và chiều sai lệch dự đoán trùng với khi áp dụng cùng thay đổi lên bộ đầy đủ trong phạm vi TAM. Có 30 dự đoán thiếu quyền và 5 thừa quyền. S2 chọn 44 trong 337 lượt quan hệ, chứa đủ 35 dự đoán. Số lượt chọn chưa gồm đối chứng, thử lại hoặc xác nhận. Chưa thể suy ra độ chính xác RQ1 hoặc thời gian tiết kiệm RQ2. Cần kiểm tra riêng khả năng sẵn sàng của các dịch vụ khi thiếu phụ thuộc ngoài nhóm.

Tạo lại trong thư mục mới bằng bản netpolicy có SHA-256 ghi trong tệp kết quả.

```powershell
python -m scripts.ticket_groups $binary ticket-groups-new
python -m unittest discover -s tests -p test_ticket_groups.py
```

Gói đối chiếu cục bộ `NetPolGuard-Ticket-Groups-6280744d.zip` có SHA-256 `ac92b4792faf1301ec55eb1fce6384a3626ac74170523c8b0f648a7c14755441`. Mỗi thư mục số chứa TAM, cấu hình trước và sau thay đổi, kế hoạch S2 và trình tự kiểm thử. Các thư mục theo mã băm chứa đầu vào và kết quả NP-Guard.

### Thử nghiệm 10 nhóm trên kind

Lượt 50704350007 dừng khi ts-ui-dashboard khởi động lại liên tục. Từ cb84b31d, các nhóm có giao diện giữ đủ 68 Service gốc để hỗ trợ phân giải tên. Chỉ các Deployment trong nhóm được triển khai. Service không có Pod đích không chứng minh chức năng nghiệp vụ. Phân tích lại bằng NP-Guard cho cùng dự đoán trên 10 nhóm. Gói tĩnh cập nhật NetPolGuard-Ticket-Groups-cb84b31d.zip có SHA-256 e94bb61ac78ba540d6178026007e55ef508cfe4957c5c9b148968e712e68dec9.

[Danh sách 11 gói gốc và SHA-256](ticket-groups-artifacts.json) · [Kết quả phát lại](ticket-groups-runtime.json)

Mỗi nhóm chạy trên một cụm kind một nút riêng, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi Deployment có một bản sao, gồm ba Pod hỗ trợ trong tổng số Pod thường trực. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi 2 giây, mỗi quan hệ thử một lần với thời hạn 1 giây. Toàn ma trận chạy trước S2. Thời gian dưới đây tính theo lệnh sau thay đổi, không gồm tạo cụm, đo nền và khôi phục.

| Nhóm và lượt | Pod thường trực | Toàn ma trận (quan hệ / Pod thăm dò / giây) | S2 (cùng đơn vị) | Cùng phát hiện |
|---|---:|---:|---:|---|
| 8 · 50706332393 | 15 | 22 / 8 / 136,07 | 2 / 3 / 43,08 | r170 thừa quyền |
| 10 · 50705184278 | 14 | 16 / 5 / 75,34 | 1 / 2 / 23,03 | r149 thừa quyền |

Cả hai lượt khớp khi mở, đo nền và khôi phục. Sau khi loại trùng với 16 cặp trước, có thêm 36 mã, nâng phạm vi đã đo lên 63/216 (29,17%). Chỉ có hai ca mở rộng quyền, mỗi ca chạy một lần theo cùng thứ tự. Chưa suy rộng mức tiết kiệm, chưa gộp vào số liệu EC2.

Trong lượt 50706332393, tám nhóm dừng ở bước mở với runtimeExecuted=false. Các nhóm 1–6 đều ghi nhận sự kiện thiếu CPU. Nhóm 7 có hai dịch vụ thanh toán chưa sẵn sàng, nhóm 9 có ts-ticket-office-service khởi động lại liên tục. Chưa xác định nguyên nhân gốc của các dịch vụ này. Các lượt chưa thăm dò không được tính là kết nối bị từ chối hay sai lệch bị bỏ sót.

Giải nén từng ZIP vào thư mục trùng tên artifact, chạy từ gốc kho mã với đường dẫn đầu ra chưa tồn tại.

```powershell
python -m scripts.replay_ticket_groups replay-new.json ../ticket-group-8-50706332393-1 ../ticket-group-10-50705184278-1
```

### Chạy lại tám nhóm có bổ sung cơ sở dữ liệu

Ngày 21/12/2026, [lượt 50708995797](https://github.com/hutusnov/KLTN/actions/runs/50708995797) tại 9e1e7ae4 chạy tám cụm kind một nút riêng, mỗi nút có 2 CPU khả dụng. Phiên bản, thời hạn và thứ tự đo giống đợt trước. Mỗi nhóm bổ sung MongoDB cùng tên dịch vụ nếu có trong bộ gốc và chưa được triển khai, kèm chính sách nền tương ứng. Giữ nguyên TAM từng nhóm, 68 Service, ảnh, giới hạn CPU và cấu hình bộ nhớ. Yêu cầu CPU của container ứng dụng và cơ sở dữ liệu chuyển từ 100m xuống 35m hoặc từ 50m xuống 25m. Ba Pod hỗ trợ giữ nguyên. Hai thay đổi đồng thời nên chưa thể tách nguyên nhân riêng của việc khởi động thành công.

| Nhóm | Pod thường trực | CPU yêu cầu (m) | Quan hệ toàn bộ / S2 | Pod thăm dò toàn bộ / S2 | Giây toàn bộ / S2 | Sai lệch cùng phát hiện |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 19 | 525 | 40 / 12 | 13 / 13 | 187,67 / 107,78 | 11 |
| 2 | 19 | 525 | 42 / 2 | 13 / 3 | 182,39 / 35,01 | 1 |
| 3 | 20 | 550 | 41 / 11 | 12 / 12 | 186,48 / 104,48 | 10 |
| 4 | 18 | 500 | 49 / 2 | 13 / 3 | 240,03 / 42,96 | 1 |
| 5 | 20 | 550 | 42 / 7 | 11 / 8 | 188,16 / 76,28 | 6 |
| 6 | 20 | 550 | 36 / 2 | 10 / 3 | 179,20 / 39,02 | 1 |
| 7 | 17 | 425 | 24 / 3 | 8 / 4 | 142,71 / 52,07 | 2 |
| 9 | 16 | 400 | 25 / 2 | 8 / 3 | 109,16 / 32,02 | 1 |

Mỗi Deployment có một bản sao. Cột CPU cộng yêu cầu của Pod thường trực trong không gian tên thử nghiệm. Cả tám nhóm khớp khi mở, áp dụng chính sách nền và khôi phục. Sau thay đổi, S2 chọn 41 trong 299 lượt quan hệ chính và phát hiện cùng 30 sai lệch thiếu quyền, 3 thừa quyền như toàn ma trận. Trung vị của tám giá trị 100 × (1 − thời gian lệnh S2 / thời gian lệnh toàn ma trận) là 67,09%. Mỗi nhóm chỉ chạy một cặp, toàn ma trận luôn đi trước, không có ca không gây sai lệch. Không gộp thời gian với nhóm 8, 10 hoặc EC2.

Tính theo mã quan hệ, mười nhóm có 204 mã khác nhau. Hợp với 27 mã đã kiểm tra trong 16 cặp trước cho 216/216 mã (15 mã trùng). Đây là độ bao phủ tích lũy của các cấu hình rút gọn. Chỉ 35 mã có sai lệch trong mười nhóm này. Chưa kiểm tra đồng thời toàn bộ ứng dụng hoặc mọi dạng lỗi trên từng quan hệ.

[Dữ liệu phát lại](ticket-combined-runtime.json) · [Thống kê tám cặp và SHA-256](ticket-database-summary.json)

Giữ ZIP với tên NetPolGuard-<artifact>.zip ở thư mục gốc, giải nén vào thư mục mang tên artifact cạnh kho mã. Đối chiếu 16 cặp cũ theo phần trước. Tạo hai tệp mới bằng PowerShell.

```powershell
$dirs = Get-ChildItem ../ticket-dbgroup-*-50708995797-1 -Directory | Sort-Object Name | Select-Object -ExpandProperty FullName
python -m scripts.replay_ticket_groups combined-new.json @dirs ../ticket-group-8-50706332393-1 ../ticket-group-10-50705184278-1
python -m scripts.ticket_database_summary combined-new.json ../.. summary-new.json
```

### Đảo thứ tự đo trên tám nhóm có MongoDB bổ sung

[Lượt 50714153828](https://github.com/hutusnov/KLTN/actions/runs/50714153828) chạy S2 trước trên tám cụm mới. [Dữ liệu ghép cặp](ticket-group-order.json) lưu thời gian chưa làm tròn, sai lệch, mã phiên bản và SHA-256 của từng ZIP. Phát lại 16 lượt cho thấy 16 mã nút khác nhau, cùng cấu hình hai CPU, cùng phiên bản Kubernetes và Cilium. Trong mỗi nhóm, hai lượt có cùng TAM, chính sách, lệnh theo kế hoạch và tập quan hệ được chọn. Cả hai thứ tự đều phát hiện cùng 33 sai lệch trên tám nhóm. Đây là các ca lặp lại, không tăng số sai lệch phân biệt.

| Nhóm | Giây toàn ma trận khi chạy sau | Giây S2 khi chạy trước | Giảm khi toàn ma trận trước | Giảm khi S2 trước |
|---|---:|---:|---:|---:|
| 1 | 225,24 | 130,20 | 42,57% | 42,20% |
| 2 | 211,32 | 40,63 | 80,80% | 80,77% |
| 3 | 190,90 | 108,60 | 43,97% | 43,11% |
| 4 | 182,95 | 31,23 | 82,10% | 82,93% |
| 5 | 208,10 | 83,70 | 59,46% | 59,78% |
| 6 | 156,65 | 34,99 | 78,23% | 77,66% |
| 7 | 109,39 | 38,74 | 63,51% | 64,58% |
| 9 | 114,41 | 33,71 | 70,67% | 70,53% |

S2 nhanh hơn ở cả hai thứ tự trong 8/8 nhóm. Trung vị mức giảm lần lượt là 67,09% và 67,56%. Nếu lấy mức giảm khi S2 chạy trước trừ mức giảm khi toàn ma trận chạy trước cho từng nhóm rồi mới tính trung vị, chênh lệch là −0,08 điểm phần trăm. Đại lượng này khác hiệu hai trung vị. Khi cộng thời gian theo từng chiến lược trong mỗi nhóm rồi tính tỷ lệ giảm, trung vị của tám tỷ lệ là 67,29%. Mỗi thứ tự chỉ đo một lần trên một cụm khác nhau. Chưa thể tách ảnh hưởng của máy chạy và thời điểm đo. Kết quả áp dụng cho các thay đổi gây sai lệch đã thử, không đại diện cho ca cần xác nhận lại toàn ma trận.

```powershell
$dirs = Get-ChildItem ../ticket-dbgroup-*-50714153828-1 -Directory | Select-Object -ExpandProperty FullName
python -m scripts.ticket_group_order order-new.json .. @dirs
```

### Kiểm tra độ bao phủ từ các gói gốc

[Bảng truy vết theo mã quan hệ](ticket-archive-index.csv) tổng hợp 16 cặp ban đầu, 10 cặp theo nhóm và 8 cặp đảo thứ tự. Mỗi ô liệt kê tên các lượt đo, phân cách bằng dấu |. Cột fullPairs ghi lượt toàn ma trận, selectedPairs ghi lượt S2 chọn quan hệ, driftPairs ghi lượt toàn ma trận quan sát thấy sai lệch. Ô trống ở cột S2 nghĩa là chưa chọn quan hệ đó trong 34 cặp. Không suy ra kết quả cho quan hệ chưa được S2 đo.

| Phạm vi | Kỳ vọng cho phép | Kỳ vọng từ chối | Mã khác nhau | Lượt kể cả lặp |
|---|---:|---:|---:|---:|
| Đã thăm dò trong toàn ma trận | 148 | 68 | 216 | 838 |
| Đã được S2 chọn | 42 | 15 | 57 | 127 |
| Đã quan sát sai lệch | 34 | 8 | 42 | 82 |

Độ bao phủ 216/216 chỉ xác nhận từng quan hệ đã được đo. Có 174 quan hệ chưa từng xuất hiện sai lệch trong 34 cặp. Cả 8 quan hệ thừa quyền đều có nguồn npg-outsider, nên các ca này chưa kiểm chứng khả năng phát hiện cấp thừa quyền giữa hai dịch vụ nghiệp vụ. Các nhóm và thứ tự có số lần lặp khác nhau. Không dùng tổng lượt để suy rộng mức giảm chi phí hoặc độ chính xác RQ1.

Gói cục bộ NetPolGuard-TrainTicket-34pairs-43354940.zip chứa 19 ZIP, SHA-256 cf4134afa2a2fe02df7d432569fc9be78833701a9c31a3aa11907f1343953cf0. Giải nén lớp ngoài vào thư mục mới. Từ gốc kho mã, chạy với môi trường Python của dự án.

```powershell
Expand-Archive -LiteralPath ../../NetPolGuard-TrainTicket-34pairs-43354940.zip -DestinationPath ../ticket-34-replay
python -m scripts.ticket_archive_index ../ticket-34-replay ../ticket-34-new.csv
git diff --no-index --ignore-space-at-eol docs/experiments/ticket-archive-index.csv ../ticket-34-new.csv
```

Lệnh xác minh SHA-256 trước khi giải nén vào thư mục tạm, phát lại 34 cặp và đối chiếu các bảng kết quả. Mỗi cặp có năm giai đoạn với tổng cộng 170 mã lượt riêng biệt. Các lượt chưa qua bước sẵn sàng và sáu cặp có xác nhận tự động được lưu riêng.

### Kiểm tra bổ sung khi nguồn mang nhãn dịch vụ nghiệp vụ

[Lượt 50816191309](https://github.com/hutusnov/KLTN/actions/runs/50816191309) tại 84529347 kiểm tra giả định riêng của phòng thử nghiệm là ts-config-service và ts-station-service không được gọi trực tiếp lẫn nhau. TAM gốc không quy định hai chiều này. Không suy diễn yêu cầu cách ly từ việc thiếu quan hệ. Không đưa kết quả vào 34 cặp, 216 mã hoặc điểm RQ1 chính.

Mỗi ca dùng một cụm kind riêng (Kubernetes 1.33.0, Cilium 1.18.3), bốn Deployment ứng dụng gồm hai dịch vụ và hai MongoDB, ba Deployment hỗ trợ, mỗi Deployment một bản sao. Pod thăm dò riêng mô phỏng nguồn bằng nhãn dịch vụ. Không thực thi lệnh trong container ứng dụng. TAM thử nghiệm giữ sáu quan hệ của nhóm cơ sở dữ liệu và thêm hai quan hệ từ chối. Chính sách nền giới hạn nguồn vào mỗi dịch vụ trong nhóm. Mỗi ca thêm một bộ chọn nguồn vào một quy tắc cho phép. Mỗi quan hệ thử một lần, thời hạn 1 giây, chờ sẵn sàng tối đa 240 giây.

| Chiều mở nhầm | Cổng TCP | Toàn ma trận (giây) | S2 (giây) | Sai lệch hai cách cùng phát hiện |
|---|---:|---:|---:|---|
| station đến config | 15679 | 51,77 | 28,03 | lab-config thừa quyền |
| config đến station | 12345 | 56,56 | 31,06 | lab-station thừa quyền |

[Kết quả phát lại và SHA-256](ticket-isolation.json) cho thấy hai chiều đều kết nối được khi mở và đều bị chặn khi áp dụng chính sách nền. Sau thay đổi, cả hai cách trả mã 1. Toàn ma trận đo tám quan hệ bằng bốn Pod thăm dò và xác nhận chiều ngược lại vẫn bị chặn. S2 đo hai quan hệ bằng ba Pod thăm dò, gồm chiều mở nhầm và nguồn ngoài đến cùng đích. Chiều ngược lại nằm ngoài phạm vi S2. Sau khôi phục, cả tám quan hệ khớp. Mỗi ca chỉ chạy một lần, toàn ma trận trước, nên không dùng hai thời gian này để ước lượng mức tiết kiệm chung.

Giữ hai ZIP nguyên vẹn theo tên trong tệp kết quả, chạy từ gốc kho mã với đường dẫn đầu ra mới.

```powershell
python -m scripts.replay_ticket_isolation ../.. isolation-new.json
```

### Tách tài nguyên của 18 lượt đo theo nhóm

Theo mục 3 của đề cương (trang 3), số Pod ứng dụng được thống kê riêng với Pod hệ thống và Pod kiểm thử. [Bảng chi tiết](ticket-pod-inventory.csv) gồm 10 nhóm ban đầu đã đo thành công và 8 lượt đảo thứ tự, thuộc 34 cặp đã phát lại. Bảng không bao gồm 16 cặp đầu.

| Thành phần | Số lượng mỗi cụm | Căn cứ |
|---|---:|---|
| Service đã khai báo | 68 | Danh sách tài nguyên khi mở |
| Service có bộ chọn khớp mẫu Pod của Deployment đang chạy | 11–17 | So khớp nhãn cấu hình và kiểm tra Pod cuối lượt |
| Pod ứng dụng, kể cả cơ sở dữ liệu | 11–17 | Mỗi Deployment có một bản sao, mỗi Pod có một container |
| Pod hỗ trợ thường trực | 3 | witness, outsider và sentinel, mỗi Pod có một container |
| Pod hệ thống | 12 | 11 trong kube-system và 1 trong local-path-storage, tổng cộng 12 container |
| Pod thăm dò sau thay đổi | 5–13 khi đo toàn ma trận, 2–13 với S2 | Danh sách Pod đã thu hồi của từng lệnh |

Số container lấy từ cột READY của ảnh chụp cuối lượt, không tính container khởi tạo. Bộ chọn khớp nhãn chưa chứng minh dịch vụ hoạt động đúng về nghiệp vụ. Tổng số Pod thăm dò được tạo và thu hồi sau thay đổi là 189 với toàn ma trận và 103 với S2 trong 18 lượt. Đây là số tích lũy, không phải số Pod đồng thời. Không cộng Pod hỗ trợ và Pod hệ thống để xếp quy mô ứng dụng. Không nhóm nào đạt mức 25–35 hoặc 50–80 Pod ứng dụng.

Tái lập bằng 19 gói ZIP đã giải nén lớp ngoài ở phần trên. Đầu vào gồm pods.txt, opened.json, tam.json và bằng chứng thu hồi từng giai đoạn. Dùng đường dẫn đầu ra mới.

```powershell
python -m scripts.ticket_pod_inventory ../ticket-34-replay inventory-new.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-pod-inventory.csv inventory-new.csv
```

### Thay đổi số bản sao giao diện ở ba quy mô

Đây là đợt riêng sau 34 cặp trên. Cấu hình rút gọn gồm sáu Deployment ứng dụng. Giữ một bản sao cho từng dịch vụ quản trị, cấu hình, nhà ga và hai MongoDB. Chỉ tăng ts-ui-dashboard lên 5, 20 và 45 bản sao. Mỗi Pod có một container. Giao diện yêu cầu 5m CPU, 32 MiB bộ nhớ mỗi bản sao ở cả ba mức, giữ giới hạn 500m và 500 MiB. Mỗi cụm kind một nút có 2 CPU, 12 Pod hệ thống và 3 Pod hỗ trợ. Cụm 50 Pod ứng dụng nâng giới hạn Pod của kubelet từ 110 lên 130 để đủ 115 vị trí khi chạy toàn ma trận. Không thay đổi TAM 13 quan hệ hoặc chính sách giữa ba mức. Sáu dịch vụ của cấu hình rút gọn không đại diện cho triển khai đồng thời toàn bộ Train Ticket.

[Lượt 10 và 25 Pod](https://github.com/hutusnov/KLTN/actions/runs/50819665247) và [lượt 50 Pod](https://github.com/hutusnov/KLTN/actions/runs/50826126451) dùng Kubernetes 1.33.0 và Cilium 1.18.3. Ca peer-mismatch làm sai bộ chọn nguồn ở chính sách vào ts-admin-basic-info-service. Kỳ vọng sơ bộ là thiếu quyền từ giao diện đến dịch vụ quản trị qua TCP 18767 (r110). Thử một lần mỗi cặp Pod, thời hạn 1 giây, chờ sẵn sàng tối đa 240 giây.

| Pod ứng dụng | Bản sao giao diện | Lần thử chính | Pod thăm dò | Thời gian lệnh (giây) | Mức giảm thời gian |
|---:|---:|---:|---:|---:|---:|
| 10 | 5 | 29 / 6 | 10 / 7 | 128,26 / 58,25 | 54,58% |
| 25 | 20 | 89 / 21 | 25 / 22 | 399,85 / 193,24 | 51,67% |
| 50 | 45 | 189 / 46 | 50 / 47 | 789,70 / 406,50 | 48,52% |

Mỗi ô ghép ghi toàn ma trận trước, S2 sau. Cả hai chiến lược ghi nhận duy nhất r110 thiếu quyền. Từng bản sao giao diện có Pod thăm dò riêng. Cả 5, 20 và 45 đường tương ứng đều kết nối được khi mở, khi áp dụng cấu hình nền và sau khôi phục, đều bị chặn sau thay đổi. Đây là một quan hệ sai lệch lặp trên nhiều bản sao. S2 luôn chọn hai quan hệ r110 và r150, nhưng vẫn phải tạo Pod thăm dò cho mọi bản sao giao diện. Mỗi mức chỉ đo một cặp theo cùng thứ tự. Không suy rộng xu hướng thời gian sang các lỗi, cách phân bố bản sao hoặc cụm khác.

[Dữ liệu và SHA-256 của ba ZIP](ticket-scale.json) gồm thông số nút, phiên bản, thời gian, số phép thử và số Pod thăm dò của năm giai đoạn. Đặt các ZIP theo tên trong trường archive ở thư mục gốc của không gian làm việc. Chạy từ kho mã với đường dẫn đầu ra mới.

```powershell
python -m scripts.replay_ticket_scale ../.. scale-new.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-scale.json scale-new.json
```

### Phần thời gian tiết kiệm được khi tăng số bản sao

[Phân rã thời gian của 15 lệnh](ticket-scale-times.json) dùng cùng ba gói dữ liệu ở trên. Bảng chỉ so sánh hai lệnh sau thay đổi. Trong từng ô ghép, giá trị trước là toàn ma trận, giá trị sau là S2. Đơn vị thời gian là giây.

| Pod ứng dụng | Chuẩn bị | Thăm dò | Thu hồi | Giảm thời gian thăm dò | Giảm thời gian toàn lệnh |
|---|---:|---:|---:|---:|---:|
| 10 | 10,19 / 9,58 | 84,57 / 23,97 | 29,81 / 20,79 | 71,65% | 54,58% |
| 25 | 33,06 / 33,39 | 283,73 / 85,93 | 74,96 / 66,16 | 69,72% | 51,67% |
| 50 | 74,85 / 80,60 | 551,54 / 172,19 | 150,91 / 141,61 | 68,78% | 48,52% |

Chuẩn bị gồm kiểm tra sẵn sàng, kiểm tra trước khi chạy, tạo Pod thăm dò và chờ chính sách có hiệu lực. Cửa sổ thăm dò gồm cả đối chứng. Toàn lệnh còn có kiểm tra ổn định, dựng OAM, so sánh và phần thời gian ngoài các giai đoạn đã ghi. Không cộng thêm thời gian bên trong hàm thăm dò vào cửa sổ bao quanh nó. Thời gian lệnh không bao gồm tạo cụm, triển khai ứng dụng hoặc khôi phục. Xem [các mốc đo](../../src/netpolguard/runtime/dedicated.py) và [bước đối chiếu OAM](../../src/netpolguard/runtime/runner.py).

Ở 50 Pod ứng dụng, S2 chỉ cần 46/189 lần thử chính nhưng vẫn tạo 47/50 Pod thăm dò do phải đại diện đủ 45 bản sao giao diện. Thu hồi chiếm 34,84% thời gian lệnh S2. Chênh lệch thời gian thu hồi chỉ khoảng 9,29 giây trong khi chênh lệch thời gian thăm dò là 379,36 giây, tính trước khi làm tròn. Kết quả này mô tả ca r110, chưa đủ để kết luận hiệu quả luôn giảm theo quy mô.

```powershell
python -m scripts.ticket_scale_times ../.. scale-times-new.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-scale-times.json scale-times-new.json
```

### Vì sao giảm số lần thử nhưng vẫn có thể chậm hơn?

Trong [sáu cặp đo có xác nhận tự động](ticket-confirmation-orders.json), hai lượt price-wide phát hiện thiếu quyền ngay ở S2 (mã 1). Bốn lượt đối chứng không có cảnh báo trong phạm vi chọn lọc nên trả mã 3 và phải xác nhận bằng toàn ma trận trước khi cho qua. Tổng số lần thử chính giảm từ 86 xuống 70 nhưng tổng thời gian lệnh tăng từ 452,04 lên 476,04 giây (5,31%). Số đo này bao gồm bước xác nhận, không bao gồm thời gian tạo cụm. Sáu cặp này khác với tám nhóm có lỗi được đo theo hai thứ tự ở trên.

[Phân tích độ nhạy](ticket-confirmation-mix.json) lấy trung bình hai thứ tự cho từng ca. Giả sử thời gian của mỗi loại ca giữ nguyên và hai dạng đối chứng xuất hiện ngang nhau. Gọi p là tỷ trọng lượt giống price-wide, dừng ngay sau khi S2 phát hiện sai lệch. Nếu một lượt như vậy tiết kiệm A và một lượt đối chứng tốn thêm B, mức tiết kiệm trung bình là p × A − (1 − p) × B. Mức hòa vốn là B / (A + B).

| Chỉ số | Tiết kiệm khi phát hiện ngay | Tăng thêm khi cần xác nhận | Tỷ trọng hòa vốn ước tính |
|---|---:|---:|---:|
| Lần thử chính | 13 | 2,5 | 16,13% |
| Thời gian lệnh | 46,34 giây | 29,17 giây | 38,63% |

Trong đợt đo, p = 2/6, nằm giữa hai ngưỡng. Vì vậy số lần thử giảm nhưng thời gian trung bình tăng 4 giây mỗi lượt. Nếu chỉ xét một dạng đối chứng, ngưỡng thời gian lần lượt là 34,71% cho equivalent-peer và 42,11% cho price-equivalent. Đây là hai kịch bản giả định, không phải khoảng tin cậy. Ba ca có phạm vi TAM khác nhau và được chọn có chủ đích. Không dùng ngưỡng này làm quy tắc chọn chiến lược cho EC2 hay ước lượng tỷ lệ lỗi trong dự án thực tế.

~~~powershell
python -m scripts.ticket_confirmation_mix ../../NetPolGuard-TrainTicket-47pairs-a47ae028.zip mix-new.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-confirmation-mix.json mix-new.json
~~~

### RQ2 khi tính cả ba bước kiểm tra chung

[Ước tính từ ba gói gốc](ticket-shared-controls.json) trả lời câu hỏi mức giảm còn bao nhiêu nếu mỗi chiến lược đều phải kiểm tra kết nối ban đầu, kiểm tra chính sách nền và xác nhận sau khôi phục. Gọi tổng thời gian ba lệnh này là C, thời gian hai lệnh sau thay đổi là F (toàn ma trận) và S (S2). Mỗi nhánh giả định chỉ chạy một chiến lược sau thay đổi. Mức giảm ước tính bằng 100 × (F − S)/(C + F). Không cộng cả F và S vào cùng một nhánh.

| Pod ứng dụng | C (giây) | C + F (giây) | C + S (giây) | Giảm riêng lệnh sau thay đổi | Giảm khi tính ba bước chung |
|---:|---:|---:|---:|---:|---:|
| 10 | 443,11 | 571,37 | 501,36 | 54,58% | 12,25% |
| 25 | 1.206,90 | 1.606,75 | 1.400,14 | 51,67% | 12,86% |
| 50 | 2.222,95 | 3.012,65 | 2.629,45 | 48,52% | 12,72% |

Ở 50 Pod, chênh lệch vẫn là 383,20 giây. Tỷ lệ giảm nhỏ hơn vì ba bước chung chiếm phần lớn thời gian. Tổng từng nhánh là ước tính giữ nguyên thời gian ba bước chung từ cùng một lượt đo. Mỗi quy mô chỉ có một cặp, toàn ma trận chạy trước. Phép tính không bao gồm tạo cụm, triển khai ứng dụng, áp dụng chính sách và các bước CI ngoài lệnh. Cả hai chiến lược cùng phát hiện thiếu quyền r110. Không áp dụng phép tính này cho ca S2 cần xác nhận bằng toàn ma trận.

Tái lập từ ba tệp ZIP đã nêu bằng `python -m scripts.ticket_shared_controls ../.. shared-local.json`. So sánh với `docs/experiments/ticket-shared-controls.json`. Đây là phân tích bổ sung về phạm vi tính thời gian, không thay đổi chỉ số RQ2 đã quy định.

### Kiểm tra thứ tự đo và phiên bản

Cả ba cặp r110 đã lưu đều chạy toàn ma trận trước. Hai cụm 10 và 25 Pod dùng phiên bản 321dd2ff và giới hạn 110 Pod mỗi nút. Cụm 50 Pod dùng phiên bản 1ff3023c và giới hạn 130 Pod. Giới hạn này lấy từ trạng thái nút, không phải số Pod đang chạy. Hai phiên bản có cùng mã trong src nhưng khác quy trình chạy và tập quy mô hỗ trợ. Không quy toàn bộ chênh lệch thời gian cho số bản sao.

Khi đo lặp, dùng cùng phiên bản cho cả ba quy mô. Mỗi quy mô cần chạy cả hai thứ tự, giữ nguyên giới hạn Pod và tài nguyên cấp phát giữa các lần lặp ở cùng quy mô. Ghi rõ thứ tự dự kiến trước khi chạy. Mỗi lượt có một gói riêng. Lưu cả ca thiếu dữ liệu cùng lý do, không thay bằng kết quả đạt. Tách số cặp hợp lệ khỏi số cặp có phát hiện đúng. Không dùng ba lượt cũ thay cho một đợt cân bằng.

Để kiểm tra lại dữ liệu cũ, đặt bản sao [danh sách gói](ticket-scale-archives.json) cạnh ba tệp ZIP rồi chạy từ kho mã với PYTHONPATH gồm src và thư mục gốc.

~~~powershell
python -m scripts.ticket_scale_repeats ../../ticket-scale-archives.json repeats-local.json
~~~

Chương trình kiểm tra mã băm, thứ tự thời gian, nhật ký thăm dò, danh tính bản sao và khôi phục. Kết quả nhóm theo phiên bản, quy mô và chiến lược chạy trước. Trường balanced chỉ cho biết có cùng số lượt cho cả sáu tổ hợp trong một phiên bản. Cả hai phiên bản cũ đều có balanced=false. Khi phát hiện sai khác giữa hai chiến lược, đọc comparison của từng cặp. Không loại cặp chỉ vì S2 không phát hiện được lỗi hoặc tốn nhiều thời gian hơn toàn ma trận.

### Theo dõi các lượt đo mới

Tạo kế hoạch trước khi đo trên đúng phiên bản đã đẩy lên kho. Ví dụ sau tạo hai vòng, mỗi vòng sáu cặp. Vòng chẵn đảo thứ tự hai cặp ở mỗi quy mô. Mỗi cặp vẫn gồm một lần chạy toàn ma trận và một lần chạy S2.

~~~powershell
python -m scripts.ticket_scale_ledger --plan (git rev-parse HEAD) 2 plan.json
Copy-Item plan.json attempts.json
# Cập nhật attempts.json sau từng lượt
python -m scripts.ticket_scale_ledger attempts.json ledger.json
~~~

Giữ nguyên plan.json. Trong attempts.json, thay reason của mỗi lượt đã có dữ liệu bằng archive (đường dẫn ZIP tính từ thư mục chứa phiếu) và sha256. Nếu thiếu gói, ghi nguyên nhân vào reason. Giữ lại lượt thất bại, lập phiếu riêng khi đo lại. Chọn tên đầu ra mới cho mỗi lần tổng hợp.

Trường complete chỉ xác nhận đủ bằng chứng kiểm tra được. Khi thiếu gói, sai mã băm hoặc trùng lượt, lệnh lưu báo cáo rồi trả mã lỗi. Đọc comparison của từng cặp để đánh giá sai lệch bị bỏ sót. Không tính lượt thiếu dữ liệu là kết quả khớp.

Trong byScaleAndOrder, đọc riêng từng quy mô và chiến lược chạy trước. Hai trung vị được tính từ tỷ lệ giảm của từng cặp, lần lượt cho lệnh sau thay đổi và ước tính có ba lệnh chung. Khi complete là false, các nhóm hiện có chỉ dùng để rà soát dữ liệu.

Mỗi cảnh báo toàn ma trận được xếp vào một trong ba nhóm gồm S2 phát hiện đúng chiều (sameDirection), phát hiện ngược chiều (wrongDirection) hoặc không báo (missing). Tỷ lệ phát hiện đúng chiều bằng tổng số lượt đúng chiều chia tổng số cảnh báo toàn ma trận trong nhóm. Nếu mẫu số bằng 0, kết quả là null. Cảnh báo chỉ có ở S2 (selectedOnly) cần đối chiếu thêm với nhãn tham chiếu trước khi kết luận báo nhầm.
