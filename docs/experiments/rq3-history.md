# RQ3 – Đối chiếu bản vá với kết nối quan sát trên Kubernetes

Cập nhật ngày 22/12/2026. [Bốn bản vá đã được kiểm chứng trên cụm cô lập](rq3-isolated.md). Các giới hạn về dữ liệu chưa chạy trong các đợt trước được giữ để đối chiếu theo thời điểm.


Trong hai ca phát triển có cùng TAM và cùng chính sách lỗi, cả phương pháp theo quy tắc và Qwen3 4B đều có bản vá được Kubernetes tiếp nhận, sửa đúng sai lệch và giữ nguyên kết quả mong đợi của các quan hệ còn lại. Hai ca ứng dụng lớn hơn mới có bằng chứng theo quy tắc trong bộ dữ liệu này.

## Kết quả từng lượt

| Ca và phương pháp | Trước sửa | Sau sửa | Tạo đề xuất (giây) | Xác minh (giây) |
|---|---|---:|---:|---:|
| blocked, quy tắc | frontend-to-api thiếu quyền | 3/3 khớp | — | 495,166 |
| blocked, Qwen3 4B | frontend-to-api thiếu quyền | 3/3 khớp | 19,968 | 437,830 |
| open, quy tắc | outsider-to-api thừa quyền | 3/3 khớp | — | 468,102 |
| open, Qwen3 4B | outsider-to-api thừa quyền | 3/3 khớp | 18,281 | 416,664 |
| TeaStore, quy tắc | r010 thiếu quyền | 21/21 khớp | — | 950,538 |
| Online Boutique, quy tắc | r017 thừa quyền | 27/27 khớp | — | 1.212,295 |

Dấu gạch ngang chỉ thời gian chưa thu thập. Thời gian tạo lấy từ wallSeconds trong nhật ký sinh đề xuất. Thời gian xác minh tính từ startedAt đến finishedAt của quy trình kiểm chứng, gồm cả các bước thăm dò và khôi phục. Hai đợt chạy quy tắc và mô hình diễn ra khác ngày. Không dùng chênh lệch thời gian này để kết luận phương pháp nào nhanh hơn. Mô hình chạy cục bộ, phí gọi dịch vụ ghi nhận bằng 0. Tổng chi phí điện, phần cứng và hạ tầng chưa được xác định.

## Diễn giải

- Trong ca blocked, phương pháp theo quy tắc giữ quyền của control và thêm quy tắc cho frontend. Mô hình gộp hai nguồn trong một quy tắc cùng cổng TCP 8080. Phần giải thích của mô hình có đoạn đề nghị bỏ quy tắc cho control nhưng bản vá vẫn cho phép nguồn này. Vì vậy cần đánh giá riêng chất lượng lời giải thích và hiệu quả bản vá.
- Trong ca open, hai chính sách sau sửa trùng nhau theo mã băm nội dung. Hai lượt kiểm chứng của một ca không làm tăng số tình huống lỗi độc lập.
- Trên hai ca nhỏ, mỗi lần đo toàn ma trận gồm 3 quan hệ, 6 cặp Pod và 18 lần thử. Sau xác minh, chính sách lỗi ban đầu được khôi phục và đối chiếu nội dung. Chưa đo lại kết nối sau khôi phục.
- Với TeaStore và Online Boutique, sau khi hoàn tác bản vá, phép đo tái hiện đúng lỗi cũ. Khi trả ứng dụng về cấu hình nền, toàn bộ 21 và 27 quan hệ tương ứng đều khớp. Phạm vi xác minh từng bản vá chỉ bao gồm TAM của ứng dụng đang xét.

**Giới hạn.** Sáu lượt trên là các bản vá đã được đưa tới bước xác minh. Dữ liệu không bao gồm toàn bộ các lần sinh bị loại trước bước đó. Không tính tỷ lệ thành công đầu cuối từ sáu lượt này. Mô hình dùng OAM trước sửa của lượt xác minh quy tắc, còn quy tắc dùng OAM thu từ bước quan sát trước đó. Hai OAM cùng thể hiện một sai lệch nhưng khác lần đo. Chưa có so sánh độc lập trên các đầu vào chưa dùng khi phát triển.

## Demo và tái lập

[Xem kết quả tính lại](rq3-history.json) và [chương trình đối chiếu](../../scripts/audit_remediation_history.py). Lệnh sau đọc tệp tổng hợp, không cần kết nối cụm.

~~~powershell
$env:PYTHONPATH = 'src'
$r = Get-Content docs/experiments/rq3-history.json -Raw | ConvertFrom-Json
$r.runs | Format-Table case,method,relations,apiAccepted,fixed,rollbackProbed,verificationSeconds
$r.runs[1].observations | ConvertTo-Json -Depth 5
$r.identicalPolicyByCase
python -m unittest discover -s tests -p test_remediation_history.py
~~~

Khi demo, chọn ca blocked và chỉ ra một quan hệ thiếu quyền trước sửa, ba quan hệ khớp sau sửa. Tiếp theo, mở observations của lượt thứ năm để phân biệt restored (trả về chính sách lỗi) với clean (trả về cấu hình nền). Quyết định áp dụng vẫn cần con người xem xét.

Để tái lập từ dữ liệu thô, chạy tại thư mục gốc kho mã, thay đường dẫn theo vị trí lưu ba bộ dữ liệu. Chương trình chỉ đọc tệp gốc và từ chối ghi đè tệp đích.

~~~powershell
python -m scripts.audit_remediation_history ../../KLTN/results/remediation-runtime-20261117-44039653230/aws-lab-44039653230-1/evidence/runtime/remediation ../../aws-lab-44660099443-1/evidence/runtime/remediation ../reconcile-main/results/shared-remediation-20261212-02/combined/output rq3-history-local.json
Compare-Object (Get-Content docs/experiments/rq3-history.json) (Get-Content rq3-history-local.json) -SyncWindow 0
~~~

Chương trình kiểm tra liên kết giữa TAM, OAM và bản vá, tạo lại đề xuất theo quy tắc, so sánh nội dung phản hồi mô hình với chính sách được kiểm chứng, kiểm tra nhật ký API và tính lại phân loại từ OAM. Đầu ra mô hình lưu dưới dạng đối tượng JSON. Chưa có phép đo riêng về tỷ lệ sinh văn bản YAML hợp lệ ngay lần đầu.

## Phép so sánh còn thiếu

Chọn trước tập ca độc lập, cố định phiên bản mô hình và mẫu yêu cầu, đưa cùng bộ TAM, OAM và chính sách lỗi cho hai phương pháp. Lưu cả trường hợp từ chối, lỗi cú pháp và quá thời hạn. Tính tỷ lệ bản vá xác minh thành công trên toàn bộ ca giao cho mỗi phương pháp. Báo riêng số qua từng bước kiểm tra cú pháp, API, sửa đúng mục tiêu và không phát sinh sai lệch. Kiểm chứng từng đề xuất trong môi trường cô lập, thăm dò lại sau hoàn tác và không tự hợp nhất bản vá.

## Điều kiện hoàn tác cho các lượt xác minh mới

Bộ xác minh trong src/netpolguard/remediation/verify.py thực hiện ba lượt toàn ma trận trong không gian tên thử nghiệm đã đánh dấu. Mỗi lượt phải có mã đo riêng, đúng mã băm TAM, đủ từng quan hệ một lần và mã thoát nhất quán với kết quả phân loại.

1. Trước khi sửa, tái hiện sai lệch mục tiêu.
2. Sau khi sửa, kiểm tra mục tiêu, các sai lệch mới và toàn bộ TAM. Nếu chỉ sửa được một trong nhiều sai lệch thì chưa đủ để chấp nhận.
3. Sau khi hoàn tác, kiểm tra định danh và nội dung chính sách ban đầu, đo lại toàn ma trận rồi đối chiếu phân loại từng quan hệ với lượt trước sửa. Sai lệch ban đầu phải xuất hiện lại trong môi trường thử nghiệm. Nếu tất cả quan hệ vẫn khớp sau khi hoàn tác một cấu hình lỗi, cần điều tra nguyên nhân trước khi công nhận kết quả.

Trong verification.json, restored cho biết đã trả lại chính sách, restoredStateProbed cho biết đã có lượt đo sau hoàn tác đủ dữ liệu, restoredStateMatches cho biết kết quả đã trở về trạng thái trước sửa. Cần cả ba điều kiện để chuyển đề xuất đã xác minh cho người duyệt. Trạng thái ban đầu ở đây là cấu hình lỗi dùng thử bản vá. Khi kết thúc thí nghiệm, quy trình quản lý môi trường vẫn phải dọn tài nguyên hoặc khôi phục cấu hình nền sạch.

Lượt đo bổ sung làm tăng thời gian xác minh. Không so sánh trực tiếp tổng thời gian với các phiên chỉ kiểm tra nội dung chính sách sau khi hoàn tác. Sáu lượt lịch sử trong bảng trên giữ nguyên theo bằng chứng đã lưu. Phiên bản mới đã kiểm tra bằng mô phỏng tiến trình trong test_remediation.py, chưa có lần chạy mới trên cụm.

~~~powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -p 'test_*remediation*.py'
~~~

### Đối chiếu hồi cứu hai ca có đủ ba lượt đo

Ngày 16/12/2026, nhóm dùng [chương trình phát lại](../../scripts/replay_rollback.py) để kiểm tra hai trong sáu lượt lịch sử theo điều kiện hoàn tác bổ sung ở 29cd07e2. Hai ca đều dùng phương pháp theo quy tắc. Bốn lượt trên bộ thử nhỏ không có phép đo sau hoàn tác nên không được đưa vào đối chiếu này.

| Ứng dụng | Trước sửa | Sau sửa | Sau hoàn tác | Lần thử chính mỗi lượt | Chính sách khác giữ nguyên đặc tả |
|---|---|---|---|---:|---:|
| TeaStore | r010 thiếu quyền | 21/21 khớp | r010 thiếu quyền | 63 | 8 |
| Online Boutique | r017 thừa quyền | 27/27 khớp | r017 thừa quyền | 81 | 12 |

Cả sáu OAM đều được dựng lại từ mẫu gốc và khớp với OAM lưu trữ. Mỗi ứng dụng có ba mã lượt đo riêng. Kết quả sau hoàn tác trùng với trước sửa trên từng quan hệ. Việc lỗi ban đầu xuất hiện trở lại phù hợp với việc trả chính sách về cấu hình lỗi dùng trong thí nghiệm. Phiên bản tài nguyên giữ nguyên trong lượt đo sau hoàn tác. [Tệp tổng hợp](rq3-rollback.json) ghi 432 lần thử chính trên cả ba giai đoạn. Không cộng hai ca này lần nữa vào số bản vá đã xác minh và không dùng chúng để so sánh với mô hình.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.replay_rollback ../reconcile-main/results/shared-remediation-20261212-02/combined/output rq3-rollback-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-rollback.json rq3-rollback-local.json
python -m unittest discover -s tests -p 'test_*remediation*.py'
~~~

### Kiểm tra phiên bản chính sách trong lúc đo

