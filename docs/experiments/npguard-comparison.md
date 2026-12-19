# Đối chiếu phân tích tĩnh với kết nối quan sát được

**Kết quả.** Trong 18 ca thay đổi chính sách của [vòng nhỏ đầu tiên](s2-small-r1/README.md), tập sai lệch và chiều sai lệch tính từ cấu hình trùng với kết quả thăm dò toàn ma trận trên 47 quan hệ có thể đối chiếu. Có 12 ca thiếu quyền, 4 ca thừa quyền và 2 ca không có sai lệch. Mỗi ca gây lỗi chỉ ảnh hưởng một quan hệ trong TAM. Xem [từng ca](npguard-comparison.json).

| Ứng dụng | Quan hệ trong TAM | Đối chiếu mỗi ca | Đối tượng bị thay đổi |
|---|---:|---:|---|
| TeaStore | 21 | 20 | teastore-auth |
| Online Boutique | 27 | 27 | adservice |

## Quy mô vừa, vòng 1 ngày 18/12/2026

Đã chạy lại NP-Guard v1.4.4 trên cấu hình nền và 18 cấu hình sau thay đổi ở quy mô vừa. Dữ liệu thực thi lấy từ [bốn đợt đo đã lưu](s2-medium-r1.md), chỉ dùng kết quả toàn ma trận. Trên 47/48 quan hệ có thể đối chiếu, cấu hình nền không có sai lệch và [18/18 ca](npguard-medium-r1.json) trùng tập quan hệ sai lệch lẫn chiều sai lệch. Có 12 ca thiếu quyền, 4 ca thừa quyền và 2 ca đối chứng khớp. Quan hệ tự kết nối TeaStore r008 bị loại khỏi so sánh và không có sai lệch trong dữ liệu thực thi.

Việc tăng số bản sao giữ nguyên 18 thay đổi chính sách. Đây là phép kiểm tra lại trên quy mô khác với cùng hai ứng dụng. Chưa có bằng chứng về lợi thế phát hiện thêm lỗi của thăm dò trong tập này. Nhãn RQ1 vẫn sơ bộ.

Dùng thư mục đầu ra mới và bốn thư mục dữ liệu đã giải nén theo thứ tự chỉ số 0–5, 6–9, 10–13, 14–17. Gói cục bộ `NetPolGuard-NPGuard-medium-R1-1812.zip` có SHA-256 `4e40365c160e8e7fa7bcc4512a7c568ec1ba0837e2caf8969d99309c9168a8ad`. Tệp metadata.json ghi mã băm công cụ, mã nguồn và các tệp đầu vào, đầu ra. Trường runtimeExecuted bằng false vì bước này dùng lại dữ liệu cụm.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.compare_npguard ./netpolicy.exe medium-new --profile medium --medium-blocks recovered/out m06/out m10/out m14/out
~~~

## Phương pháp

