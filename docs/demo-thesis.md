# Demo NetPolGuard trong 5 phút

Với gói ngoại tuyến Windows x64 kèm thư mục wheels, giải nén vào thư mục mới. Cần CPython 3.12 x64 có venv và pip. Mở PowerShell tại thư mục vừa giải nén, chạy `.\Install-Demo.cmd` một lần rồi chạy `.\Demo.cmd --case both`. Bộ cài chỉ đọc các gói có sẵn, tự kiểm tra SHA-256 và các bảng đối chiếu. Không di chuyển thư mục sau khi cài.

Trên máy trình bày Windows, mở Demo.cmd trong thư mục NetPolGuard-Demo. Nhấn Enter sau từng phần. Chạy nhanh một ca trong PowerShell bằng `.\Demo.cmd --case blocked` hoặc `.\Demo.cmd --case open`. Không cần Internet, GPU hay tài khoản đám mây khi đã có môi trường Python.

## Nếu chỉ có một phút

Chạy `.\Demo.cmd --case defense` sau khi cài. Lệnh đọc dữ liệu đã lưu và không đăng nhập dịch vụ bên ngoài.

1. RQ1 có 18 ca lặp năm lần ở hai quy mô. Chỉ số phát hiện tính trên lượt quan hệ. Có 160 lượt sai lệch nhưng chỉ bốn quan hệ khác nhau bị ảnh hưởng.
2. RQ2 cho thấy S2 giảm số phép thử khi chỉ chọn hai trong 48 quan hệ. Ở 57 Pod mỗi ứng dụng, xem riêng từng nhóm bộ nhớ. Thời gian chỉ bao gồm hai lệnh kiểm thử được so sánh, không bao gồm tạo cụm hay khôi phục.
3. RQ3 đối chiếu kết quả từng giai đoạn trên bốn ca Ledger và Relay. Quy tắc và Gemini đều đạt 4/4. Mẫu này chưa đủ để xếp hạng mô hình. Người duyệt quyết định áp dụng.

Muốn minh họa cách phát hiện sai lệch, dùng `.\Demo.cmd --case blocked` hoặc `.\Demo.cmd --case open`. Hai ca minh họa này thuộc bộ thử phát triển riêng, không cộng vào bốn ca Ledger và Relay.

## 0:00–1:00 | Bài toán

“Hệ thống có ba nguồn gọi đến dịch vụ api trên cổng TCP 8080. Theo yêu cầu của nhóm phát triển, frontend và control được phép kết nối, còn outsider phải bị chặn. Sau khi sửa chính sách mạng, làm sao biết ba yêu cầu này vẫn đúng?”

Mở `data/rule/blocked-verified/tam.json`, xem relations. Giải thích TAM là yêu cầu do người phát triển khai báo. Mở `before/oam.json` cùng thư mục, xem plan và attempts. OAM ghi các lần kết nối thực tế. Hôm nay chương trình đọc lại kết quả đã đo, không gửi gói tin mới.

## 1:00–2:00 | Phát hiện thiếu quyền

Chạy Demo.cmd. Chỉ vào dòng frontend. TAM yêu cầu cho phép nhưng phép đo cho thấy bị chặn. Hai dòng còn lại khớp. Ba quan hệ tương ứng sáu cặp Pod, mỗi cặp thử ba lần nên có 18 lần thử. Mã so sánh 1 báo có sai lệch. Nếu thiếu bằng chứng thì không được tự kết luận là chặn.

## 2:00–3:00 | Kiểm chứng bản vá

Nhấn Enter. Mỗi cặp ngoặc vuông là một quy tắc cho phép nguồn đi tới api. Phương pháp theo quy tắc giữ control và bổ sung frontend. Qwen3 4B gộp hai nguồn. Mở `data/model/blocked-verified/proposal.json` để xem before và after nếu cần. Đề xuất quy tắc được tạo lại trên máy, đề xuất của mô hình đã lưu từ lần chạy trước.

Nhấn Enter. Hai lượt kiểm chứng trên Kubernetes đều cho 3/3 quan hệ khớp sau sửa. Mã so sánh 0 chỉ áp dụng trong TAM này. Mô hình không quyết định CI. Bản vá cần người duyệt.

## 3:00–4:00 | Phát hiện thừa quyền

Chuyển sang ca open. Nguồn outsider kết nối được dù TAM yêu cầu chặn. Cả hai phương pháp đều bỏ outsider, giữ frontend và control. Kết quả được tính từ OAM sau sửa của từng phương pháp. Đây là hai ca phát triển, chưa thể kết luận mô hình tốt hơn phương pháp theo quy tắc.

