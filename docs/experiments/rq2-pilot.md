# Thử nghiệm ngoại tuyến S2 trên 16 đích khác

**Câu hỏi.** Khi thay đổi chính sách Ingress ở các đích khác hai dịch vụ đã đo, có quan hệ nào mà mô hình dự đoán thay đổi quyền nhưng S2 bỏ qua không?

[Thuật toán S2](../../src/netpolguard/probe_planner/relation_pilot.py) được chốt ở commit 8071e79d trước khi sinh các ca này. Với chính sách Ingress, S2 lấy hợp các đích khớp bộ chọn cũ hoặc mới trong namespace của chính sách. Với Egress, S2 xét nguồn tương tự. Khi có nhiều thay đổi, S2 hợp các tập quan hệ. TAM thay đổi, thiếu Deployment, thay đổi tài nguyên ngoài NetworkPolicy hoặc bộ chọn đích ngoài matchLabels sẽ dẫn đến chọn toàn ma trận. Tập rỗng không đưa ra kết luận CI.

## Dữ liệu và phép so sánh

[Chương trình tạo ca](../../scripts/rq2_extended_pilot.py) loại app-teastore-auth và app-adservice khỏi tập đích bị sửa. Với mỗi chính sách còn lại, tạo riêng ba thay đổi từ cùng bản nền.

- **missing-rule** xóa quy tắc Ingress duy nhất, giữ chính sách để xét nguy cơ thiếu quyền.
- **extra-peer** thêm nguồn có nhãn npg-helper=npg-outsider để xét nguy cơ thừa quyền.
- **duplicate-peer** lặp lại nguồn đã được phép nhằm tạo đối chứng thay đổi cấu hình nhưng giữ nguyên tập nguồn.

Có 6 đích TeaStore và 10 đích Online Boutique. Hai quy mô dùng lại 48 thay đổi, tạo 96 dòng trong [bảng đối chiếu](rq2-pilot.csv). Mã băm afterSha256 tính trên danh sách chính sách ứng dụng sau thay đổi. Mô hình sử dụng nhãn mẫu Pod của Deployment và các chính sách đối chứng. Số lần thử chính dự kiến bằng tổng tích số bản sao nguồn và đích của các quan hệ được chọn.

| Quy mô | S0 toàn ma trận | S1 theo namespace | S2 theo quan hệ | Giảm dự kiến S2 so với S0 |
|---|---:|---:|---:|---:|
| Nhỏ | 3.984 | 1.818 | 225 | 94,35% |
| Vừa | 22.704 | 9.918 | 1.275 | 94,38% |

Trên mỗi quy mô, [bộ diễn giải chính sách](../../src/netpolguard/mutations/model.py) dự đoán 44 lượt quan hệ đổi quyền trong 31 ca. S2 chọn đủ 44 lượt. Trong 17 ca không đổi quyền theo mô hình có 16 đối chứng và một ca xóa quy tắc của teastore-webui. [TAM TeaStore](../../benchmarks/extended-candidates-v2/teastore/tam.json) chỉ khai báo r021 từ npg-outsider đến teastore-webui TCP/8080 với kỳ vọng từ chối. Không có quan hệ cho phép đến đích này để phát hiện mất quyền. Cần xác nhận nhu cầu nghiệp vụ trước khi thêm quan hệ vào TAM.

## Giới hạn và cách tái lập

Cả hai phương pháp dùng chung nhãn và giả định cấu hình. Kết quả chỉ là kiểm tra tính nhất quán trên mô hình, chưa có nhãn độc lập hoặc quan sát thực thi. 48 ca là biến thể của ba phép thay đổi trên cùng hai ứng dụng, chưa kiểm chứng Egress trên cụm, thay đổi liên namespace hoặc nhãn Pod biến động. Không cộng vào 180 cặp EC2. Không suy ra thời gian giảm từ số lần thử. Kết quả trong bảng này đến từ mô phỏng. Phiên bản sau đã tích hợp S2 vào dòng lệnh và có [ba vòng đo với 18 ca khác](s2-coverage.md).