Dùng [NP-Guard netpol-analyzer v1.4.4, mục List command](https://github.com/np-guard/netpol-analyzer/blob/v1.4.4/README.md#list-command). Lệnh list liệt kê kết nối được phép và loại kết nối nội bộ cùng thành phần. Vì vậy, loại TeaStore r008 từ teastore-recommender đến chính thành phần này khỏi cả hai phía khi đối chiếu. Online Boutique r008 vẫn được giữ. Phép đo gốc vẫn gồm đủ 48 quan hệ. Đây là nguồn tài liệu phần mềm, không phải bài báo.

[Chương trình](../../scripts/compare_npguard.py) ghi Deployment, Service, các tài nguyên đi kèm và chính sách của cả hai ứng dụng vào một tệp YAML cho mỗi cấu hình. NP-Guard chỉ đọc cấu hình. Chương trình đối chiếu tên không gian, tên Deployment, giao thức TCP và cổng với TAM sau khi công cụ trả kết quả. Với hai đầu đã nhận diện, kết nối ngoài danh sách cho phép được xem là bị từ chối theo mô hình. Không suy ra trạng thái quan sát từ một lần hết hạn chờ.

Cấu hình nền khớp 47/47 quan hệ. Nhóm so sánh 18 × 47 = 846 lượt quan hệ sau thay đổi, trong đó 16 lượt có sai lệch và 830 lượt khớp TAM. Đã đọc lại cả 19 tệp YAML và kiểm tra nội dung với before.json và từng after.json của vòng 1. So sánh dùng cột referenceDrift của phép đo toàn ma trận, không dùng kế hoạch S2 để lọc các quan hệ.

## Phạm vi kết luận

Trên tập ca này, chưa quan sát sai lệch bổ sung nhờ thăm dò so với phân tích tĩnh. Hai phương pháp cùng sử dụng cấu hình và cùng đối chiếu với TAM của nhóm. Kết quả không xác nhận độc lập tính đúng đắn của TAM hoặc nhãn RQ1. Không dùng 846 lượt làm 846 mẫu lỗi độc lập. Chưa so sánh tốc độ hai công cụ.

Phân tích tĩnh cho biết kết nối nào được phép theo mô hình cấu hình. Thăm dò cung cấp bằng chứng về các kết nối thực sự được thử trên cụm ở thời điểm đo. RQ2 đánh giá chi phí chọn phạm vi thăm dò khi vẫn cần bằng chứng đó. Muốn kết luận về khả năng phát hiện thêm lỗi, cần ca có khác biệt giữa cấu hình và trạng thái thực thi, kèm đối chứng độc lập để loại trừ lỗi ứng dụng hoặc môi trường.

## Tái lập

Ngày 17/12/2026, Windows amd64, Go 1.27.5, Python 3.12.14, PyYAML 6.0.3. Mã nền 868f1c7d và tệp compare_npguard.py có mã băm trong [bản ghi thực nghiệm](npguard-metadata.json). Phiên bản công cụ v1.4.4 tương ứng [49264ddb](https://github.com/np-guard/netpol-analyzer/tree/49264ddb8ecaa2012f78fe56c55adeb509af3bb7). Dùng thư mục kết quả mới. Không cần kubeconfig. Gói lưu nội bộ NetPolGuard-NPGuard-static-1712.zip chứa đầu vào, đầu ra và nhật ký cho từng cấu hình.

~~~powershell
$env:PYTHONPATH = "src"
go install github.com/np-guard/netpol-analyzer/cmd/netpolicy@v1.4.4
$binary = Join-Path (go env GOPATH) "bin/netpolicy.exe"
python -m scripts.compare_npguard $binary npguard-local
git diff --no-index --ignore-cr-at-eol docs/experiments/npguard-comparison.json npguard-local/comparison.json
python -m unittest discover -s tests -p test_npguard.py
~~~

## Train Ticket, đối chiếu ngoại tuyến

Trên mã nguồn 1c1ee6bf, nhóm dùng cùng tệp thực thi NP-Guard v1.4.4 như trên. Cấu hình gốc khớp cả hai TAM. Mỗi chính sách trong 68 chính sách được sửa riêng theo ba cách. Nhóm phân tích mỗi cấu hình một lần rồi đối chiếu cùng kết quả với hai TAM. [408 dòng](npguard-ticket.csv) tương ứng với 204 thay đổi. [Thông số và mã băm](npguard-ticket.json) ghi thời gian UTC, cấu hình và phiên bản đầu vào.

| Thay đổi | Số ca | Ca có sai lệch trong TAM gốc (216 quan hệ) | Ca có sai lệch trong TAM đề xuất (225 quan hệ) |
|---|---:|---:|---:|
| Xóa quy tắc cho phép | 68 | 61 | 66 |
| Thêm nguồn ngoài dự kiến | 68 | 68 | 68 |
| Lặp lại nguồn đã có | 68 | 0 | 0 |
| Tổng | 204 | 129 | 134 |

Với từng TAM, NP-Guard và bộ phân tích nội bộ dự đoán cùng tập quan hệ sai lệch trong 204/204 ca. S2 chọn đủ các quan hệ đó trên cấu hình tĩnh. Việc bổ sung chín quan hệ giúp nhận ra thêm năm ca xóa quy tắc. Hai ca còn lại ở app-ts-delivery-service và app-ts-ui-dashboard vẫn không làm thay đổi quan hệ nào trong TAM đề xuất. Cần xác nhận nhu cầu kết nối thực tế trước khi bổ sung kỳ vọng. Hai công cụ cùng sử dụng một bộ cấu hình và TAM nên đều có thể bỏ qua liên kết chưa khai báo.

Đây là kiểm tra khả năng áp dụng cho ứng dụng thứ ba ở bước lập kế hoạch. Chưa đo kết nối hay thời gian trên cụm Train Ticket. Không cộng số ca này vào RQ1 hoặc các cặp đo RQ2.

Từ thư mục gốc, đặt PYTHONPATH=src và dùng thư mục đầu ra chưa tồn tại.

```text
python -m scripts.compare_npguard_ticket <netpolicy> <output>
```

So sánh comparison.csv với npguard-ticket.csv theo afterSha256 và tam. Cột agrees thể hiện sự trùng khớp của tập mã quan hệ. Cột missedByS2 liệt kê quan hệ sai lệch theo NP-Guard nằm ngoài kế hoạch. Dữ liệu gốc gồm input.yaml, connections.json và diagnostic.log cho 205 cấu hình kể cả cấu hình gốc.

### Vì sao có hai ca xóa quy tắc không gây sai lệch trong TAM?

[Chi tiết từng đích](ticket-scope.csv) được tính từ chênh lệch danh sách kết nối NP-Guard giữa cấu hình gốc và từng cấu hình đã xóa quy tắc. Mỗi quyền được tính theo nguồn, đích và cổng TCP. Trong [cấu hình nền của thí nghiệm](../../benchmarks/applications/train-ticket/generated/baseline.json), mỗi đích cho phép các nguồn mang nhãn npg-application=train-ticket. NP-Guard không liệt kê kết nối tới chính mình. Mỗi lần xóa quy tắc làm mất quyền từ 67 nguồn khác tới một đích.

| Phạm vi qua 68 ca xóa quy tắc | TAM gốc | TAM đề xuất |
|---|---:|---:|
| Quyền bị mất theo cấu hình | 4.556 | 4.556 |
| Trong TAM | 148 | 157 |
| Ngoài TAM | 4.408 | 4.399 |
| Ca có ít nhất một quyền bị mất trong TAM | 61 | 66 |

Tại ts-delivery-service (TCP 18808, r171) và ts-ui-dashboard (TCP 8080, r211), cả hai TAM chỉ yêu cầu từ chối npg-outsider. Sau khi xóa quy tắc, nguồn này vẫn bị từ chối. Cả 67 quyền bị mất ở mỗi đích đều nằm ngoài TAM. Thăm dò toàn ma trận cũng chỉ kiểm tra các quan hệ đã khai báo. Muốn kiểm tra thiếu quyền ở hai đích này, cần xác nhận một nguồn hợp lệ và nhu cầu truy cập trước khi thêm kỳ vọng cho phép.

Không thể suy ra 4.399 lỗi bị bỏ sót. Quyền được cấu hình cho phép chưa chứng minh ứng dụng cần kết nối đó. Tương tự, việc S2 chọn đủ các sai lệch trong TAM chưa chứng minh S2 bao phủ toàn bộ thay đổi quyền của cụm.

Để tính lại từ thư mục đầu ra gốc đã lưu, chạy lệnh sau với PYTHONPATH=src. Chương trình kiểm tra mã băm của công cụ, cấu hình và hai TAM, cho phép khác thời điểm chạy.

```text
python -m scripts.ticket_scope <output> <new-file.csv>
```

## Đối chiếu 16 đích bổ sung trước khi đo trên cụm

Đối với [48 thay đổi đã chuẩn bị](rq2-pilot.md), nhóm chạy NP-Guard trên cấu hình nền và từng cấu hình sau thay đổi, riêng cho hai quy mô. So sánh dự đoán từ NP-Guard với bộ diễn giải chính sách của nhóm trên 47 quan hệ có thể đối chiếu. Khi quyền dự kiến cho phép chuyển thành từ chối, nhóm ghi nhận thiếu quyền. Chiều ngược lại là thừa quyền.

Cả hai quy mô cho [cùng kết quả theo từng ca](npguard-extended.json). Hai phương pháp phân tích tĩnh thống nhất về tập quan hệ và chiều sai lệch ở 48/48 ca trong phạm vi này. Có 31 ca được dự đoán gây sai lệch và 17 ca giữ nguyên quyền theo TAM. Có 27 quan hệ thiếu quyền và 16 quan hệ thừa quyền. S2 chọn đủ 43 quan hệ đó trong các ca tương ứng. Hai quy mô dùng lại cùng thay đổi nên chỉ tính 48 ca.

**Ngoại lệ của phép chiếu trực tiếp.** Khi xóa quy tắc của teastore-recommender, bộ diễn giải dự đoán thiếu quyền ở cả r008 và r013 của TeaStore. NP-Guard chỉ cho phép đối chiếu r013 vì r008 có cùng thành phần nguồn và đích. Tệp kết quả giữ riêng r008 trong trường `excludedModel`. S2 vẫn chọn r008. Kết quả trên kind được trình bày riêng ở cuối tài liệu.

Hai phương pháp sử dụng cùng cấu hình đầu vào và cùng kỳ vọng TAM. Sự thống nhất chỉ là bằng chứng về tính nhất quán của dự đoán, chưa xác nhận tính đúng đắn của kỳ vọng hoặc khả năng phát hiện trên Kubernetes. Không tính vào chỉ số RQ1 hay số cặp đã đo của RQ2.

Dùng cùng tệp thực thi v1.4.4 như phần trên. Từ thư mục gốc, với biến `$Netpolicy` trỏ tới tệp thực thi, chạy lần lượt hai lệnh sau.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.compare_npguard $Netpolicy np-extra-small --profile extended-small
python -m scripts.compare_npguard $Netpolicy np-extra-medium --profile extended-medium
```

Đối chiếu `comparison.json` ở từng thư mục với `npguard-extended.json`. Tệp `metadata.json` ghi thời gian UTC, mã băm công cụ và đầu vào. Lần chạy gốc dùng mã nền fe1ae951 cùng bản sửa chương trình đối chiếu lưu trong gói NetPolGuard-NPGuard-16-dich-1712.zip. Từng thư mục cấu hình chứa YAML đầu vào, kết quả JSON và nhật ký chẩn đoán.

## Kiểm tra lại cả năm vòng nhỏ

Đọc lại 19 cấu hình trong gói NP-Guard đã lưu, gồm một cấu hình nền và 18 thay đổi. Với từng cấu hình, kiểm tra SHA-256 của ba tệp theo bảng kê trong gói, so YAML với tài nguyên dựng lại và chiếu danh sách kết nối lên TAM. Cấu hình nền khớp trên 47 quan hệ so sánh được. Dự đoán cho 18 thay đổi khớp với bảng tĩnh đã công bố.

[Đối chiếu năm vòng](s2-small-r45/static-five.json) cho thấy cả năm vòng đều có 18/18 ca trùng tập và chiều sai lệch với phép đo toàn ma trận. Chỉ loại TeaStore r008 khi so sánh. Phép đo toàn ma trận không ghi nhận sai lệch ở quan hệ này trong cả năm vòng. Online Boutique r008 vẫn được xét. Các quan hệ S2 bỏ qua không được dùng làm căn cứ kết luận khớp.

Đây là phép kiểm tra tính nhất quán trên 18 ca lặp lại. Trong phạm vi so sánh, chưa quan sát sai lệch nào mà chỉ phép đo trên cụm mới phát hiện. Kết quả cho thấy chính sách được thực thi phù hợp với dự đoán ở các lần đo này. Chưa thể suy ra hai phương pháp tương đương trên cấu hình khác hoặc xác nhận tính đúng đắn của ý định nghiệp vụ. Hai lượt rà soát nhãn độc lập của RQ1 vẫn còn thiếu.

Chạy từ gốc kho mã với đường dẫn đầu ra mới. Lệnh dùng lại kết quả NP-Guard lưu trước đó, không khởi động cụm.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.recheck_npguard_small ../../NetPolGuard-NPGuard-static-1712.zip static-five-local.json
python -m unittest discover -s tests -p "test_npguard*.py"
~~~

## Đối chiếu bổ sung TeaStore r008 bằng Pod nguồn riêng

Trong TAM, teastore-recommender vừa là nguồn vừa là đích của r008 qua TCP 8080. Phép chiếu trực tiếp ban đầu bỏ qua cặp có cùng định danh Deployment, nên giữ nguyên mẫu số 47/48. Khi đo thật, [Pod thăm dò và Pod đích có UID và IP khác nhau](ec2-identities.md).

Nhóm tạo thêm một đối tượng Pod nguồn trong **bản sao ngoại tuyến** của từng cấu hình. Pod này cùng không gian tên và nhãn mẫu với teastore-recommender. Chương trình kiểm tra nhãn trên tất cả bản sao nguồn và đích, chỉ bỏ qua pod-template-hash sau khi kiểm tra không có chính sách nào dùng nhãn này. Không áp đối tượng bổ sung lên cụm. Với mỗi cấu hình, chạy NP-Guard trước và sau khi thêm Pod, kiểm tra mọi kết nối cũ giữ nguyên, rồi đọc quyền từ Pod mới tới Deployment qua TCP 8080.

| Vòng đầu | Lượt đo toàn ma trận | Cặp Pod của r008 mỗi lượt | Dự đoán và quan sát cùng cho phép |
|---|---:|---:|---:|
| Nhỏ | 18 | 4 | 18/18 |
| Vừa | 18 | 36 | 18/18 |

[Đối chiếu từng lượt](npguard-probe-identity.json) gồm 720 cặp Pod trong 36 lượt quan sát lại cùng một quan hệ. Các thay đổi trong vòng đầu không nhắm vào teastore-recommender. Kết quả này chỉ kiểm tra trường hợp quyền được giữ nguyên. Ở ca bổ sung xóa quy tắc của teastore-recommender, phép chiếu dự đoán thiếu quyền ở r008 và r013, trùng dự đoán của bộ diễn giải. Ca bổ sung sau đó đã được kiểm tra riêng trên kind, xem mục dưới. Không dùng phép chiếu thay cho rà soát nhãn độc lập.

Tái lập với tệp thực thi NP-Guard đã khóa mã băm, thư mục mới và năm thư mục bằng chứng theo thứ tự sau.

```text
python -m scripts.project_probe_identity netpolicy.exe output small/out recovered/out m06/out m10/out m14/out
```

Gói lưu cục bộ `NetPolGuard-NPGuard-r008-5f114c69.zip` gồm mã phân tích, cấu hình, kết quả và nhật ký cho 74 lần gọi công cụ. SHA-256 của gói là `3b9869fa459f8a516a067bbcfc010804f93b66f8f5b7e80cf326d6d04cfe381e`.

## Kiểm chứng r008 trên cụm kind

[Lần chạy 50497948753](https://github.com/hutusnov/KLTN/actions/runs/50497948753) ngày 19/12/2026, commit `f6baceab`. Nhóm triển khai riêng TeaStore 1.4.2 trong không gian tên kltn-s4-teastore. Cụm kind một nút dùng Kubernetes 1.33.0, Cilium 1.18.3, 2 CPU, bộ nhớ 8.122.960 KiB và giới hạn 110 Pod. Hai thành phần db và registry có một bản sao mỗi thành phần. Năm thành phần còn lại có hai bản sao mỗi thành phần, tổng cộng 12 Pod ứng dụng và 3 Pod hỗ trợ. Mỗi cặp Pod được thử một lần, thời hạn một giây.

Nhóm xóa một quy tắc cho phép trong app-teastore-recommender. Cả hai chiến lược đều ghi nhận cùng kết quả trên ba quan hệ TCP 8080 dưới đây. Tên nguồn chỉ danh tính mà Pod thăm dò mô phỏng.

| Quan hệ | Nguồn → teastore-recommender | Cặp Pod mỗi chiến lược | Kỳ vọng | Sau thay đổi |
|---|---|---:|---|---|
| r008 | teastore-recommender | 4 | Cho phép | Thiếu quyền |
| r013 | teastore-webui | 4 | Cho phép | Thiếu quyền |
| r019 | npg-outsider | 2 | Từ chối | Khớp |

Hai bản sao nguồn của r008 được mô phỏng bằng hai Pod thăm dò riêng. Mỗi Pod thăm dò kết nối đến cả hai IP đích. Thí nghiệm không kiểm tra lưu lượng vòng lại trong cùng Pod.

| Thứ tự đo | Quan hệ | Lần thử chính | Thời gian lệnh (giây) | Mã thoát |
|---|---:|---:|---:|---:|
| Mở kết nối ứng dụng | 21 | 56 | 412,54 | 0 |
| Chính sách nền | 21 | 56 | 276,17 | 0 |
| S2 sau thay đổi | 3 | 10 | 88,48 | 1 |
| Toàn ma trận sau thay đổi | 21 | 56 | 263,30 | 1 |
| Khôi phục nền | 21 | 56 | 258,44 | 0 |

S2 giảm 46/56 lần thử chính (82,14%) và phát hiện cả hai quan hệ sai lệch. S2 chạy trước, mỗi chiến lược chỉ đo một lần. Không dùng chênh lệch thời gian này để ước lượng mức giảm điển hình. Kết quả củng cố phép chiếu bổ sung cho r008 trong ca cụ thể này. Không tính vào 18 ca EC2, 72 cặp còn thiếu hoặc các lượt đọc nhãn độc lập.

Để chạy lại, chọn `recommender` trong quy trình `Full matrix confirmation on kind`. Để xác minh ngoại tuyến, giải nén `NetPolGuard-TeaStore-retry-tea-50497948753-1.zip` (SHA-256 `d0b25149ab12e659818a14cd086feb77d2f946ca8d95c7390ea5b7c2dc63a67a`) và chạy `python -m scripts.tea_recommender_trial path/to/trial` với thư mục src trong PYTHONPATH. [Kết quả đã đối chiếu](tea-recommender-runtime.json) ghi thời gian và mã của năm lượt. Thứ tự thực tế xem trường start trong từng tệp synthetic.time.json. Cụm đã được xóa sau khi đo.