## 4:00–5:00 | Chi phí kiểm thử

Phần 4 dùng ví dụ giả lập khác. Khi bỏ chính sách chiều vào của alpha, S1 chọn cả chín quan hệ cùng không gian tên. S2 chọn bốn quan hệ có đích alpha. Năm quan hệ còn lại chưa được kiểm tra. Ví dụ giả lập này chỉ minh họa việc chọn quan hệ.

Phần 5 tính lại từ 180 cặp EC2. Mỗi cặp chạy toàn ma trận và S1 trên cùng thay đổi. Có 18 ca, năm vòng, hai quy mô. S1 bỏ qua ứng dụng ở không gian tên còn lại nên tổng số lần thử giảm một nửa. Trung vị mức giảm thời gian theo cặp là 23,71% và 31,73%. Hiệu quả phụ thuộc ứng dụng nào thay đổi. Phần 6 tính lại kết quả toàn ma trận theo nhãn tham chiếu của 18 ca. 160 lượt sai lệch là các lần đo lặp trên bốn quan hệ.

Phần 7 đối chiếu 90 cặp S2 ở mỗi quy mô. Tổng số lần thử giảm 95,18% ở quy mô nhỏ và 94,93% ở quy mô vừa. S2 phát hiện đúng chiều 80/80 lượt sai lệch ở mỗi quy mô. Mỗi cặp chỉ kiểm tra 2/48 quan hệ. Không kết luận 46 quan hệ còn lại đều đúng. Nếu cần xem lại số liệu sơ bộ của từng đợt cũ, chạy `.\Demo.cmd --case plans --historical`.

## Tạo lại gói

Từ kho mã với Python 3.11 trở lên, cài các phụ thuộc theo pyproject.toml. Cần hai thư mục dữ liệu gốc tham chiếu trong docs/experiments/rq3-history.md. Đầu ra phải là thư mục mới. Gói chứa thông tin định danh Pod trong lab, chỉ dùng cho trình bày nội bộ.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.package_thesis_demo ../../KLTN/results/remediation-runtime-20261117-44039653230/aws-lab-44039653230-1/evidence/runtime/remediation ../../aws-lab-44660099443-1/evidence/runtime/remediation ../../NetPolGuard-Demo
~~~

Để đóng gói ngoại tuyến trên Windows x64, dùng CPython 3.12 và chạy `python -m pip download --only-binary=:all: -r requirements.lock -d wheels` trong thư mục gốc có mã nguồn. Dùng thư mục wheels mới. Chạy `python -m scripts.package_demo_windows <thu-muc-quy-tac> <thu-muc-mo-hinh> wheels NetPolGuard-Demo-Windows` với hai đường dẫn đầu vào như trên. Gói cơ bản hỗ trợ blocked, open, both và plans. Các lệnh nâng cao cần bộ dữ liệu riêng như mô tả bên dưới.

Với gói cơ bản không kèm wheels, từ thư mục gói đã giải nén, chuẩn bị một lần trước buổi demo. Bước cài phụ thuộc cần Internet nếu chưa có bộ cài cục bộ.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install jsonschema==4.25.1 PyYAML==6.0.3
.\Demo.cmd --case both
~~~

Có thể đặt NPG_PYTHON trỏ tới trình thông dịch đã cài đủ phụ thuộc. Riêng phần lập kế hoạch và thống kê có thể chạy từ kho mã với PYTHONPATH=src bằng `python -m scripts.demo_thesis --case plans`, không cần các OAM gốc.

## Ca bổ sung RQ2 trên dữ liệu EC2

Trong gói có data/ec2.json, chạy .\Demo.cmd --case ec2. Để tạo lại gói, thêm tham số --ec2 ../reconcile-main/results vào cuối lệnh đóng gói ở trên và chọn thư mục đầu ra mới. Chương trình kiểm tra mã băm gói ca và tệp đầu vào, lập lại kế hoạch S2 khi đóng gói, sau đó đọc lại TAM và OAM toàn ma trận khi trình diễn.

Chọn ca đầu tiên của TeaStore ở quy mô nhỏ, vòng 1, mã case00 trong rq-scale-small-20261212-01. Khi xóa quy tắc cho phép, giao diện web mất kết nối đến dịch vụ xác thực (r010), còn nguồn bên ngoài vẫn bị chặn đúng yêu cầu (r015). Online Boutique khớp cả 27 quan hệ trong lần đo toàn ma trận. S1 chỉ kiểm tra TeaStore. S2 dự kiến chọn hai quan hệ đến dịch vụ xác thực, gồm bốn cặp Pod của r010 và hai cặp của r015. Mỗi cặp thử một lần trong cấu hình này.