Ngày 17/12/2026, nhóm đối chiếu phản hồi khi áp dụng bản vá (apply-candidate.txt) với chính sách đọc sau khi thăm dò (post-probe-policy.txt). Ở cả hai ca trên, UID trùng với đối tượng ban đầu, resourceVersion giữ nguyên giữa hai lần đọc và nội dung chính sách khớp mã băm của bản vá. Đây là kiểm tra bổ sung trên hai ca theo quy tắc đã lưu, không tăng số ca và không xác nhận cho các đề xuất của mô hình.

Trong bộ kiểm chứng cập nhật, nếu phiên bản chính sách đích thay đổi giữa hai mốc này, kết quả không được chấp nhận, kể cả khi chỉ thay đổi chú thích. Khi hoàn tác, chương trình giữ siêu dữ liệu hiện tại và khôi phục đặc tả ban đầu. Nếu đối tượng đã được tạo lại hoặc đặc tả khác cả bản gốc lẫn bản vá, chương trình từ chối ghi đè và ghi lỗi để người vận hành xử lý. Các tình huống thay đổi đồng thời mới được kiểm thử bằng phản hồi giả lập trong test_remediation.py.

### Đối chiếu báo cáo với từng lần thăm dò

Ở ba bước trước khi sửa, sau khi sửa và sau khi khôi phục, bộ xác minh đọc lại oam.json và tính lại kết quả bằng cùng TAM. Mỗi phép thăm dò được cấu hình ba lần thử. Nếu kết quả tính lại khác report.json, bản vá không được công nhận. Sai khác trước khi sửa ngăn áp dụng bản vá. Sai khác sau khi sửa vẫn dẫn đến bước khôi phục theo các điều kiện an toàn nêu trên. Sai khác trong lần đo cuối khiến trạng thái kết nối sau khôi phục chưa được xác nhận.

Kiểm thử test_verifier_rejects_report_inconsistent_with_observations mô phỏng một lần kiểm tra đối chứng không đạt trong OAM trong khi báo cáo vẫn giữ kết quả cũ. Kiểm thử bao phủ cả ba bước. Phép tính lại kiểm tra sự nhất quán của hai tệp cùng nguồn, chưa xác thực độc lập dữ liệu gốc hoặc phát hiện thay đổi ngoài TAM. Kết quả lịch sử giữ nguyên.

### Dựng lại OAM từ dữ liệu thăm dò đã lưu

Chạy lại lệnh audit_remediation_history ở trên với tệp đầu ra mới. Chương trình dùng danh sách Pod, mẫu thăm dò và kiểm tra đối chứng trong evidence.json cùng tham số đo trong oam.json để dựng lại từng OAM. Sau đó, chương trình đối chiếu toàn bộ OAM, tính lại các trường kết quả kết nối trong report.json và kiểm tra mã thoát của từng bước bằng cùng hàm replay_measurement với bộ xác minh bản vá.

| Nhóm | Lượt xác minh | Giai đoạn mỗi lượt | Lần đo | Lần thử chính |
|---|---:|---|---:|---:|
| Hai ca nhỏ, mỗi ca chạy theo quy tắc và Qwen3 4B | 4 | Trước và sau sửa | 8 | 144 |
| TeaStore, theo quy tắc | 1 | Trước, sau sửa và sau khôi phục | 3 | 189 |
| Online Boutique, theo quy tắc | 1 | Trước, sau sửa và sau khôi phục | 3 | 243 |
| Tổng | 6 | | 14 | 576 |

Cả 14 lần đo đều tái lập được. Tệp kết quả sau khi đọc JSON trùng với rq3-history.json. Thử đảo kết quả kết nối của một mẫu trong bộ nhớ khiến chương trình từ chối lần đo sau sửa. Các số trên chỉ tính các bước xác minh, loại các bước chuẩn bị và dọn môi trường. Đây là dữ liệu cũ được kiểm tra lại. Chỉ hai lượt theo quy tắc trên TeaStore và Online Boutique có đủ ba lần đo. Bốn lượt nhỏ thiếu phép đo sau khôi phục nên chưa đáp ứng đầy đủ quy trình hiện tại.

## Đọc đề xuất khi duyệt Pull Request

Ở phiên bản mới, khi chạy thủ công bộ `remediation` hoặc `remediation-model` cho một PR đã chọn, kiểm tra số PR và SHA của mã được duyệt trước khi đọc kết quả. Trong gói `aws-lab-<run_id>-<attempt>`, mở `evidence/runtime/remediation/`. Hai tệp `blocked-review.txt` và `open-review.txt` lần lượt trình bày ca thiếu quyền và thừa quyền trong môi trường thử nghiệm. Đây là hai ca dựng sẵn, chưa phải đề xuất cho mọi thay đổi trong PR.

Mỗi tệp gồm lời giải thích, phần khác biệt YAML đã chuẩn hóa và kết quả kiểm tra trước khi hoàn nguyên. Đối chiếu mã băm với `<ca>-proposal/proposal.json`, sau đó xem `<ca>-verified/verification.json` để kiểm tra trạng thái sau hoàn nguyên. Kiểm tra riêng `verification.json` ở thư mục chung cho kết quả toàn bộ đợt và việc xóa không gian tên. Nếu thiếu tệp hoặc có `reviewErrors`, xem dữ liệu gốc và chưa kết luận từ bản tóm tắt. Người duyệt tự quyết định việc sử dụng đề xuất. Trạng thái PR vẫn do bộ kiểm thử hồi quy quyết định.

Các lượt lịch sử trong bảng trên diễn ra trước khi bổ sung tệp đọc nhanh. Cần kiểm tra việc đóng gói trên lần chạy PR tiếp theo.

## Phát lại phương pháp theo quy tắc trên cùng đầu vào của mô hình

Ngày 17/12/2026, nhóm dùng lại hai đề xuất mô hình đã lưu. Với từng ca, chương trình lấy OAM trước khi kiểm chứng bản vá theo quy tắc. Mã băm của OAM này trùng mã đầu vào ghi trong đề xuất mô hình. Chương trình kiểm tra TAM, chính sách lỗi, mã quan hệ và chiều sai lệch rồi chạy lại phương pháp theo quy tắc trên đúng bộ đầu vào đó. TAM dùng không gian tên npg-remediation-runtime của thí nghiệm khắc phục.

| Ca | Quy tắc tạo lại đúng chính sách lịch sử | Hai chính sách sau sửa trùng cấu trúc | Quyền cho phép trên ba quan hệ đã khai báo |
|---|---|---|---|
| blocked | Có | Không | Cùng cho phép frontend và control tới api |
| open | Có | Có | Cùng cho phép frontend và control tới api |

[Bảng kết quả](rq3-same-input.json) chỉ so quyền mà từng chính sách cấp theo nhãn và cổng trong TAM. Chưa thể suy ra hai chính sách tương đương trên các nguồn khác. Không chạy lại mô hình hoặc Kubernetes. Kết quả kiểm tra tính ổn định của phương pháp theo quy tắc trên hai ca phát triển, không tạo thêm lượt đo hay cặp so sánh thời gian. Hai lần xác minh lịch sử vẫn dùng OAM ban đầu khác nhau.

Từ gốc kho mã, thay đường dẫn data bằng thư mục trong gói NetPolGuard-Demo-Doichieu-1712 đã giải nén. Chọn tệp kết quả mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_rq3_same_input ../../NetPolGuard-Demo-Doichieu-1712/data local-rq3-input.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-same-input.json local-rq3-input.json
python -m unittest discover -s tests -p test_rq3_same_input.py
~~~

### Hai cách viết có cấp cùng quyền vào không?

[Đối chiếu bốn bản vá đã lưu](rq3-ingress.json) cho thấy ở ca blocked, Qwen3 4B gộp hai nguồn vào một quy tắc, còn phương pháp theo quy tắc tách thành hai quy tắc cùng cổng. Ở ca open, hai đối tượng chính sách sau sửa giống nhau. Cả hai ca đều cho phép Pod mang nhãn app=frontend hoặc app=control trong cùng không gian tên npg-remediation-runtime truy cập Pod mang nhãn app=api qua TCP 8080. Quyền này áp dụng cả với Pod khác có cùng nhãn, kể cả khi Pod đó không có tên trong TAM.

Căn cứ là [Kubernetes API, NetworkPolicySpec.ingress và NetworkPolicyIngressRule.from, ports](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/). Với từng quy tắc, nhóm ghép mỗi nguồn với từng cổng của chính quy tắc đó rồi lấy hợp các cặp. Khi so sánh, nhóm giữ cả không gian tên và nhãn đích. Thay đổi cách nhóm các nguồn không làm thay đổi quyền được cấp trong hai trường hợp này.

Phép kiểm tra chỉ áp dụng cho chính sách chiều vào dùng nhãn app chính xác, nguồn cùng không gian tên và cổng TCP dạng số. Kết quả mô tả quyền do riêng chính sách này cấp. Các chính sách khác cũng có thể cho phép kết nối. Hai ca phát triển chưa đủ để kết luận mô hình tốt hơn hay kém hơn phương pháp theo quy tắc.

~~~powershell
python -m scripts.rq3_ingress ../../NetPolGuard-Demo-Doichieu-1712/data local-ingress.json
python -m unittest discover -s tests -p test_rq3_ingress.py
~~~

## Đo lại sau hoàn tác trên cụm cục bộ ngày 17–18/12