Từ gốc kho mã với các phụ thuộc dự án đã cài, chọn đường dẫn CSV chưa tồn tại.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_extended_pilot rq2-pilot-local.csv
python -m unittest discover -s tests -p 'test_relation_pilot.py'
~~~

Bước kiểm chứng thực thi cần chọn trước các đích có nhiều nguồn, một đối chứng, một trường hợp xóa chính sách và một trường hợp đổi đích. Kiểm tra nền, đối chiếu cả ba chiến lược trên cùng trạng thái và khôi phục sau từng ca. Giữ nguyên TAM khi so sánh, lưu phiên bản riêng nếu bổ sung ý định kết nối.

## Train Ticket, kiểm tra ngoại tuyến ngày 16/12/2026 (UTC+7)

Dữ liệu gốc tại commit 61d91a4a, thư mục benchmarks/applications/train-ticket/generated, TAM s4-candidate-1. Dùng phiên bản chương trình đi cùng [bảng kết quả](train-ticket-static.csv). Mỗi lần chỉ sửa một trong 68 chính sách Ingress, giữ nguyên nhãn, mỗi Deployment một bản sao. Bộ diễn giải tĩnh đã đối chiếu cấu hình nền với 216 quan hệ TAM trước khi sửa. Không có cụm, phiên bản CNI, thời gian chờ hay lần thử lại trong phép tính này.

| Thay đổi | Số ca | Ca có sai lệch theo mô hình | Lượt quan hệ sai lệch | S2 bỏ sót |
|---|---:|---:|---:|---:|
| Xóa quy tắc cho phép | 68 | 61 | 148 thiếu quyền | 0 |
| Thêm nguồn npg-outsider | 68 | 68 | 68 thừa quyền | 0 |
| Lặp nguồn đã được phép | 68 | 0 | 0 | 0 |

Trong 204 kế hoạch, toàn ma trận và S1 đều chọn 44.064 lượt quan hệ vì ứng dụng nằm trong một không gian tên. S2 chọn 648 lượt, từ 1 đến 12 mỗi ca. Mức giảm 98,53% chỉ phản ánh số lượt dự kiến khi mỗi thay đổi giới hạn ở một đích. Không suy ra mức giảm thời gian hoặc độ chính xác thực thi. Không gộp với 180 cặp EC2.

TAM có 148 quan hệ cho phép đến 61 đích. Cả 68 quan hệ từ chối đều xuất phát từ cùng một nguồn npg-outsider. Bảy đích chỉ được kiểm tra chiều từ chối gồm rabbitmq, ts-auth-mongo, ts-delivery-service, ts-ticket-office-mongo, ts-ui-dashboard, ts-user-mongo và ts-voucher-mysql. Ví dụ, khi xóa quy tắc cho phép vào rabbitmq, r149 vẫn kỳ vọng từ chối TCP/5672 từ npg-outsider. Ngay cả toàn ma trận cũng không kiểm tra được việc một nguồn hợp lệ mất quyền tại đích này. Cần xác minh nhu cầu truy cập của từng nguồn trước khi bổ sung TAM.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_extended_pilot --train-ticket train-ticket-check.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/train-ticket-static.csv train-ticket-check.csv
python -m unittest discover -s tests -p test_relation_pilot.py
~~~

### Độ nhạy theo phạm vi TAM, 16/12/2026 (UTC+7)

Giữ nguyên dữ liệu của commit 5fda6726 và đối chiếu từng cặp theo tên chính sách, phép sửa và SHA-256 của cấu hình sau sửa. Cả 204 cặp trùng khớp. [Danh sách đề nghị](train-ticket-review.json) ghi đường dẫn và dòng trong Train Ticket v0.2.1 tại commit 350f62000e6658e0e543730580c599d8558253e7. Ghép upstream với sourceFile hoặc manifest để tra cứu. Bản s4-review-225 nối thêm r217–r225 trong bộ nhớ, giữ nguyên toàn bộ mã cũ. Các quan hệ này cần người phụ trách xác nhận ý định trước khi sử dụng làm chuẩn.