Toàn ma trận mất 193,09 giây cho 83 lần thử chính. S1 mất 185,59 giây cho 56 lần. Mức giảm số lần thử là 32,53%, thời gian chỉ giảm 3,88% trong cặp này. Thời gian toàn nhánh còn gồm khởi động, kiểm tra điều kiện, đối chứng và dọn dẹp. Không ngoại suy thời gian S2 từ sáu lần thử dự kiến.


## Đợt đo S2 riêng

Khi đóng gói, dùng cả `--ec2 ../reconcile-main/results --s2 ../verify-s2-1612/out --verify-s2-followup ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out`. Giải nén gói mới và chạy `Demo-RQ2.cmd`. Chương trình đối chiếu lại TAM và OAM của hai chiến lược ở ca đầu tiên, rồi hiển thị số liệu của hai đợt riêng biệt.

Cùng lỗi xóa quy tắc ở TeaStore, lần này toàn ma trận mất 197,21 giây cho 83 lần thử và S2 mất 47,17 giây cho 6 lần thử. Cả hai phát hiện r010 thiếu quyền. S2 chỉ kiểm tra r010 và r015, nên chưa kết luận về 46 quan hệ còn lại.

Trong 18 cặp quy mô nhỏ ở vòng đầu, S2 giảm từ 1.494 xuống 72 lần thử chính. Tính mức giảm thời gian trên từng cặp rồi lấy trung vị được 80,57%. Hai chiến lược ghi nhận cùng sai lệch ở 16 ca và cùng không ghi nhận sai lệch ở 2 ca đối chứng. Chưa đủ năm vòng. Không lấy thời gian S1 của đợt trước làm mốc cho S2.

## Đối chiếu với NP-Guard trong Demo-RQ2.cmd

Khi trình bày vòng 1, chỉ vào dòng TeaStore. Trung vị giảm thời gian thăm dò riêng TeaStore là 83,56%. Khi tính toàn nhánh, mức giảm còn 76,19% vì phải chuẩn bị, chạy cả hai ứng dụng và dọn dẹp. Đây là hai khoảng thời gian khác nhau. Chương trình tính lại từ từng cặp trong CSV.

Ở cuối phần S2, giải thích rằng nhóm dùng danh sách kết nối NP-Guard đã lưu để dự đoán sai lệch, sau đó đối chiếu với kết quả toàn ma trận. Mỗi vòng có 18/18 ca khớp cả vị trí và chiều trên 47 quan hệ. TeaStore r008 là kết nối nội bộ cùng thành phần nên chỉ loại khỏi đối chiếu tĩnh. Dòng 4/48 mô tả số quan hệ khác nhau mà S2 chọn qua năm vòng. Hai con số trả lời hai câu hỏi khác nhau.

Nếu giảng viên hỏi liệu kiểm tra tĩnh đã đủ, kết quả trên bộ này cho thấy hai cách cùng phát hiện các sai lệch quan sát được. Phép đo bổ sung bằng chứng về kết nối thực tế ở thời điểm thử. Chưa có cơ sở khẳng định phương pháp nào phát hiện tốt hơn.

## Cách trình bày năm vòng S2

Mở Demo-RQ2.cmd. Phần đầu dùng dữ liệu S1. Khi đến phần S2, đọc riêng trung vị giảm thời gian của mỗi vòng. Cả năm vòng đều đo lại cùng 18 ca. Mỗi vòng có chín ca TeaStore và chín ca Online Boutique. Mỗi ứng dụng chỉ thay đổi chính sách tại một dịch vụ. Không suy rộng kết quả cho mọi ứng dụng.

| Vòng | TeaStore | Online Boutique | Cả vòng |
|---|---:|---:|---:|
| 1 | 76,19% | 82,79% | 80,57% |
| 2 | 76,01% | 82,85% | 80,70% |
| 3 | 76,20% | 82,86% | 80,86% |
| 4 | 76,00% | 82,70% | 80,59% |
| 5 | 76,20% | 82,48% | 80,35% |

Ở vòng 3, máy dừng khi kiểm tra khôi phục ca sai cổng của Online Boutique. Lượt bị ngắt được lưu riêng. Nhóm kiểm tra lại nền và đo lại từ ca đó. Bộ nhớ nút ghi nhận khác nhau giữa các đợt nên nhóm trình bày riêng từng vòng.