[Hồ sơ thí điểm](https://github.com/hutusnov/KLTN/tree/d094b85d846ee4f5ba7fd66ff23419a3a3060c22/docs/sprint-8/local-lab) bổ sung phép đo kết nối sau hoàn tác còn thiếu trong hai ca nhỏ ở bảng trên. Mỗi phương pháp có hai lượt, tương ứng với hai ca phát triển. Cả bốn lượt ghi nhận đúng sai lệch ban đầu, khớp 3/3 quan hệ sau sửa và tái hiện sai lệch ban đầu sau khi trả về chính sách lỗi. Ca blocked mất quyền của frontend, ca open cấp thừa quyền cho outsider.

Có 12 bản ghi của ba giai đoạn và hai bản ghi đầu vào cho phương pháp quy tắc. Cả 14 mã lượt đo và mã băm OAM đều khác nhau. Mã băm TAM, chính sách lỗi và chính sách sau sửa trùng hồ sơ tháng 11 theo từng phương pháp. Mô hình dùng lại đề xuất đã lưu. Hai phương pháp có OAM đầu vào khác nhau, nên đây là kiểm chứng hoàn tác trên hai ca cũ. Không cộng thêm ca độc lập vào E4 hoặc suy ra tỷ lệ thành công của mô hình trên lỗi mới.

Đối chiếu các tệp tổng hợp bằng `python -m scripts.check_rq3_local_records` sau khi lấy nhánh `work/viet-s8-evidence-review` và đặt PYTHONPATH gồm src cùng thư mục gốc. Hai gói ZIP thô nằm ngoài Git. Chưa dựng lại OAM từ các gói đó tại máy đối chiếu này.

## Thử phương pháp theo quy tắc ngày 18/12/2026 trên 18 ca đã đo

Nhóm dùng lại OAM toàn ma trận của [vòng nhỏ đầu tiên](s2-small-r1/README.md), TAM và cấu hình đã sửa của từng ca. Thử nghiệm cung cấp sẵn tên chính sách bị sửa từ kịch bản. Vì vậy, kết quả chưa đánh giá khả năng tự tìm nguyên nhân. Hai ca đối chứng không có sai lệch và không tạo đề xuất.

Trong 16 ca có sai lệch, phương pháp theo quy tắc tạo 10 đề xuất (62,5%). Sáu ca còn lại gồm hai ca thiếu chính sách, hai ca bộ chọn đích khác khai báo và hai ca quy tắc mở rộng vượt phạm vi hỗ trợ. [Kết quả từng ca](rq3-rule-replay.json) lưu mã băm OAM và các đề xuất có mã băm chính sách sau sửa.

Nhóm dùng [NP-Guard 1.4.4](npguard-comparison.md) phân tích cấu hình nền, 18 cấu hình lỗi hoặc đối chứng và 10 cấu hình sau sửa. Cả 10 đề xuất đều khớp 47 quan hệ TAM so sánh được, loại quan hệ tự kết nối r008 của TeaStore. Khi đối chiếu toàn bộ danh sách kết nối mà công cụ liệt kê theo cặp nguồn và đích, chỉ hai ca extra-peer trùng cấu hình nền. Tám ca còn lại có từ 5 đến 11 cặp khác nền mỗi ca. Chẳng hạn, trong ca sai giao thức của TeaStore, quy tắc bổ sung quyền TCP 8080 trong khi quyền UDP 8080 vẫn tồn tại. Khác biệt so với nền cần được rà soát theo yêu cầu nghiệp vụ trước khi kết luận là lỗi.

Đây là kết quả ngoại tuyến. Chưa gửi các đề xuất này đến Kubernetes, chưa đo lại kết nối sau sửa và chưa chạy mô hình trên cùng đầu vào. Không tính 10 đề xuất vào tỷ lệ bản vá đã xác minh. Giữ riêng kết quả của hai ca phát triển.

### Tái lập

Dùng dữ liệu đã giải nén theo hướng dẫn vòng nhỏ đầu tiên và thư mục đầu ra mới. Mỗi tệp differences.json liệt kê các cặp khác cấu hình nền. Giá trị null biểu thị cặp không xuất hiện trong danh sách của công cụ. Gói cục bộ NetPolGuard-RQ3-rule-baseline-1812.zip có SHA-256 e914cd9241d93e1774bf794b49657a9b6122409793cfaa16db7765e970a9a4b2.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.rq3_rule_replay ../verify-s2-1612/out ./netpolicy.exe rq3-new
~~~

### Phân biệt khác biệt còn lại và khác biệt mới sau sửa

[Đối chiếu ba trạng thái](rq3-rule-delta.json) dùng cùng kết quả NP-Guard đã lưu. Đơn vị đếm là một bộ nguồn, đích, giao thức và cổng trong một ca. Một cặp nguồn và đích có thể mang nhiều quyền. Cùng một quyền xuất hiện trong hai ca được tính hai lượt.

| Trạng thái so với cấu hình nền | Số lượt trên 10 đề xuất |
|---|---:|
| Đã trở về trạng thái nền | 10 |
| Thiếu từ trước và vẫn thiếu | 60 |
| Được phép thêm từ trước và vẫn được phép | 34 |
| Mới mất quyền sau sửa | 0 |
| Mới được cấp thêm quyền ngoài nền sau sửa | 0 |

Mỗi đề xuất khôi phục đúng một quan hệ đã khai báo, trùng với quan hệ có sai lệch trong OAM trước sửa. Cả 94 lượt khác biệt còn lại đều nằm ngoài TAM. Ví dụ, với ca sai giao thức của TeaStore, nguồn cần truy cập đã lấy lại TCP 8080, còn UDP 8080 đã được cho phép từ trước khi vá. Do đó, tám bản vá khác cấu hình nền không đồng nghĩa với tám bản vá gây lỗi mới.

Kết luận giới hạn ở danh sách kết nối do NP-Guard liệt kê trong 10 ca tạo được đề xuất. Cấu hình nền là mốc so sánh, chưa xác nhận nhu cầu nghiệp vụ đối với quyền ngoài TAM. Chưa thể kết luận về tác dụng phụ khi triển khai trên cụm.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.rq3_rule_delta ../../NetPolGuard-RQ3-rule-baseline-1812.zip delta-new.json
python -m unittest discover -s tests -p "test_rq3*.py"
~~~

## Chuẩn bị đầu vào cho mô hình cục bộ

[Bảng kê](rq3-local-inputs.json) giữ đủ 18 ca theo thứ tự vòng nhỏ đầu tiên. Hai ca đối chứng không cần sửa, hai ca mất chính sách nên thiếu đối tượng thay thế, hai ca mở quá rộng bị bộ kiểm tra đầu vào từ chối. Có 12 yêu cầu tạo được. Trong đó 10 ca có mã băm TAM, OAM, chính sách lỗi và mã quan hệ mục tiêu trùng đầu vào của đề xuất theo quy tắc. Hai ca sai bộ chọn đích cần tách riêng vì yêu cầu hiện tại buộc mô hình giữ nguyên bộ chọn.

Đây là bước chuẩn bị. Chưa có phản hồi mô hình trên 12 yêu cầu này. Khi đánh giá, cần công bố số ca bị loại ở từng bước trong 16 ca có sai lệch, tránh chỉ tính trên các ca tạo được bản vá. Các ca được dùng lại từ RQ2 nên không phải tập kiểm tra độc lập.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.rq3_local_replay ../verify-s2-1612/out inputs-new
~~~

Lệnh mặc định chỉ chuẩn bị tệp cục bộ. Gói NetPolGuard-RQ3-inputs-1812.zip chứa OAM của cụm nên lưu ngoài Git. SHA-256 là 0ae2365386b12969089545fc5c953711120b5db425b912f82f9a4f6dfd54cdeb.

### Đối chiếu đầu vào trước khi chạy mô hình

Sau khi giải nén gói trên vào thư mục packet, chạy từ thư mục gốc của kho mã với môi trường Python của dự án. Dùng thư mục kết quả mới cho mỗi lượt.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.rq3_local_replay packet verified-new --packet
~~~

Ngày 18/12/2026, nhóm đã kiểm tra bản giải nén. Cả 18 dòng khớp bảng kê trong kho và kết quả theo quy tắc. Với 12 ca đủ tệp, chương trình kiểm tra mã băm TAM, OAM, chính sách lỗi và yêu cầu, sau đó tạo lại yêu cầu để đối chiếu nội dung. Khi thay yêu cầu cuối (case14) bằng đối tượng rỗng trên bản sao, chương trình dừng trước lần gọi mô hình đầu tiên. Sáu ca còn lại vẫn được ghi vào bảng tổng hợp cùng lý do loại. Trạng thái input-verified chỉ xác nhận đầu vào.

Khi dịch vụ Ollama cục bộ đã có qwen3:4b và lắng nghe ở cổng 11439, lệnh dưới đây mới thực hiện suy luận. Chưa thực hiện lệnh này trên bộ 12 ca. Khi đọc summary.json cần tách các ca bị loại, lỗi dịch vụ và đề xuất chờ kiểm chứng. Chưa có căn cứ tính tỷ lệ sửa thành công trên cụm từ tệp này.

~~~powershell
python -m scripts.rq3_local_replay packet inference-new --packet --infer-local
~~~

## Cùng một cảnh báo có dẫn đến cùng cách sửa?

Nhóm đối chiếu [bốn kiểu cảnh báo RQ1](rq1-replay.md) với [đề xuất theo quy tắc](rq3-alert-groups.json) trên cùng 16 ca có sai lệch của vòng nhỏ đầu tiên. Hai ca đối chứng không cần sửa. Mỗi dòng nhóm theo ứng dụng, mã quan hệ và chiều sai lệch. Cột chính sách đếm nội dung sau sửa theo mã băm của đối tượng, bỏ qua cách trình bày YAML. Cột kết nối đếm bảng do NP-Guard dự đoán sau sửa, xét cả quyền ngoài TAM và bỏ qua thứ tự dòng.

| Quan hệ | Cảnh báo | Ca | Có đề xuất | Chính sách khác nhau | Bảng kết nối khác nhau | Trùng bảng kết nối nền |
|---|---|---:|---:|---:|---:|---:|
| TeaStore r010 | Thiếu quyền | 6 | 4 | 4 | 3 | 0 |
| Online Boutique r008 | Thiếu quyền | 6 | 4 | 4 | 3 | 0 |
| TeaStore r015 | Thừa quyền | 2 | 1 | 1 | 1 | 1 |
| Online Boutique r017 | Thừa quyền | 2 | 1 | 1 | 1 | 1 |

Với từng ứng dụng, xóa quy tắc và sửa sai bộ chọn nguồn gây cùng một cảnh báo thiếu quyền. Hai chính sách sau sửa có nội dung khác nhau nhưng NP-Guard dự đoán cùng bảng kết nối. Hai lỗi sai cổng và sai giao thức cũng gây cảnh báo đó, song mỗi bản sửa để lại một bảng kết nối khác. Khi mất chính sách hoặc sai bộ chọn đích, phương pháp theo quy tắc không đưa ra đề xuất. Trong nhóm thừa quyền, phương pháp xử lý được trường hợp thêm một nguồn và từ chối quy tắc mở rộng ngoài phạm vi hỗ trợ.

Cả 10 đề xuất đều khớp 47 quan hệ có thể đối chiếu theo NP-Guard. Chỉ hai đề xuất cho bảng kết nối trùng cấu hình nền. [Phân tích chênh lệch](rq3-rule-delta.json) cho thấy các quyền còn khác ở tám ca khác đã lệch từ trước khi sửa. Không thể suy ra các quyền ngoài TAM có cần thiết hay không. Khi đánh giá bản vá, cần xem chính sách trước và sau, kiểm tra lại toàn TAM trên cụm và trình bày riêng chênh lệch ngoài TAM. Đây là phân tích tĩnh của phương pháp theo quy tắc, chưa xác nhận Kubernetes chấp nhận hay thực thi 10 bản vá.

Tái lập từ thư mục gốc. Chương trình kiểm tra mã băm gói, liên kết đề xuất với TAM, OAM và chính sách, sau đó kiểm tra tệp đầu vào sau sửa chỉ thay đúng một chính sách. Dùng tên tệp đầu ra mới.

~~~sh
python -m scripts.rq3_alert_groups NetPolGuard-RQ3-rule-baseline-1812.zip groups-new.json
python -m unittest discover -s tests -p "test_rq3_alert_groups.py"
~~~

[Bộ 10 ca kiểm chứng cô lập](rq3-sandbox.md) đã được kiểm tra tĩnh trên 30 cấu hình. Gói NetPolGuard-RQ3-Sandbox-10.zip có SHA-256 f86604cf41e877c960f3fbfc0f7524cec4e1158124b9c0f93219d88ff7d9a655.

## Đối chiếu dữ liệu gốc của các lượt kiểm chứng

Khi chạy lại lệnh audit_remediation_history ở trên, nhóm đã kiểm tra 20 OAM có mã băm khác nhau, gồm tổng cộng 720 lần thử chính trong sáu lượt kiểm chứng. Bốn lượt trên hai ca blocked và open có hai OAM mỗi lượt (trước và sau sửa). Hai lượt theo quy tắc trên TeaStore và Online Boutique có sáu OAM mỗi lượt, gồm cấu hình nền, cấu hình lỗi, trước sửa, sau sửa, sau hoàn tác và sau khi trả về nền. Các giai đoạn này thuộc cùng lượt kiểm chứng. Không dùng 20 OAM làm mẫu số tính tỷ lệ bản vá thành công.

Hàm replay trong runtime/audit.py kiểm tra phạm vi toàn ma trận, trạng thái danh sách Pod và biên nhận thu hồi Pod thăm dò, sau đó dựng lại OAM từ mẫu kết nối và tham số trong evidence.json. Kết quả của sáu lượt trùng [bảng tổng hợp đã lưu](rq3-history.json). Bốn lượt đầu không có phép đo sau hoàn tác. Một thư mục trước sửa của phiên 44004421617 có thể đọc lại riêng nhưng không đủ cặp trước và sau, nên không bổ sung vào sáu lượt trên.

Từ phiên bản này, bộ kiểm chứng chạy lại bước trên ở từng giai đoạn before, after và restored. Trường rawReplays của verification.json lưu mã từng lượt dựng lại thành công. Khi sửa riêng điều kiện đối chứng trong mẫu gốc của một giai đoạn và giữ nguyên báo cáo cùng OAM, bộ kiểm thử từ chối đề xuất ở cả ba tình huống mô phỏng. Chưa có lượt áp dụng bản vá mới trên cụm với thay đổi này.

## Thời gian xác minh và xử lý hết giờ

Trường sampleSpanSeconds trong [bảng kết quả](rq3-history.json) tính từ thời điểm bắt đầu mẫu kết nối đầu tiên đến khi kết thúc mẫu cuối cùng của từng lượt. Chương trình audit_remediation_history đọc trực tiếp startedAt và endedAt của samples trong evidence.json. Tổng cộng có 14 lượt trong sáu lần xác minh. Bốn lần ở bộ phát triển chỉ có hai lượt mỗi lần.

| Ứng dụng | Trước sửa (giây) | Sau sửa (giây) | Sau hoàn tác (giây) | Toàn bộ xác minh (giây) |
|---|---:|---:|---:|---:|
| TeaStore | 279,791 | 273,863 | 280,115 | 950,538 |
| Online Boutique | 358,206 | 365,053 | 358,880 | 1.212,295 |

Ba cột đầu gồm khoảng nghỉ giữa các mẫu, chưa bao gồm thời gian chuẩn bị và dọn dẹp ngoài khoảng lấy mẫu. Cột cuối gồm cả ba lượt, thao tác với Kubernetes API và các bước kiểm tra. Mặc định 900 giây áp dụng riêng cho từng lệnh thăm dò. Không thể lấy tổng thời gian xác minh để kết luận một lệnh đã vượt hạn. Các lượt cũ dùng 63 mẫu trên TeaStore và 81 mẫu trên Online Boutique mỗi lượt. Không suy ra giới hạn phù hợp cho cấu hình có số bản sao khác từ các lượt này.

Từ bản cập nhật này, lệnh verify nhận --probe-timeout theo giây. Tệp verification.json ghi probeTimeoutSeconds và thời gian thực thi từng lệnh trong commands. Nếu lệnh thăm dò hết giờ, timedOut và probeCleanupUnconfirmed được đặt thành true. Cần kiểm tra Pod thăm dò còn lại trước khi chạy tiếp. Hết giờ ở bước trước sửa sẽ ngăn áp bản vá. Hết giờ sau sửa vẫn dẫn tới nỗ lực hoàn tác. Nếu hết giờ khi kiểm tra sau hoàn tác, việc trả lại cấu hình chưa đủ để xác nhận kết nối đã trở về trạng thái ban đầu. Cả ba tình huống đều bị loại khỏi nhóm bản vá thành công. Các tình huống hết giờ được kiểm thử bằng mô phỏng.

### TeaStore chạy riêng và chạy chung cụm

[Phiên 48559125805](https://github.com/hutusnov/KLTN/actions/runs/48559125805) ngày 10/12/2026 chạy riêng TeaStore, ca peer-mismatch. [Kết quả phát lại](rq3-teastore-single.json) gồm bốn lượt với mã khác nhau, mỗi lượt 21 quan hệ và 63 lần thử. Cấu hình nền khớp, cả lượt gây lỗi và lượt xác nhận trước sửa đều thiếu quyền r010, sau sửa khớp 21/21. Chính sách sau hoàn tác trùng với chính sách lỗi theo mã băm. Không có phép đo kết nối sau hoàn tác.

Lệnh tạo đề xuất theo quy tắc mất 0,193 giây. Lệnh xác minh mất 665,561 giây theo đồng hồ của chương trình gọi. Hai mốc bắt đầu và kết thúc bên trong bộ xác minh cách nhau 665,428 giây. Đợt chạy chung cụm ngày 12/12/2026 ghi 950,538 giây bên trong bộ xác minh TeaStore và có đo sau hoàn tác. Không dùng chênh lệch này để suy ra ảnh hưởng của việc triển khai hai ứng dụng. Phiên chạy riêng chỉ là thử nghiệm phát triển, không cộng vào tập đánh giá độc lập.

~~~sh
python -m scripts.audit_teastore_single lab/evidence/runtime/teastore-remediation-under single-new.json
~~~

## TeaStore – Khi một chính sách gây hai sai lệch

Dùng lại OAM toàn ma trận của [ca xóa quy tắc tại teastore-recommender](npguard-comparison.md#kiểm-chứng-r008-trên-cụm-kind). Hai kết nối TCP 8080 từ teastore-recommender và teastore-webui đều bị chặn nhầm. Nhóm tạo hai đề xuất riêng bằng quy tắc hiện có. Đề xuất thứ ba ghép hai quyền này trong cùng chính sách. Cả ba dùng chung OAM, TAM và chính sách lỗi. Ở bước này, nhóm chỉ sàng lọc ngoại tuyến. Sau đó nhóm thử riêng bản gộp trên cụm như trình bày bên dưới. Cả ba đề xuất đều được tạo theo quy tắc.

| Quyền bổ sung | Dự đoán đã sửa | Lỗi cũ còn lại | Lỗi mới trong TAM | Sàng lọc |
|---|---|---|---|---|
| Chỉ nguồn teastore-recommender | r008 | r013 | Không | Loại |
| Chỉ nguồn teastore-webui | r013 | r008 | Không | Loại |
| Cả hai nguồn | r008 và r013 | Không | Không | Chờ thử trên cụm |

[Bộ lọc](tea-patch-screens.json) kiểm tra lại bằng chứng của 21 quan hệ trước khi dự đoán. [NP-Guard](tea-patch-delta.json) cho cùng tập sai lệch trên ba quan hệ tới đích được sửa. Với chính sách nền, nhóm nguồn mang nhãn npg-application=teastore được phép truy cập. Đề xuất gộp chỉ cấp quyền cho hai nguồn cụ thể. So với nền, năm nguồn auth, db, image, persistence và registry vẫn thiếu quyền tới đích này theo phân tích tĩnh. TAM không quy định năm kết nối đó. Chưa xác định chúng có cần cho nghiệp vụ hay không. Do đó không thể suy ra tương đương chính sách từ việc khớp TAM.

Để tái lập, giải nén gói của lần chạy 50497948753 và dùng hai thư mục đầu ra mới. Lệnh đầu kiểm tra lại dữ liệu gốc trước khi tạo đề xuất. Lệnh sau dùng cùng phiên bản NP-Guard như phép chiếu r008.

```text
python -m scripts.tea_patch_screen path/to/trial patches
python -m scripts.tea_patch_delta path/to/netpolicy.exe path/to/trial patches delta
```

Gói NetPolGuard-TeaStore-RQ3-50497948753.zip lưu các đề xuất, kết quả và tệp phân tích. SHA-256 `284d82d234cc20f0808310b700dfdfe637736bdbb0c6f844b11b54fe9e0ecf55`.

### Đối chiếu phạm vi bản vá trên Kubernetes

[Lần chạy 50500956968](https://github.com/hutusnov/KLTN/actions/runs/50500956968) dùng commit `3b98c950`, cụm kind tạm một nút, Kubernetes 1.33.0, Cilium 1.18.3, 2 CPU, 8.122.960 KiB bộ nhớ và giới hạn 110 Pod. [Bố trí TeaStore](npguard-comparison.md#kiểm-chứng-r008-trên-cụm-kind) gồm 12 Pod ứng dụng và 3 Pod hỗ trợ. Mỗi cặp Pod thử một lần, thời hạn một giây. Cụm đã được xóa sau khi đo.

Nhóm giữ nguyên TAM gốc và đo riêng năm kết nối mà phân tích tĩnh dự đoán có khác biệt. Cả năm đều tới teastore-recommender qua TCP 8080. Ma trận bổ sung lấy quyền theo chính sách nền làm mốc. Nó không bổ sung yêu cầu nghiệp vụ vào TAM. Mỗi giai đoạn đo hai phạm vi liên tiếp, đối chiếu cùng chính sách, danh sách Pod và cấu hình đối chứng. Nội dung bản vá gộp trùng mã băm đã lưu trước thử nghiệm.

| Giai đoạn | Quan hệ khớp TAM | Kết nối bổ sung được phép | Diễn giải |
|---|---:|---:|---|
| Chính sách nền | 21/21 | 5/5 | Xác nhận trạng thái ban đầu |
| Xóa quy tắc | 19/21 | 0/5 | r008 và r013 bị chặn nhầm |
| Áp bản vá gộp | 21/21 | 0/5 | Khôi phục hai quyền đã khai báo |
| Hoàn tác bản vá | 19/21 | Chưa đo | Tái hiện đúng r008 và r013 |
| Trả về chính sách nền | 21/21 | 5/5 | Khôi phục cả hai phạm vi |

Sau sửa, 16 cặp Pod từ auth (4), db (2), image (4), persistence (4) và registry (2) vẫn bị chặn. Quyền này đã mất từ khi xóa quy tắc. Bản vá không gây thêm năm sai lệch mới so với trạng thái lỗi. Kết quả cho thấy có thể khôi phục toàn bộ yêu cầu trong TAM mà chưa khôi phục đầy đủ quyền theo chính sách nền. Chưa xác định năm quyền đó có cần cho nghiệp vụ hay không.

Tổng cộng 400 lần thử chính, gồm 6 lượt × 56 cặp trên phạm vi chính (kể cả lượt mở kết nối trước khi áp nền) và 4 lượt × 16 cặp bổ sung. [Bảng số liệu](tea-patch-runtime.json) ghi mã lượt, thời gian lệnh, mã thoát và từng sai lệch. Mã 0 của lượt sau sửa trên TAM và mã 1 của lượt kiểm tra bổ sung thuộc hai ma trận khác nhau. Đây là một ca theo quy tắc được chọn có chủ đích, không tính vào tỷ lệ thành công của mô hình.

Chọn `tea-patch` trong quy trình `Full matrix confirmation on kind` để đo mới. Để kiểm tra lại, giải nén `NetPolGuard-TeaStore-retry-tea-50500956968-1.zip` (SHA-256 `448bb53b6094d34d465547ef6b721c1d2fe8d054b3a409846404282f1753f6f5`) rồi chạy `python -m scripts.tea_patch_trial path/to/trial` với src trong PYTHONPATH. Chỉ truyền đường dẫn thư mục bằng chứng khi kiểm tra ngoại tuyến.

### Bản vá có giữ lại quy tắc gây lỗi không?

Trong 10 đề xuất theo quy tắc, sáu bản giữ nguyên một quy tắc chiều vào có trong cấu hình lỗi và không có ở nền. Bảng dưới đối chiếu nội dung quy tắc với [quyền còn dư do NP-Guard dự đoán](rq3-rule-delta.json). Mỗi ô ghi giao thức, cổng và số quyền còn dư so với nền.

| Loại lỗi | TeaStore | Online Boutique |
|---|---|---|
| Sai giao thức | UDP 8080, 6 | UDP 9555, 11 |
| Sai cổng | TCP 65535, 6 | TCP 65535, 11 |
| Sai nguồn | TCP 8080, 0 | TCP 9555, 0 |

Ví dụ, bản vá TeaStore cho phép webui kết nối tới auth qua TCP 8080 nhưng giữ quy tắc UDP 8080. Sáu quyền UDP đã tồn tại trước khi sửa. Trong hai ca sai nguồn, quy tắc vẫn còn nhưng NP-Guard không liệt kê quyền dư trên tập tải đang xét. Khi duyệt, cần xem cả quy tắc còn lại và các nguồn mà bộ chọn thực sự chọn. Không tự động xóa quyền ngoài TAM khi chưa xác nhận yêu cầu nghiệp vụ.

Đây là đối chiếu tĩnh. Tổng 34 là số lượt quyền cộng qua các ca, chưa xác nhận dịch vụ lắng nghe hoặc kết nối thành công. [Chi tiết từng bộ chọn](rq3-retained.json) được tạo bằng `python -m scripts.rq3_retained_rules <thư-mục-chứa-manifest.json> result.json` từ [bộ ca cô lập](rq3-sandbox.md). Chương trình kiểm tra mã băm của tài nguyên nền, chính sách lỗi và bản vá, rồi so sánh nguyên cấu trúc từng quy tắc. Quy tắc viết khác nhưng tương đương có thể không được tính.

### Duyệt cấu hình trước khi thử bản vá

Có thể cung cấp một NetworkPolicy nền đã được duyệt qua `--baseline-policy`. Tên, không gian tên và bộ chọn Pod đích phải trùng với chính sách đang sửa. Người duyệt chịu trách nhiệm chọn đúng phiên bản nền. Ví dụ với [gói TeaStore 50320021994](rq3-sandbox.md) đã giải nén, từ thư mục dự án chạy như sau trong PowerShell.

```powershell
$env:PYTHONPATH = 'src;.'
$t = './trial'
python -m netpolguard.remediation screen --tam $t/fault/tam.json --oam $t/fault/oam.json --evidence $t/fault/evidence.json --proposal $t/proposal.json --baseline-policy $t/input/case00/restore.json --output review-r010
```

Trong `screen.json`, phần `baselineReview` đối chiếu từng tổ hợp nhãn nguồn, giao thức và cổng của một chính sách Ingress. Mỗi tổ hợp được tính một lần kể cả khi tách hoặc gộp quy tắc. TCP là mặc định nếu bỏ trống giao thức. Cả OAM và bằng chứng dạng JSON được đọc tối đa 64 MiB mỗi tệp. Tệp chính sách, TAM, đề xuất và YAML vẫn giới hạn 1 MiB.

- `retainedOutsideBaseline` liệt kê tổ hợp không có ở nền nhưng có cả trước và sau sửa.
- `addedOutsideBaseline` liệt kê tổ hợp mới xuất hiện sau sửa so với cả nền và cấu hình lỗi.
- `missingFromBaselineSet` liệt kê tổ hợp ở nền nhưng vắng mặt sau sửa.

Trong lượt phát lại r010, danh sách đầu rỗng. Hai danh sách sau lần lượt ghi bộ chọn webui và bộ chọn chung của TeaStore trên TCP 8080. Pod webui có thể thỏa cả hai bộ chọn nên một tổ hợp mới chưa chứng minh có quyền mới. Việc đối chiếu không xét hợp các chính sách hoặc Pod thực tế. Trạng thái `prepared-unverified` vẫn cần xác minh trên cụm cô lập và người duyệt quyết định. Không cộng lượt phát lại này vào số lần đo.

## Online Boutique – khôi phục ba kết nối tới danh mục sản phẩm

Từ [ca xóa quy tắc ở productcatalogservice](rq1-replay.md#đối-chứng-bổ-sung-trên-online-boutique-tại-đích-productcatalogservice), nhóm thử từng tập con khác rỗng của ba nguồn mất quyền TCP 3550. Trong [bảy phương án theo quy tắc](catalog-patch-screens.json), ba phương án sửa một nguồn còn hai cảnh báo, ba phương án sửa hai nguồn còn một cảnh báo. Chỉ phương án gộp r006, r012 và r016 được chọn để thử trên cụm. Sáu phương án còn lại chỉ qua phân tích tĩnh. Cả bảy cùng xuất phát từ một lỗi.

[GitHub Actions 50516726071](https://github.com/hutusnov/KLTN/actions/runs/50516726071), commit ea1595ed, ngày 19/12/2026 UTC. Cụm kind mới có một nút, Kubernetes 1.33.0, Cilium 1.18.3, 2 vCPU và bộ nhớ phân bổ 8.121.948 KiB. Cấu hình như lượt 50513193296 với 12 Pod ứng dụng, 3 Pod hỗ trợ, mỗi Deployment một bản sao. Mức yêu cầu CPU tối đa 50m cho mỗi container Deployment. Pod thăm dò có giới hạn CPU 1000m. Mỗi cặp thử một lần, thời hạn một giây, chờ sẵn sàng tối đa 240 giây. Cụm đã được dọn sau khi đo.

| Giai đoạn | Khớp TAM chính | Kết nối bổ sung được phép | Thời gian lệnh chính / bổ sung (giây) |
|---|---:|---:|---:|
| Trước khi áp nền, kỳ vọng cho phép | 27/27 | Chưa đo | 170,68 / — |
| Chính sách nền | 27/27 | 9/9 | 126,12 / 79,42 |
| Xóa quy tắc | 24/27 | 0/9 | 128,73 / 88,98 |
| Áp ba quy tắc theo từng nguồn | 27/27 | 0/9 | 126,85 / 90,46 |
| Hoàn tác bản vá | 24/27 | Chưa đo | 129,66 / — |
| Khôi phục nền | 27/27 | 9/9 | 126,86 / 81,44 |

Sau sửa, checkoutservice, frontend và recommendationservice truy cập được danh mục qua TCP 3550. Nguồn npg-outsider vẫn bị chặn. Chính sách nền cho phép mọi nguồn có nhãn npg-application=online-boutique. Nhóm đo riêng chín nguồn có nhãn này chưa khai báo tới đích trên trong TAM chính, kể cả Pod thăm dò mô phỏng chính productcatalogservice. Tất cả đã mất quyền khi xóa quy tắc và vẫn bị chặn sau sửa. Chưa có căn cứ xác định nghiệp vụ cần cả chín quyền. Hoàn tác tái hiện đúng ba lỗi ban đầu, còn khôi phục nền trả lại kết nối cho cả hai phạm vi.

[198 lần thử chính qua 10 lượt](catalog-patch-runtime.json) gồm 6 × 27 và 4 × 9. Hiện tượng khớp TAM nhưng khác chính sách nền cũng xuất hiện ở TeaStore. Đây là hai ca chọn có chủ đích, không tính vào tỷ lệ thành công của mô hình hoặc số cặp EC2.

### Phát lại từ gói gốc

Giải nén NetPolGuard-Catalog-retry-shop-50513193296-1.zip vào catalog và NetPolGuard-CatalogPatch-retry-shop-50516726071-1.zip vào patch. Đặt PYTHONPATH gồm src và thư mục dự án. Từ gốc dự án chạy hai lệnh sau với thư mục đầu ra mới.

```text
python -m scripts.catalog_patch_screen catalog/trial screens-new
python -m scripts.tea_patch_trial patch/trial --catalog
```

Bước đầu dựng lại bảy phương án. Bước sau kiểm tra mã băm chính sách được chọn, cấu hình ứng dụng và bằng chứng của từng lượt. Để đo mới, chọn catalog-patch trong quy trình Full matrix confirmation on kind.

## Đối chiếu đề xuất cục bộ với đúng lượt quan sát

Tệp do lệnh local tạo có thêm trường provenance. Lệnh screen kiểm tra định dạng ba trường provider, model và digest cho đề xuất model-import. Các trường này do bên sinh đề xuất khai báo, chưa chứng minh nguồn gốc mô hình. Nội dung bản vá, yêu cầu người duyệt và liên kết với TAM, OAM vẫn phải khớp.

Ở hai ca blocked và open, OAM dùng để sinh đề xuất nằm trong gói 44039653230. OAM đo lại khi xác minh ở gói 44660099443 có mã băm khác. Khi dùng đúng đầu vào, [cả bốn đề xuất](rq3-original-screens.json) của hai phương pháp đều đạt bước sàng lọc ngoại tuyến. Dùng OAM đo lại để thay thế OAM gốc khiến cả hai đề xuất mô hình bị từ chối. Kết quả phát lại không tăng số lượt suy luận hay xác minh trên cụm.

```text
python -m scripts.replay_rq3_same_input ../../NetPolGuard-Demo-RQ3-1712/data screens-new.json --evidence-root ../../KLTN/results/remediation-runtime-20261117-44039653230/aws-lab-44039653230-1/evidence/runtime/remediation
```

### Bộ đầu vào nhiều nguồn

[Bảng kê](rq3-group-inputs.json) ghi mã băm của năm tệp mỗi ca. Tạo lại từ hai gói 50497948753 và 50513193296 đã giải nén bằng `python -m scripts.rq3_group_inputs tea/trial catalog/trial group-inputs`. Gói NetPolGuard-RQ3-group-inputs-937228e3.zip không chứa lời giải theo quy tắc.

Yêu cầu phiên bản ingress-semantics-v3 nêu một quan hệ trọng tâm (r008 TeaStore hoặc r006 Online Boutique) và toàn bộ 21 hoặc 27 kỳ vọng. Mô hình không nhận danh sách đầy đủ các sai lệch đã quan sát. Phương pháp gộp quy tắc dùng các mã quan hệ đã biết. Hai phương pháp cùng nguồn quan sát nhưng khác lượng thông tin được cung cấp. Chỉ dùng hai ca này để khảo sát khả năng khôi phục nhiều quan hệ. Chưa chạy mô hình trên hai ca, chưa thể so sánh tỷ lệ thành công. Độ dài yêu cầu 10.757 và 12.340 ký tự thỏa giới hạn đầu vào cục bộ, chưa xác nhận số token thực tế.

### So sánh theo cùng danh sách sai lệch

Tùy chọn `--group-missing` tạo phiên bản ingress-group-v1. Từ OAM toàn ma trận và TAM, chương trình lấy tất cả quan hệ chưa khớp, sắp theo mã rồi ghi vào observedDrift. Chỉ xét 2–16 quan hệ thiếu quyền cùng đích, cùng không gian tên, trên một chính sách Ingress rỗng đã xác định. Không dùng mã ca, tên ứng dụng hay nhãn tham chiếu để chọn quan hệ. Phương pháp theo quy tắc tạo từng quyền riêng cho một nguồn, giao thức và cổng để tránh vô tình cấp mọi tổ hợp nguồn và cổng. Quy tắc cấp trùng quan hệ phải từ chối trong TAM sẽ bị loại khỏi bước đề xuất bằng cách từ chối cả bản vá.

[Bộ dữ liệu phiên bản mới](rq3-paired-v1.json) dùng cùng TAM, OAM và chính sách lỗi với phiên bản cũ. Chạy lại lệnh tạo gói ở trên với thư mục đầu ra mới và thêm `--group-missing`. Gói NetPolGuard-RQ3-paired-v1-54e9bdc9.zip chứa hai thư mục tea và catalog. Từ gốc dự án với gói đã giải nén ở paired, có thể kiểm tra ngoại tuyến như sau.

```powershell
$env:PYTHONPATH = 'src;.'
foreach ($app in 'tea','catalog') {
    $d = "paired/$app"
    $target = (Get-Content "$d/request.json" -Raw | ConvertFrom-Json).target.relationId
    $inputs = @('--group-missing','--tam',"$d/tam.json",'--oam',"$d/oam.json",'--policy',"$d/policy.json",'--relation',$target)
    python -m netpolguard.remediation request @inputs --output "$app-request"
    python -m netpolguard.remediation rule @inputs --output "$app-rule"
    python -m netpolguard.remediation screen --tam "$d/tam.json" --oam "$d/oam.json" --evidence "$d/evidence.json" --proposal "$app-rule/proposal.json" --output "$app-screen"
}
```

Hai bản vá sinh từ danh sách tự động có mã băm nội dung trùng với bản đã thử tại 50500956968 (TeaStore, r008 và r013) và 50516726071 (Online Boutique, r006, r012 và r016). Đây là đối chiếu hồi cứu trên hai ca phát triển. Chưa chạy lại cụm hoặc sinh đầu ra mô hình mới. Đã kiểm tra bằng dịch vụ giả lập rằng local và request nhận cùng nội dung đầu vào cho hai ca. Khi đo mô hình, dùng local với cùng tham số đầu vào và kiểm tra tệp request.json trước khi chấm. Chấm trên tất cả quan hệ, kể cả những quan hệ đã khớp ban đầu. Không gộp với phiên bản chỉ khai báo một sai lệch.

## Đối chiếu các đề xuất nhiều nguồn với quyền ngoài TAM

Nhóm phát lại hai gói kiểm chứng theo quy tắc [TeaStore](https://github.com/hutusnov/KLTN/actions/runs/50500956968) và [Online Boutique](https://github.com/hutusnov/KLTN/actions/runs/50516726071). Nhóm so sánh chính sách lỗi và chính sách sau sửa với [bốn đề xuất tại 00a061f9](https://github.com/hutusnov/KLTN/tree/00a061f93f4d35ddab39090cf69931f18f92a26a/docs/sprint-8/grouped/trial). Hai bản theo quy tắc trùng nội dung chính sách trước và sau với lượt cũ. Hai bản Qwen gộp nhiều nguồn vào một quy tắc nên không thể dùng kết quả thực thi cũ để chấm chúng.

| Đích | Cảnh báo trong TAM được dự đoán khắc phục bởi mỗi phương pháp | Kết nối ngoài TAM vẫn bị chặn theo mô hình | Kết nối ngoài TAM mới bị chặn trong tập kiểm tra |
|---|---:|---:|---:|
| teastore-recommender | 2/2 | 5/5 | 0 |
| productcatalogservice | 3/3 | 9/9 | 0 |

Các kết nối ngoài TAM được chọn vì đã mất quyền khi tạo lỗi. Chúng từng hoạt động khi áp chính sách nền. Cả hai phương pháp chỉ khôi phục các quyền nêu trong TAM ở hai ca này. Đây là dự đoán trên ảnh chụp nhãn và chính sách, chưa xác nhận bốn đề xuất mới bằng Kubernetes. Không suy rộng cho mọi nguồn ngoài TAM. [Kết quả theo nguồn và mã băm](rq3-group-scope.json).

Để tái lập, dùng group-new theo hướng dẫn tạo bộ ingress-group-v1, thư mục trial của nhánh Việt tại 00a061f9 và hai thư mục trial của các lượt kiểm chứng quy tắc ở trên. Lệnh cần thư mục gốc của kho làm thư mục hiện hành.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.rq3_group_scope group-new ../viet/docs/sprint-8/grouped/trial tea-patch/trial catalog-patch/trial scope-new.json
```

### Đối chiếu trên lần quan sát thứ hai

Trước khi thử trên cụm, nhóm cố định mã băm toàn bộ bốn đề xuất của phiên bản 00a061f9. Khi đọc lại đề xuất của mô hình, chương trình đối chiếu chính sách trong candidate.yaml với chính sách trong proposal.json. Đổi nội dung đề xuất, kể cả phần giải thích, sẽ làm phép kiểm tra dừng.

[Phép kiểm tra ngoại tuyến](rq3-group-transfer.json) dùng lại dữ liệu trước sửa của hai đợt thử quy tắc. Mỗi ứng dụng có hai lần quan sát khác mã lượt và khác OAM trên cùng TAM. Nhóm giữ nguyên chính sách lỗi, nội dung bản vá và thông tin nguồn, chỉ tạo cấu trúc tạm trong bộ nhớ để đối chiếu với OAM thứ hai. Cả bốn bản đều cho cùng tập cảnh báo dự kiến được khắc phục ở hai lần quan sát. Đây vẫn là hai ca được dùng lại, không phải bốn ca mới. Phép kiểm tra không cấp quyền áp dụng, không gọi lại mô hình và không xác minh khả năng Kubernetes chấp nhận bản vá.

Dùng cùng bốn thư mục với lệnh trên và chọn tên đầu ra mới.

```powershell
python -m scripts.check_group_transfer group-new ../viet/docs/sprint-8/grouped/trial tea-patch/trial catalog-patch/trial transfer-new.json
```

### Kiểm tra cấu hình trước khi thử bản vá

Dùng lệnh check_group_transfer ở trên với dữ liệu nhánh work/viet-rq3-dec20 tại 89c41ba8. [Kết quả ngoại tuyến](rq3-group-transfer.json) giữ mã băm đề xuất gốc và ghi thêm mã băm toàn bộ cấu hình lỗi (failedSnapshot), cấu hình sau khi thay đúng một NetworkPolicy (stagedSnapshot) và thứ tự 10 giai đoạn dự kiến (stages). Mỗi cặp phương pháp dùng cùng cấu hình lỗi. Cả TeaStore và Online Boutique đều cho hai cấu hình sau sửa có mã băm khác nhau. Vì vậy cần đo riêng từng bản vá, kể cả khi cùng giải quyết các cảnh báo theo dự đoán.

Chưa gửi cấu hình lên Kubernetes. Mỗi lượt xác minh cần đo trạng thái ban đầu, tái hiện lỗi, áp dụng bản vá trong cụm thử nghiệm, kiểm tra các quan hệ trong và ngoài TAM, hoàn tác để tái hiện lỗi rồi khôi phục cấu hình ban đầu. Tách kết quả ngoài TAM khỏi tiêu chí khớp TAM.

### Xác minh đề xuất đã lưu trong cụm cô lập

Chế độ thử riêng trong scripts.tea_patch_trial đọc dữ liệu ở docs/sprint-8/grouped/trial của phiên bản 89c41ba8. Với mỗi ứng dụng, chuẩn bị hai cụm kind tạm độc lập hoặc tạo lại cụm sạch giữa hai lần đo. Chỉ dùng cụm thử nghiệm đã được duyệt, một nút npg-synthetic-control-plane, ngữ cảnh kind-npg-synthetic và Cilium sẵn sàng. Chương trình kiểm tra cụm trước khi tạo tài nguyên. Quy trình bên ngoài phải lưu dữ liệu và hủy cụm sau mỗi lượt kể cả khi có lỗi.

Trước khi chạy thử, chương trình đối chiếu mã băm đề xuất, chính sách lỗi, cấu hình sau sửa và danh sách mười giai đoạn. Khi tái hiện lỗi, chương trình loại hai mã lượt đã dùng trong bước sàng lọc và loại OAM gốc. Cần tái hiện đúng tập cảnh báo trước khi thử chính sách đã lưu. Tệp frozen.json giữ nguyên đề xuất ban đầu. Tệp proposal.json gắn cùng nội dung chính sách với OAM của lần xác minh. Không gọi lại mô hình.

Ví dụ cho TeaStore với đề xuất của mô hình, chỉ thực hiện sau khi duyệt thử nghiệm. Thư mục kết quả phải chưa tồn tại. Để dùng phương pháp theo luật, thay model bằng rule. Để thử Online Boutique, bổ sung --catalog trong cả hai lệnh.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.tea_patch_trial tea-model-new lab.kubeconfig --archive ../viet/docs/sprint-8/grouped/trial --frozen-method model --execute-isolated-lab
python -m scripts.tea_patch_trial tea-model-new --frozen-method model
~~~

Lệnh thứ hai chỉ phát lại dữ liệu. Khi báo cáo, kiểm tra riêng phản hồi Kubernetes, kết quả trước sửa, sau sửa, sau hoàn tác và sau khôi phục. So sánh fixed-extra với baseline-extra và reference-extra để ghi rõ quyền ngoài TAM còn thiếu hay mới bị mất. Việc có tệp verified.json không đồng nghĩa mọi kết nối ngoài TAM đều được khôi phục. Cần người xem xét trước khi sử dụng bản vá. Chưa có kết quả chạy cụm mới cho bốn đề xuất này.

### Chuẩn bị bốn lượt trên GitHub Actions

Tệp [scope-retry.yml](../../.github/workflows/scope-retry.yml) chỉ nhận yêu cầu thủ công. Tại phiên bản main 3c9ca8b9, tệp này chưa có trên nhánh mặc định. Chưa thể coi đây là quy trình đã sẵn sàng trên giao diện Actions. Sau khi tích hợp, chọn đúng phiên bản mã cần thử và chạy riêng từng dòng sau khi được duyệt.

| scenario | frozen_method | confirm_isolated | Dữ liệu cần đối chiếu |
|---|---|---|---|
| tea-patch | rule | true | tea/rule |
| tea-patch | model | true | tea/model |
| catalog-patch | rule | true | catalog/rule |
| catalog-patch | model | true | catalog/model |

Giữ frozen_method ở disabled và confirm_isolated ở false để tái lập quy trình cũ. Chế độ mới đọc dữ liệu từ phiên bản 89c41ba8 và kiểm tra cấu hình trước khi tạo cụm. Mỗi yêu cầu chạy một phương pháp cho một ứng dụng. Cần lưu tệp kết quả trước hạn 14 ngày, gồm proposal-commit.txt, screened.json, tools.txt, kind.yaml, thư mục trial và nhật ký Pod. Kiểm tra cả trạng thái bước hủy cụm. Nếu một lượt bị dừng, ghi nhận giai đoạn cuối cùng và lý do thiếu dữ liệu thay vì tính là bản vá đã xác minh.

Kiểm tra ngoại tuyến bằng python -m unittest discover -s tests -p test_frozen_dispatch.py. Bộ thử dùng Bash để kiểm tra 24 tổ hợp đầu vào, thay lệnh Python bằng hàm in tham số khi kiểm tra lựa chọn ứng dụng. Việc kiểm tra mã băm trên bốn bộ dữ liệu gốc cũng đã thực hiện cục bộ. Các kiểm tra này chưa đánh giá việc áp dụng chính sách trên Kubernetes.

### Bốn đề xuất có khác nhau về quyền truy cập không?

Mỗi cặp đề xuất sửa cùng một chính sách bị mất toàn bộ quy tắc cho phép kết nối vào. [Đối chiếu tĩnh](rq3-group-grants.json) giữ nguyên tên chính sách, không gian tên và bộ chọn đích. Với mỗi quy tắc, chương trình ghép từng bộ nhãn nguồn với từng giao thức và cổng, loại trùng rồi so sánh hai tập theo cả hai chiều.

| Đích | Nguồn được cả hai bản vá cho phép | Số quy tắc Qwen3 / theo luật |
|---|---|---:|
| teastore-recommender, TCP 8080 | run là teastore-recommender hoặc teastore-webui, cùng có app là teastore | 1 / 2 |
| productcatalogservice, TCP 3550 | app là checkoutservice, frontend hoặc recommendationservice | 1 / 3 |

Hai bản vá của mỗi ca có cùng tập quyền trong phạm vi bộ chọn nhãn chính xác và cổng nêu trên. Cách nhóm quy tắc khác nhau chưa cho thấy lợi thế về khả năng sửa lỗi. [Phân tích ngoài TAM](rq3-group-scope.json) còn dự đoán cả hai cách đều để lại 5 kết nối bị chặn ở TeaStore và 9 ở Online Boutique so với cấu hình chuẩn. Các kết nối này đã bị chặn trước khi sửa. Cần người phụ trách xác nhận quyền nào thực sự cần thiết trước khi mở rộng TAM.

Để tái lập, dùng bản nguồn đề xuất tại `89c41ba8` của nhánh `work/viet-rq3-dec20` trong thư mục bên cạnh tên viet. Từ kho mã thực nghiệm với PYTHONPATH gồm src và thư mục gốc, chạy `python -m scripts.rq3_group_grants ../viet/docs/sprint-8/grouped/trial grants-new.json`. Chương trình kiểm tra mã băm của cả bốn đề xuất và đối chiếu YAML của mô hình. Kết quả không thay thế việc áp dụng bản vá và đo kết nối trên cụm cô lập.

### Bằng chứng Kubernetes chấp nhận bản vá

Ở lượt dùng `--frozen-method`, chương trình lưu phản hồi JSON của lệnh áp dụng đúng NetworkPolicy mục tiêu trong `trial/patch-apply.json`. Khi phát lại, chương trình kiểm tra mã băm yêu cầu, loại tài nguyên, tên, không gian tên, nội dung spec, UID, resourceVersion và generation. Phản hồi phải được ghi sau khi đo reference-extra và trước khi đo fixed. Trường apiAcceptance trong verified.json tóm tắt bằng chứng này.

Nếu Kubernetes trả về spec khác bản đề xuất, lượt thử cần được rà soát kể cả khi lệnh áp dụng thành công. Việc thiếu phản hồi chưa chứng minh API từ chối. Xem thêm lỗi của lệnh và giai đoạn cuối cùng đã chạy. Một phản hồi hợp lệ cũng chưa chứng minh kết nối đã được khôi phục. Cần đối chiếu riêng fixed, fixed-extra, rollback và restore. Hai lượt lịch sử 50500956968 và 50516726071 vẫn dùng định dạng cũ. Không bổ sung phản hồi giả định cho các lượt này.

## Train Ticket – Phạm vi áp dụng của phương pháp theo quy tắc

[Hồ sơ phát lại](rq3-ticket-rules.json) sử dụng OAM toàn ma trận đã đo trên từng nhóm dịch vụ của Train Ticket. Trong [16 lượt cũ](ticket-coverage.json) có chín ca khác nhau. Đổi thứ tự chạy hai chiến lược không tạo thêm loại lỗi. Chương trình lấy chính sách đã thay đổi làm đầu vào và dùng NP-Guard để dự đoán kết nối sau khi thay bằng bản đề xuất. Chính sách nền chỉ dùng để xác định tài nguyên thay đổi và đối chiếu.

| Nhóm | Ca khác nhau | Lượt | Kết quả phân tích tĩnh |
|---|---:|---:|---|
| Thừa quyền (station, extra-peer, train-extra) | 3 | 5 | Cả ba có đề xuất. Bảng kết nối do NP-Guard dự đoán trùng với cấu hình nền. |
| Thiếu quyền đơn lẻ (config, peer-mismatch, price-peer) | 3 | 5 | Cả ba có đề xuất. Các quan hệ trong TAM của nhóm dịch vụ dự kiến khớp. Lần lượt 1, 4 và 3 cặp nguồn đích vẫn mất kết nối so với nền. |
| Thiếu quyền nhiều nguồn (price-wide) | 1 | 2 | r003 và r014 cùng bị chặn. Chính sách còn quy tắc cho phép lưu lượng vào, trong khi bộ sửa theo nhóm yêu cầu danh sách rỗng. Không sinh bản vá. |
| Đối chứng (equivalent-peer, price-equivalent) | 2 | 4 | Không có cảnh báo và không sinh bản vá. |

Bộ sửa đưa ra đề xuất cho 6/7 ca có lỗi. Ví dụ, trong ca config, kết nối TCP 27017 từ ts-station-mongo đến ts-config-mongo có ở cấu hình nền, mất sau thay đổi và theo dự đoán vẫn bị chặn sau sửa. Các khác biệt còn lại đều đã xuất hiện trước khi sửa. Cần xác định nhu cầu nghiệp vụ trước khi mở lại quyền. Chưa áp dụng các đề xuất này lên cụm, chưa so sánh với mô hình trên cùng đầu vào và chưa khảo sát toàn bộ Train Ticket. Không cộng các ca này vào tỷ lệ xác minh thành công của RQ3.

Từ thư mục gốc, dùng thư mục chứa ZIP gốc, tệp thực thi đã đối chiếu mã băm và thư mục đầu ra mới. Mỗi lượt lưu cấu hình, danh sách kết nối, đề xuất nếu có và chênh lệch so với nền.

~~~powershell
python -m scripts.rq3_ticket_rules ../.. ../npguard-compare/deps/bin/netpolicy.exe ../ticket-rules-replay
~~~

### Đầu vào cho mô hình trên Train Ticket

[Danh sách đầu vào](rq3-ticket-inputs.json) lấy lượt xuất hiện đầu tiên theo thứ tự trong scripts/ticket_runtime_coverage.py của từng ca, không chọn theo thời gian hay kết quả đề xuất. Sáu ca đủ điều kiện gồm config, peer-mismatch, price-peer (thiếu quyền) và station, extra-peer, train-extra (thừa quyền). Giữ hai ca đối chứng và ca price-wide ngoài phạm vi trong danh sách. Đây là bộ khảo sát đã xem kết quả theo quy tắc. Không tính làm tập đánh giá độc lập.

Lệnh đầu chỉ chuẩn bị dữ liệu từ ZIP gốc. Lệnh thứ hai cần dịch vụ Ollama cục bộ đã có qwen3:4b tại 127.0.0.1:11439. Dùng thư mục đầu ra mới. Chưa chạy suy luận trên sáu ca này.

~~~powershell
python -m scripts.rq3_ticket_inputs ../.. ../ticket-packet
python -m scripts.rq3_ticket_inputs ../ticket-packet ../ticket-generations --infer-local
~~~

Trước khi liên hệ dịch vụ, chương trình đối chiếu mã băm TAM, OAM, chính sách đang lỗi và yêu cầu, sau đó tạo lại yêu cầu để so sánh. Không chuyển chính sách nền hoặc bản vá theo quy tắc vào yêu cầu. Mỗi ca gọi tối đa một lần với cửa sổ ngữ cảnh 8.192 token. Lưu kết quả từ chối và lỗi, kiểm tra phiên bản mô hình theo mã băm. Trạng thái prepared-unverified chỉ cho biết bản vá đã qua bước sàng lọc cục bộ. Cần kiểm chứng riêng trên Kubernetes.

Đợt Train Ticket yêu cầu qwen3:4b có mã SHA-256 của bản kê mô hình là 359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7, trùng với [hồ sơ trước](rq3-history.json). Chương trình kiểm tra mã này khi bắt đầu và trước từng lần gửi yêu cầu. Kiểm tra bản lưu cục bộ ngày 24/12/2026 cho thấy kích thước và SHA-256 của cả năm tệp trùng với bản kê, trong đó tệp trọng số có 2.497.280.480 byte. Việc kiểm tra tệp không xác nhận mô hình đã chạy.

## Phạm vi xác minh sáu bản vá Train Ticket

[Đối chiếu từng chính sách](rq3-ticket-scope.json) cho thấy bốn bản vá của config, station, peer-mismatch và extra-peer trùng với các bản vá đã được [kiểm chứng trên cụm kind ở phiên 50491173750](ticket-rule.md). Mã băm của TAM, chính sách gây lỗi và bản vá cùng khớp, quan hệ mục tiêu và chiều sai lệch giống nhau. Mã băm OAM khác nhau vì lấy từ hai lượt quan sát riêng. Phép đối chiếu này không tạo thêm lượt chạy trên cụm.

| Ca | Phạm vi đã đo sau sửa trên kind | Sai lệch còn lại theo NP-Guard trên 216 quan hệ | Quyền còn thiếu so với nền trên toàn cấu hình |
|---|---|---|---:|
| config | Khớp 6/6 | Không có | 65 |
| station | Khớp 6/6 | Không có | 0 |
| peer-mismatch | Khớp 13/13 | Không có | 66 |
| extra-peer | Khớp 13/13 | Không có | 0 |
| price-peer | Chưa xác minh | r014 thiếu quyền | 65 |
| train-extra | Chưa xác minh | Không có | 0 |

Cột cuối xét cả quyền ngoài TAM. Trong ca price-peer, một trong 65 quyền còn thiếu nằm trong TAM đầy đủ. Không cộng các cột với nhau. Các quyền còn thiếu đã mất khi đưa lỗi vào cấu hình. Phân tích tĩnh không ghi nhận quyền bị mất thêm hoặc cấp thêm do sáu bản vá.

**Vì sao sửa được đích mà vẫn còn lỗi?** Chính sách app-ts-price-service trong price-peer và price-wide giống nhau. Cả r003 từ ts-admin-basic-info-service và r014 từ ts-basic-service đều yêu cầu truy cập ts-price-service qua TCP 16579. Nhóm dịch vụ của price-peer thiếu ts-basic-service nên chỉ r003 xuất hiện trong đầu vào khắc phục. Bản vá dự kiến khôi phục r003 nhưng vẫn chặn r014. Khi mở rộng nhóm dịch vụ trong price-wide, quan sát trước sửa đã phát hiện cả hai sai lệch. Chưa có phép đo sau sửa với nhóm mở rộng.

Do đó cần phân biệt ba kết quả. Sáu bản vá dự kiến khớp TAM thu hẹp, năm bản dự kiến khớp TAM 216 quan hệ và bốn bản có bằng chứng sau sửa trên cụm ở phạm vi thu hẹp. Đây là ba mức bằng chứng cho cùng sáu bản vá. Hai ca chưa có phép đo sau sửa vẫn để trạng thái chưa xác minh.

~~~powershell
python -m scripts.rq3_ticket_scope ../.. ../npguard-compare/deps/bin/netpolicy.exe ../ticket-scope-replay
~~~

Thư mục đầu vào chứa NetPolGuard-TrainTicket-16pairs-2673d30e.zip và NetPolGuard-TrainTicket-RQ3-50491173750.zip. Chương trình kiểm tra mã băm, dựng lại kết quả từ cả hai gói, lưu từng chênh lệch quyền theo nguồn, đích, giao thức và cổng trong thư mục mới. Không cần truy cập cụm.

### Rà soát đích dùng chung trước khi thử bản vá

Khi có TAM rộng hơn, dùng tùy chọn --review-tam ở bước screen. Giữ nguyên TAM đã dùng để đo ở --tam. TAM rà soát phải chứa nguyên vẹn các thành phần và quan hệ của TAM đã đo. Chương trình từ chối nếu cùng mã quan hệ nhưng kỳ vọng hoặc thông tin nguồn, đích bị thay đổi.

~~~powershell
python -m netpolguard.remediation screen --tam "$Trial/tam.json" --oam "$Trial/reference/synthetic/oam.json" --evidence "$Trial/reference/synthetic/evidence.json" --proposal "$Proposal" --review-tam "$FullTam" --output "$NewOutput"
~~~

Trong screen.json, scopeReview.unmeasuredAtSelectedDestinations liệt kê các quan hệ bổ sung có đích khớp bộ chọn theo nhãn khai báo. Trường grantedByCandidateOnDeclaredLabels chỉ xét quyền do riêng chính sách đề xuất cấp. Nhãn thực tế có thể đầy đủ hơn, chính sách khác có thể cùng cấp quyền và chiều đi có thể bị hạn chế. Khi additionalReviewRequired bằng true, cần kiểm tra những quan hệ liệt kê trước khi kết luận về phạm vi rộng hơn. Mã thoát 0 của screen vẫn chỉ xác nhận qua bước sàng lọc trên phạm vi ban đầu. Phải xem xét thủ công ngay cả khi danh sách trống.

[Kết quả trên mười lượt có đề xuất](rq3-ticket-scope-review.json) ghi nhận r014 ở cả hai lượt price-peer và r017, r102, r108 ở cả hai lượt train-extra. [Phân tích toàn cấu hình](rq3-ticket-scope.json) dự đoán chỉ r014 còn thiếu quyền. Sáu lượt còn lại không có quan hệ bổ sung cùng đích trong TAM 216 quan hệ. Tính năng được bổ sung sau phân tích hồi cứu, không tham gia các phép đo thời gian trước đó.

## Chuẩn bị gợi ý chỉnh sửa cho Pull Request

Với một tệp YAML chỉ chứa một NetworkPolicy, người duyệt có thể tạo gợi ý từ kết quả verify của cụm cô lập. Chạy tại gốc kho ở đúng phiên bản được duyệt. Dùng mã commit đầy đủ của đầu PR đã kiểm tra, đường dẫn tương đối của tệp chính sách và thư mục đầu ra mới.

~~~powershell
python -m netpolguard.remediation.suggestion --commit "$ReviewedCommit" --path "$PolicyPath" --tam "$Tam" --proposal "$Proposal" --verification "$Verification" --output "$ReviewDir"
~~~

Chỉ dùng verification.json lấy từ lần kiểm chứng tin cậy của nhóm. Mã băm giúp đối chiếu các tệp, không chứng thực nguồn phát hành. Kết quả phải ghi nhận API chấp nhận, sửa đúng đích, đủ quan sát, toàn TAM khớp, không có sai lệch mới và kiểm tra lại thành công sau hoàn tác. Các hồ sơ cũ thiếu proposalSha256 hoặc tamSha256 không đủ điều kiện. Không điền thêm trường vào hồ sơ cũ.

Tệp review.json ghi commit, đường dẫn và dải dòng của toàn bộ tài liệu. Tệp suggestion.md chứa khối đề xuất chỉnh sửa. Người duyệt cần xác nhận commit của PR còn khớp, toàn bộ dải dòng có thể được nhận xét trên phần thay đổi, kiểm tra các quyền ngoài TAM rồi mới cân nhắc đưa gợi ý vào PR. Nếu chỉ một phần tệp xuất hiện trong phần thay đổi, không dán toàn bộ gợi ý vào một dòng. Với tệp nhiều tài nguyên, có chú thích hay siêu dữ liệu bổ sung, cần rà soát thủ công để tránh mất nội dung. Chính sách thử nghiệm có không gian tên khác chính sách trong kho cũng bị từ chối.

Lệnh chỉ tạo tệp cục bộ, không liên hệ GitHub, không đặt trạng thái CI, không tự sửa tệp hay hợp nhất PR. Đã kiểm thử ngoại tuyến đường dẫn Git và các điều kiện từ chối. Chưa xác minh việc đăng gợi ý trên PR thực tế.

### Kiểm tra phạm vi trước khi xuất gợi ý

Khi có TAM rộng hơn, thêm `--review-tam "$WideTam"` vào lệnh xuất gợi ý. TAM này phải giữ nguyên các đơn vị triển khai và quan hệ đã đo. Nếu còn quan hệ chưa đo đến đích mà chính sách chọn theo nhãn khai báo, công cụ ghi `additional-review-required` vào `review.json`, trả mã khác 0 và không tạo `suggestion.md`. Cần kiểm tra các quan hệ đó và xác minh lại bản vá trên phạm vi mở rộng. Nếu bỏ tùy chọn này, `scopeReview` có giá trị null và kết luận chỉ áp dụng cho TAM đã đo.

[Đối chiếu price-peer](rq3-price-review.json) dùng bản vá quy tắc của ca 13 quan hệ. Cả TAM 17 và 216 quan hệ đều bổ sung cùng một kết nối đến dịch vụ giá vé mà bản vá chưa cấp quyền, từ ts-basic-service qua TCP 16579 (r014). Đây là một thiếu sót có sẵn trong [chính sách sau thay đổi](rq3-ticket-scope.json). Phép kiểm tra chỉ xét một chính sách chiều vào và nhãn khai báo. [Hai lượt đo trên cụm](train-ticket-pilot.md) xác nhận lỗi của chính sách trước khi sửa ở phạm vi 17 quan hệ. Chưa đo bản vá này trên toàn bộ 216 quan hệ.

Để tái lập, dùng tệp đề xuất từ thư mục `ticket-price-peer-50642984717-1` của lần phát lại bản vá quy tắc.

~~~powershell
python -m scripts.review_price_scope ticket-price-peer-50642984717-1/proposal.json price-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-price-review.json price-local.json
~~~

### Thử bổ sung quyền theo nhóm khi chính sách đã có quy tắc

Mục tiêu là kiểm tra liệu có thể sửa cả hai lỗi trong price-wide mà vẫn giữ quyền truy cập của giao diện. Bộ quy tắc ban đầu từ chối ca này vì danh sách quy tắc chiều vào chưa rỗng. Nhóm thử một biến thể riêng sau khi đã biết ca lỗi. Kết quả ban đầu và tập so sánh với mô hình được giữ nguyên.

Hai OAM toàn ma trận trong [lượt 50645625007](train-ticket-pilot.md) đều bao phủ 17 quan hệ. Chương trình chỉ xét từ 2 đến 16 sai lệch thiếu quyền ở cùng một đích, cùng không gian tên, khi quan sát đầy đủ. Với từng nguồn thiếu quyền, chương trình thêm một quy tắc theo nhãn nguồn, giao thức và cổng. Cả hai OAM tạo cùng [bản vá và kết quả phân tích](rq3-price-extension.json). Bản vá giữ quyền của ts-ui-dashboard, bổ sung ts-admin-basic-info-service (r003) và ts-basic-service (r014) đến ts-price-service qua TCP 16579.

| So với chính sách nền theo NP-Guard | Trước sửa | Sau sửa |
|---|---:|---:|
| Kết nối bị chặn trong TAM 216 quan hệ | 2 | 0 |
| Kết nối bị chặn ngoài TAM | 64 | 64 |
| Kết nối được mở thêm so với nền | 0 | 0 |

Đối chiếu từng kết nối cho thấy hai quyền được khôi phục và 64 kết nối còn bị chặn đã bị chặn từ trước khi sửa. TAM không quy định 64 kết nối này nên chưa thể kết luận chúng cần được phép. Kết quả chỉ dự đoán trên cấu hình tĩnh. Hai lần phát lại cùng ca không được tính là hai lỗi độc lập. Chưa áp dụng bản vá lên Kubernetes hoặc xác minh bằng thăm dò sau sửa.

Đặt hai gói ZIP đã xác minh của lượt 50645625007 trong thư mục đầu vào. Chương trình kiểm tra mã băm từng gói và tệp thực thi NP-Guard, lưu hai đề xuất, kết quả phân tích và danh sách chênh lệch trong thư mục mới.

~~~powershell
python -m scripts.replay_price_extension ../.. ../npguard-compare/deps/bin/netpolicy.exe price-replay
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-price-extension.json price-replay/summary.json
python -m unittest discover -s tests -p test_price_extension.py
~~~

### Xác minh price-wide trên kind (chưa chạy)

Trong [quy trình kiểm tra bản vá](../../.github/workflows/ticket-rule.yml), chọn thủ công `suite=price-wide` để chạy riêng một cụm, giới hạn 25 phút. Giá trị mặc định `original` vẫn chỉ chạy bốn ca cũ. Lưu mã commit và gói `rule-price-wide-<run_id>-<run_attempt>` để đối chiếu.

| Giai đoạn | Kết quả cần kiểm tra trên 17 quan hệ |
|---|---|
| Mở kết nối | Khớp TAM dành cho cấu hình mở |
| Cấu hình nền | Khớp TAM của ứng dụng |
| Gây lỗi | Chỉ r003 và r014 thiếu quyền |
| Áp bản vá | Cả 17 quan hệ khớp, gồm r133 được phép và r191 bị chặn |
| Hoàn tác bản vá | Đúng hai sai lệch ban đầu xuất hiện lại |
| Khôi phục nền | Cả 17 quan hệ khớp |

Bản vá phải được tạo lại từ OAM toàn ma trận mới và khớp chính sách cùng mã băm của cả hai lần phát lại. Bước đối chiếu kiểm tra cả danh tính Pod, chính sách, thứ tự đo và việc dọn Pod thăm dò. Sau khi giải nén gói, chạy `python -m scripts.audit_ticket_rule --single price-wide evidence/trial replay.json` nếu thư mục thử nghiệm nằm ở `evidence/trial`. So sánh với `evidence/audit.json`. Thiếu kết quả hoặc khác dự kiến thì chưa xác nhận bản vá. Ngay cả khi đạt, phạm vi đo vẫn chỉ gồm 17 quan hệ.

Kiểm tra ngoại tuyến đã tạo lại đúng bản vá từ hai OAM lịch sử và tái lập kết quả sáu giai đoạn của bốn ca gốc trong gói 50491173750. Hai OAM của price-wide có trước bản vá, nên không chứng minh bản vá hoạt động trên cụm.