- r217–r221 từ các dịch vụ food, notification, preserve-other, preserve và delivery đến RabbitMQ qua TCP/5672. Cấu hình Spring tham chiếu hai biến môi trường được gán trong Deployment.
- r222–r223 từ auth và user đến MongoDB tương ứng qua TCP/27017. Hai tệp application.yaml nằm ngoài điều kiện application.yml của bộ trích xuất cũ.
- r224 từ ticket-office đến MongoDB theo [chuỗi kết nối](https://github.com/FudanSELab/train-ticket/blob/350f62000e6658e0e543730580c599d8558253e7/ts-ticket-office-service/bin/db.js#L8) và cổng Service 27017. Chuỗi kết nối không ghi cổng, cần kiểm tra khi chạy.
- r225 từ voucher đến MySQL theo [cấu hình máy chủ và cổng 3306](https://github.com/FudanSELab/train-ticket/blob/350f62000e6658e0e543730580c599d8558253e7/ts-voucher-service/server.py#L29-L30).

| Phiên bản | Đích có nguồn được phép | Ca có sai lệch mô phỏng | Lượt sai lệch | Lượt S2 chọn |
|---|---:|---:|---:|---:|
| Gốc | 61/68 | 129/204 | 216 | 648 |
| [Đề nghị](train-ticket-review.csv) | 66/68 | 134/204 | 225 | 675 |

Năm ca tăng thêm đều là xóa quy tắc. Riêng RabbitMQ đóng góp năm quan hệ trong một ca. Cả hai lần S2 chọn đủ các quan hệ có sai lệch theo mô hình. Chênh lệch đến từ phạm vi TAM, chưa chứng minh thuật toán chính xác hơn. Với ts-delivery-service và ts-ui-dashboard, chưa xác định được nguồn nội bộ cần truy cập từ dữ liệu đã rà. Cần phân biệt kết nối đi tới hàng đợi và truy cập từ bên ngoài với kết nối đến từ một dịch vụ trong TAM.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_extended_pilot --train-ticket-review review-local.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/train-ticket-review.csv review-local.csv
python -m unittest discover -s tests -p test_relation_pilot.py
~~~

## Phản ví dụ với nhãn phiên bản Pod

Trong OAM TeaStore của vòng nhỏ đầu tiên, Pod đích của r010 có nhãn pod-template-hash=97f6d4fd7. Mẫu Deployment dùng để lập kế hoạch thiếu nhãn này. Nhóm dùng giá trị quan sát được để dựng một ca mô phỏng riêng trên cấu hình TeaStore. Hai thay đổi đồng thời gồm xóa quy tắc cho phép vào cơ sở dữ liệu và thêm quy tắc cho phép nguồn npg-outsider kết nối TCP 8080 tới các Pod mang nhãn phiên bản trên.

| Phép đối chiếu | Kết quả |
|---|---|
| Mô hình chính sách với nhãn bổ sung trên teastore-auth | r005 chuyển từ cho phép sang từ chối, r015 chuyển từ từ chối sang cho phép |
| Kế hoạch S2 tại b420501b | Chọn r005 và r016, bỏ qua r015 |
| Kế hoạch sau sửa | Chọn 21/21 quan hệ TeaStore với lý do runtime-revision-selector |

S2 kiểm tra bộ chọn đích của chính sách ở cả phiên bản cũ và mới. Nếu bộ chọn dùng pod-template-hash trong không gian tên có đối tượng thuộc TAM, chương trình chuyển sang toàn ma trận của TAM đó. Phép kiểm tra này chỉ xử lý nhãn đã nêu. Các nhãn khác do môi trường bổ sung vẫn có thể gây khác biệt giữa cấu hình và Pod đang chạy.

Chạy với PYTHONPATH=src bằng lệnh sau.

```text
python -m unittest discover -s tests -p test_relation_pilot.py -k revision_selector
```

Kiểm thử bao gồm chiều thêm và xóa chính sách, cùng trường hợp bộ chọn thuộc không gian tên khác. Khi lập lại kế hoạch cho 18 ca nhỏ cũ, mỗi ca vẫn chọn hai quan hệ trên hai ứng dụng. Không thay đổi số liệu lịch sử. Phản ví dụ chưa được chạy trên cụm và không thuộc tập 18 ca.


## Lịch đo mở rộng trên cụm đơn nút

Hai cấu hình riêng `extended-small` và `extended-medium` dùng lại 16 đích, mỗi đích ba thay đổi. Mỗi cấu hình có một vòng thăm dò gồm 48 cặp, đánh số từ 0 đến 47. Trong từng ứng dụng và từng dạng thay đổi, một nửa số cặp chạy toàn ma trận trước. Mỗi ca chỉ chạy một thứ tự. Không dùng vòng thăm dò này để ước lượng độ ổn định hoặc thay thế năm vòng của bộ 18 ca.

Mục tiêu là kiểm tra khả năng phát hiện sai lệch ngoài hai dịch vụ đích ban đầu. Tập quan hệ dự kiến được chọn gồm đúng 44 quan hệ chưa được chọn trong [ba vòng nhỏ](s2-coverage.md). Đây là độ phủ của kế hoạch. Số lượt thay đổi quyền theo mô hình không đồng nghĩa với số quan hệ riêng biệt có thay đổi quyền. Giữ nguyên TAM, kiểm tra cả ca không thay đổi quyền và đối chiếu kết quả quan sát theo từng quan hệ với toàn ma trận. Ghi riêng sai lệch bị bỏ sót, bất đồng trên quan hệ đã thử và ca chưa đủ bằng chứng.

Chuẩn bị ngoại tuyến tại thư mục gốc dự án, không cần kết nối cụm. Chương trình kiểm tra mã băm bộ chính sách sau mỗi thay đổi, danh sách quan hệ và chi phí dự kiến theo bảng đã lưu.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.prepare_s2 extended-small plan-extra-small
python -m scripts.prepare_s2 extended-medium plan-extra-medium
python -m unittest discover -s tests -p 'test_s2_destinations.py'
```

Khi có cụm thử nghiệm riêng đã chuẩn bị đúng cấu hình theo [quy trình S2](rq2-s2-block.md), có thể chạy một ca đầu tiên như dưới đây. Chỉ chạy khi đã xác nhận cụm thử nghiệm và được phép thay đổi chính sách. Lệnh không tạo máy. Dùng thư mục đích mới cho từng đợt.

```powershell
python -m scripts.run_s2_block extended-small extra-small-00 --context $LabContext --kubeconfig $LabConfig --round 1 --offset 0 --count 1 --execute-isolated-lab
python -m scripts.summarize_s2 extended-small partial-extra-small.json extra-small-00
```

Kiểm tra ba lần đo nền, cả hai nhánh và lần khôi phục trước khi tiếp tục. Sau ca đầu, bắt đầu từ vị trí 1. Khi tổng hợp, liệt kê các thư mục đợt cùng cấu hình và môi trường, không lặp vị trí. Chỉ báo cáo đủ vòng khi `scheduleComplete` bằng `true`. Không dùng bảng xác minh 18 ca hoặc gộp hai bộ dữ liệu. Hiện chưa có kết quả thực thi cho lịch 48 ca.

## Chọn ca kiểm tra 44 quan hệ còn lại

[Bảng tra](s2-relation-map.csv) nối từng quan hệ chưa được S2 chọn trong [năm vòng nhỏ](s2-coverage.md) với vị trí thay đổi quyền dự kiến trong lịch mở rộng. Mỗi quy mô có 44 dòng, cùng mã quan hệ được lặp lại ở hai quy mô. Một ca có thể làm thay đổi nhiều quan hệ. Hai ca không có sai lệch dự kiến không nhất thiết có cùng nguyên nhân. Chẳng hạn, lặp nguồn đã được phép giữ nguyên quyền, còn xóa quy tắc không nhất thiết làm đổi quyền trong phạm vi TAM.

Đề xuất ưu tiên hai nhóm sau khi đã xác minh ca đầu của lịch. Giữ nguyên vị trí và thứ tự hai chiến lược trong từng ca.

| Ứng dụng | Đích | Đối chứng lặp nguồn | Thêm nguồn | Xóa quy tắc |
|---|---|---:|---:|---:|
| Online Boutique | productcatalogservice | 18 | 19 | 20 |
| TeaStore | teastore-recommender | 39 | 40 | 41 |

Mỗi hàng tương ứng một đợt với offset bằng vị trí đầu và count bằng 3. Sáu ca cân bằng thứ tự chạy và dự kiến gây năm lượt thiếu quyền, hai lượt thừa quyền trên bảy quan hệ mới. Hai ca đối chứng không gây sai lệch dự kiến nên không có dòng riêng trong bảng tra. Ở vị trí 41, cần đối chiếu riêng r008 giữa hai nhánh vì [NP-Guard loại quan hệ tự kết nối](npguard-comparison.md). Không suy rộng kết quả sáu ca được chọn có chủ đích cho cả lịch. Khi chạy tiếp, loại các vị trí đã xác minh để tránh trùng cặp.

Tái lập từ thư mục gốc với PYTHONPATH như trên.

~~~powershell
python -m scripts.s2_relation_map relation-map-local.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-relation-map.csv relation-map-local.csv
python -m unittest discover -s tests -p 'test_s2_relation_map.py'
~~~

## Đọc kết quả sau khi đo

Với extended-small và extended-medium, [chương trình tổng hợp](../../scripts/summarize_s2.py) giữ toàn ma trận làm tham chiếu trong overall. Phần diagnostic.comparisons đối chiếu riêng từng ca đã xác minh với [dự đoán tĩnh](rq2-pilot.csv). Công cụ tính lại dự đoán, kiểm tra tập sai lệch với bảng đã lưu và kiểm tra mã băm các chính sách ứng dụng sau thay đổi. Nếu chỉ chạy một phần lịch, xem missing trước khi diễn giải.

Trong 48 ca mỗi quy mô, mô hình dự kiến 31 ca có sai lệch và 17 ca giữ nguyên quyền trong TAM. Một ca có thể làm đổi nhiều quan hệ. Với ca không có sai lệch dự kiến, xem fp của từng chiến lược để biết số cảnh báo ngoài dự kiến. Với ca có sai lệch, xem predictedDrift, missedByBoth (cả hai cùng không báo), skippedPositives (S2 không chọn) và wrongDirection (có cảnh báo nhưng sai chiều). Số tp tính phát hiện có sai lệch, kể cả sai chiều. Không cộng thêm wrongDirection vào tp. Các quan hệ S2 chưa thử không được tính là khớp.

[Kiểm thử mô phỏng](../../tests/test_s2_destinations.py) bao gồm báo sai ở ca đối chứng, bỏ sót chung và sai chiều. Mô hình tĩnh chưa qua hai lượt rà soát độc lập nên mainEvaluationEligible vẫn là false. Không dùng phần này để kết luận độ chính xác chính thức của RQ1.

## Đối chiếu với hai ca riêng trên kind

[Bảng theo 44 quan hệ](s2-extended-evidence.csv) tách dự đoán của từng thay đổi khỏi quan sát khi xóa quy tắc. NP-Guard đối chiếu được 43 sai lệch, ngoại trừ teastore/r008 tự kết nối. Hai ca xóa quy tắc tại [teastore-recommender](tea-recommender-runtime.json) và [productcatalogservice](catalog-runtime.json) kiểm tra 7 quan hệ bằng S2. Cả hai chiến lược ghi nhận 5 quan hệ thiếu quyền và 2 quan hệ vẫn khớp. Hai quan hệ khớp được dự đoán thừa quyền trong một thay đổi khác là thêm nguồn được phép. Không dùng chúng làm bằng chứng đã thử thay đổi đó. 37 quan hệ còn lại nằm ngoài phạm vi S2 của hai ca này. Hai ca riêng không thay thế lịch 48 ca.

Tái lập bằng `python -m scripts.s2_extended_evidence local-coverage.csv` rồi so sánh với bảng trên.

## Chạy riêng một ca trên kind

Lệnh `--case` nhận một trong 48 khóa thuộc extended-small. Ghép tên ứng dụng, cột target và cột mutation trong rq2-pilot.csv bằng dấu gạch chéo. Không dùng đồng thời với `--catalog`. Để kiểm tra toàn bộ đầu vào mà không truy cập cụm, đặt PYTHONPATH như trên rồi chạy lệnh sau.

~~~powershell
python -m unittest discover -s tests -p test_extended_trial.py
~~~

Ví dụ dưới đây dùng một cụm kind tạm riêng có đúng một nút npg-synthetic-control-plane, Cilium sẵn sàng, chưa có NetworkPolicy hoặc không gian tên ứng dụng. Chỉ dùng tệp cấu hình của cụm tạm đó. Mỗi ca cần thư mục mới và cụm sạch. Lệnh đầu triển khai ứng dụng và thực hiện phép đo. Lệnh sau chỉ đọc lại bằng chứng.

~~~powershell
$key = 'teastore/app-teastore-db/extra-peer'
python -m scripts.tea_recommender_trial evidence-db-extra ./kind-lab.yaml --case $key
if ($LASTEXITCODE) { throw 'Trial incomplete' }
python -m scripts.tea_recommender_trial evidence-db-extra --case $key
~~~

Chương trình thử kết nối khi chưa hạn chế, kiểm tra cấu hình nền, áp dụng thay đổi rồi chạy S2 trước toàn ma trận. Sau đó chương trình khôi phục chính sách và đo lại. Lưu cả thư mục và thông tin phiên bản cụm trước khi thu hồi cụm tạm. Nếu phép đo gián đoạn, giữ nguyên dữ liệu và không tính cặp đó. Khi đọc verified.json, đối chiếu predictionMatches với comparison.referenceDrift, selectedDrift và untested. Tập dự đoán không thay thế quan sát. Không gộp thời gian các ca một ứng dụng chạy S2 trước với lịch EC2 hai ứng dụng cân bằng thứ tự. Chương trình này chưa tự tạo hoặc xóa cụm.

## Lịch bổ sung trên kind

[Lịch 48 ca](extended-kind-schedule.csv) phân biệt quan hệ được thử với quan hệ thực sự đổi quyền. Các cột planned và predicted là dự kiến từ cấu hình quy mô nhỏ. Chạy `python -m scripts.extended_kind_schedule schedule-local.csv` để dựng lại. Không tính một ca đã đo chỉ vì có tên trong lịch.

| Nhóm | Ca | Câu hỏi |
|---|---:|---|
| new-target | 14 | S2 có chọn và thử đủ 37 quan hệ trên 14 đích còn lại không? |
| other-direction | 15 | S2 có phát hiện việc mở nhầm quyền, kể cả teastore/r019 và online-boutique/r024 vốn khớp khi xóa quy tắc không? |
| control | 17 | Hai chiến lược có báo nhầm trong 16 ca lặp nguồn và một ca xóa quy tắc không đổi quyền theo TAM không? |
| archived | 2 | Hai ca đã có bằng chứng riêng trên kind, gồm 5 sai lệch trên 7 quan hệ. |

Hai nhóm đầu dự kiến tạo 39 sai lệch khác nhau. Mỗi ca chạy riêng một ứng dụng, dùng toàn ma trận của ứng dụng đó để so sánh. Thứ tự ưu tiên đích có nhiều quan hệ giúp kiểm tra sớm trường hợp một thay đổi ảnh hưởng nhiều nguồn. Không suy rộng từ các ca chạy đầu hoặc cộng thời gian với thí nghiệm EC2. Nếu một nhánh thiếu bằng chứng, giữ nguyên nhật ký và đánh dấu chưa kết luận.

### Chuẩn bị đợt 14 đích

Từ thư mục gốc với PYTHONPATH gồm src và thư mục gốc, chạy `python -m scripts.render_kind_targets preview.yml` để xem trước. Tệp đầu ra phải chưa tồn tại. Lệnh này không gửi yêu cầu tới GitHub. Kiểm tra bằng `python -m unittest discover -s tests -p test_render_kind_targets.py`.

Cấu hình dự kiến chỉ dùng khi tạo mới nhánh feature/rq2-kind-targets-14 với tệp .github/workflows/rq2-targets.yml. Không đưa tệp sinh ra vào main. Mỗi ca dùng một máy chạy Ubuntu riêng, tối đa hai ca đồng thời, 65 phút mỗi công việc và 45 phút cho bước đo kèm kiểm tra lại. Trần thời lượng cộng dồn của 14 công việc là 910 phút máy chạy. Đây là giới hạn cấu hình, không phải dự báo chi phí. Không tự chạy lại khi cập nhật nhánh.

Bước kiểm tra đầu vào xác minh mã ca và tập quan hệ dự kiến trước khi tạo cụm. Sau khi đo, quy trình kiểm tra lại dữ liệu, yêu cầu xóa cụm và tải thư mục evidence lên GitHub Actions với hạn lưu 14 ngày. Nếu công việc bị hủy hoặc hết thời gian, phải kiểm tra riêng trạng thái thu hồi và bằng chứng. Không coi công việc thành công đồng nghĩa với việc S2 phát hiện đủ sai lệch. Cần đối chiếu comparison trong verified.json và mã lượt đo của hai chiến lược.

### Tính lại từ bằng chứng của từng ca

Giải nén NetPolGuard-TeaStore-retry-tea-50497948753-1.zip và NetPolGuard-Catalog-retry-shop-50513193296-1.zip vào hai thư mục riêng tea và shop. Từ thư mục gốc với PYTHONPATH như trên, dùng đường dẫn đầu ra chưa tồn tại.

~~~powershell
python -m scripts.replay_kind_targets archived local-archived.json tea/trial shop/trial
git diff --no-index --ignore-cr-at-eol docs/experiments/kind-archived-replay.json local-archived.json
~~~

[Kết quả đối chiếu](kind-archived-replay.json) gồm 10 mã đo riêng, mỗi ca có năm giai đoạn. Với TeaStore, S2 kiểm tra 3/21 quan hệ bằng 10 lần thử so với 56 lần thử toàn ma trận. Hai quan hệ thiếu quyền được phát hiện cùng chiều. Với Online Boutique, S2 kiểm tra 4/27 quan hệ bằng 4 lần thử so với 27 lần thử toàn ma trận. Ba quan hệ thiếu quyền được phát hiện cùng chiều. Không cộng hai ca này vào 14 ca đích mới.

Đối với đợt mới, thay archived bằng new-target và truyền các thư mục trial đã tải về cùng tệp extended-case.json và extended-commit.txt trong thư mục cha. Chương trình dựng lại kết quả từ bằng chứng gốc. Thiếu dữ liệu trong một ca sẽ làm lệnh dừng. Ca chưa nộp xuất hiện trong missing. Chỉ kết luận đủ đợt khi missing trống và đã kiểm tra nhật ký thu hồi cụm. skippedAlerts là sai lệch nằm ngoài tập chọn, missedOnTested là sai lệch được thử nhưng S2 báo khớp, reversed là sai chiều và extraAlerts là cảnh báo chỉ có ở S2. Khi toàn ma trận không báo sai lệch, recall không xác định.

### Phạm vi dự kiến của 14 ca mở rộng

[Bảng dự kiến theo từng ca](kind-target-forecast.json) được tạo bằng `python -m scripts.forecast_kind_targets forecast-local.json`. Chương trình đối chiếu bộ chọn của TAM với các Deployment trước và sau đột biến. Mỗi quan hệ được tính theo tích số bản sao nguồn và đích. So sánh với cột namespace của bảng mô phỏng vì cụm chỉ chứa một ứng dụng mỗi lần.

Năm ca TeaStore và chín ca Online Boutique dự kiến chọn đủ 37 quan hệ ngoài hai ca đã đo. Trong 37 quan hệ, mô hình dự đoán 23 thiếu quyền, một thừa quyền và 13 khớp. Bốn ca đầu bao phủ 17 quan hệ nhưng không có lỗi thừa quyền. Muốn kiểm tra hướng thừa quyền cần ca thứ 14 tại teastore-webui.

Ở giai đoạn áp dụng đột biến, dự kiến toàn ma trận xét 523 cặp Pod (5 × 56 + 9 × 27), S2 xét 61 cặp. Không tính đối chứng, thử lại, mạng mở, chính sách nền và khôi phục. Đây là số cặp theo cấu hình. Chưa thể suy ra thời gian thực tế hoặc số lỗi phát hiện. Do S2 chạy trước ở cả 14 ca, cần tách số liệu thời gian khỏi các đợt đảo thứ tự.