Khi trình diễn, chương trình tính lại các trung vị từ ba tệp CSV trong docs/experiments/s2-small-r1 và s2-small-r23. Phần minh họa đọc trực tiếp TAM và OAM của ca đầu vòng 1. Tham số --verify-s2-followup dùng khi đóng gói để đối chiếu thêm hai vòng sau với dữ liệu gốc.

## Trình diễn xác minh bản vá trong một phút

Mở Demo-RQ3.cmd trong gói có dữ liệu khôi phục. Có thể chạy bằng Python với PYTHONPATH=src và lệnh `python -m scripts.demo_thesis --case rollback`. Khi đóng gói, thêm tùy chọn `--shared <thư mục chứa teastore và online-boutique>` vào lệnh package_thesis_demo.

1. Chỉ vào r010 của TeaStore. Giao diện cần gọi dịch vụ xác thực qua TCP 8080 nhưng bị chặn. Sau sửa, số quan hệ khớp tăng từ 20 lên 21.
2. Chỉ vào r017 của Online Boutique. Nguồn thử bên ngoài không được truy cập adservice qua TCP 9555. Sau sửa, số quan hệ khớp tăng từ 26 lên 27.
3. Đọc dòng khôi phục. Đưa chính sách lỗi trở lại làm xuất hiện lại đúng sai lệch ban đầu. Đây là bước đối chứng trong môi trường thử nghiệm.
4. Kết luận rằng hai bản vá theo quy tắc đều khôi phục các quan hệ đã khai báo trong hai ca này. Chưa có kết quả mô hình trên hai ca này. Muốn minh họa đề xuất của Qwen3 4B trên hai ca nhỏ, mở Demo.cmd.

Chương trình tính lại phân loại từ sáu OAM đã lưu, đối chiếu mã băm và kiểm tra các lần đo riêng biệt. Có 3 × (63 + 81) = 432 lần thử trong phần này. Chương trình không gọi Kubernetes hay mô hình và không triển khai bản vá.

## Trình diễn RQ1 trong một phút

Mở Demo-RQ1.cmd trong gói đã tạo với tùy chọn `--ec2`. Có thể dùng `python -m scripts.demo_thesis --case rq1` với PYTHONPATH=src. Chương trình tính lại kết quả từ các OAM toàn ma trận của vòng đầu ở quy mô nhỏ và đối chiếu với bảng lưu trữ EC2.

1. Mỗi dòng là một ca thay đổi chính sách. Mỗi ca kiểm tra cả TeaStore (21 quan hệ) và Online Boutique (27 quan hệ), dù chỉ sửa một ứng dụng. Vì vậy 18 ca tạo 36 OAM và 18 × 48 = 864 tổ hợp ca và quan hệ.
2. Theo nhãn sơ bộ, 16 ca có lỗi, mỗi ca ảnh hưởng một quan hệ. Hai ca đối chứng không làm thay đổi kết nối mong đợi. Trong 864 tổ hợp có 16 sai lệch (4 thừa quyền và 12 thiếu quyền) cùng 848 kết quả khớp đúng.
3. Precision trả lời trong số cảnh báo có bao nhiêu cảnh báo đúng. Recall trả lời trong số sai lệch theo nhãn có bao nhiêu sai lệch được phát hiện. F1 là trung bình điều hòa của hai tỷ lệ. FPR là tỷ lệ báo nhầm trên các tổ hợp được kỳ vọng khớp.
4. Giới hạn quan trọng là 16 sai lệch chỉ tập trung ở bốn quan hệ. Nhãn chưa được hai người rà soát độc lập. Vòng minh họa đã nằm trong 180 cặp EC2, không cộng thêm vào tổng.

Khi chuyển sang Demo-RQ2.cmd, giải thích rằng lần này câu hỏi là có thể giảm bao nhiêu lần thử và thời gian khi chỉ kiểm tra các quan hệ có khả năng chịu ảnh hưởng.

## Đọc số liệu quy mô vừa trong Demo-RQ2.cmd

Vòng đầu có 18 cặp chia thành bốn đợt. Mỗi chiến lược ghi nhận 12 lượt thiếu quyền và 4 lượt thừa quyền. Hai ca đối chứng đều không phát cảnh báo. Hai đợt đầu có tỷ lệ ca TeaStore và Online Boutique khác nhau. Không dùng chênh lệch giữa các trung vị để kết luận thuật toán đã cải thiện theo thời gian. Phần này đọc dữ liệu tổng hợp đã lưu, không gửi kết nối mới tới cụm.

## RQ3 – Khi nào cần rà soát quyền ngoài TAM?

Mở `Demo-RQ3.cmd`. Hai ví dụ đầu phát lại dữ liệu đo trên cụm sau sửa và sau hoàn tác. Đến dòng CA RIÊNG, chuyển sang ví dụ phân tích tĩnh. Dù cùng mã r010, đây là lần thử khác trên TeaStore.

Lời trình bày khoảng 30 giây

> Từ giao diện đến dịch vụ xác thực, ứng dụng cần TCP 8080. Khi chính sách chuyển nhầm sang UDP, phép đo trên cụm cho thấy TCP bị chặn. Chương trình vừa tạo lại bản vá theo quy tắc từ dữ liệu đó. Theo phân tích cấu hình, bản vá mở lại TCP nhưng vẫn giữ UDP. Quyền UDP đã tồn tại trước khi sửa và nằm ngoài yêu cầu đã khai báo. Nhóm cần hỏi người quản lý ứng dụng có cần quyền này hay không và đo lại trên cụm trước khi chấp nhận bản vá.

Có thể mở `data/protocol/connections.json` để xem ba kết quả NP-Guard đã lưu. Dữ liệu cục bộ chứa thông tin lab, chỉ dùng nội bộ.

Để đóng gói thêm ví dụ này, dùng `--rule-replay` trỏ đến thư mục kết quả của scripts.rq3_rule_replay cùng `--s2` trỏ đến vòng nhỏ đầu tiên và `--shared` trỏ đến dữ liệu hoàn tác. Tệp OAM đầu vào và chính sách phải tạo lại đúng mã băm của đề xuất lưu trong rq3-rule-replay.json.

## Trình diễn cổng kiểm thử trong một phút

Mở `NetPolGuard-Demo-E3/Demo-E3.cmd` sau khi giải nén. Trên máy mới, dùng Python 3.12 và cài thư viện một lần từ thư mục đã giải nén.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\Demo-E3.cmd
```

1. Mở `examples/runtime/tam.yaml`. Chỉ vào ba quan hệ đến API qua TCP 8080. Hai nguồn frontend và control được phép truy cập. Nguồn outsider phải bị chặn.
2. Chạy demo. Chương trình đối chiếu mã băm của từng gói, dựng lại ma trận quan sát từ mẫu gốc và kiểm tra kết quả của bốn trạng thái. Mỗi lượt có 3 nguồn × 2 bản sao API × 3 lần thử × 4 trạng thái = 72 lần thử chính.
3. Giải thích hai dòng mã 1. Chặn nhầm frontend là thiếu quyền. Cho outsider kết nối là thừa quyền. Sau khôi phục, chương trình phải dùng lượt đo mới để xác nhận cả ba quan hệ đều khớp.
4. Ở cuối, chương trình bỏ một mẫu trong bản sao tạm, giữ nguyên OAM và báo cáo. Cổng từ chối xác nhận vì thiếu bằng chứng. Tệp gốc vẫn còn nguyên.

Đây là phát lại ngoại tuyến từ [ba công việc trên GitHub Actions](https://github.com/hutusnov/KLTN/actions/runs/50699326478). Chương trình không gửi kết nối tới cụm hoặc đăng trạng thái PR. Bước bỏ mẫu được thực hiện cục bộ để minh họa. Số lần thử ở đây không gộp vào RQ1/RQ2 trên EC2.

Để đóng gói lại, chạy từ gốc kho mã với một đường dẫn đầu ra mới.

```powershell
$env:PYTHONPATH = "src;."
python -m scripts.package_e3_demo NetPolGuard-E3-50699326478.zip NetPolGuard-Demo-E3
```

## Minh họa bổ sung trong một phút khi được hỏi về quy mô

Giải nén gói đối chiếu và chạy `python -I recalculate_thesis.py`. Mở mục `ticketScale`, tìm `scale-50`. Giải thích rằng nhóm tăng số bản sao của dịch vụ dashboard lên 45 và giữ năm Pod ứng dụng khác. Ba Pod hỗ trợ được tính riêng.

“Với cùng một lỗi thiếu quyền r110, toàn ma trận kiểm tra 13 quan hệ, còn S2 chọn hai quan hệ. Số lần thử kết nối giảm từ 189 xuống 46. Cả hai cách đều phát hiện r110 ở cả hai thứ tự chạy. Riêng lệnh kiểm thử nhanh hơn 51,48–54,34%. Khi tính thêm ba bước dùng chung, mức giảm ước tính còn 13,44–14,47%. Đây là kết quả cho một lỗi trên nhóm dịch vụ được chọn, chưa đủ để suy rộng cho toàn bộ Train Ticket.”
