# RQ3 – Kiểm chứng bản vá trên ứng dụng nhiều dịch vụ

## Kết quả kiểm chứng trên TeaStore

Ngày 18/12/2026, [lượt 50320021994](https://github.com/hutusnov/KLTN/actions/runs/50320021994) chạy case00 trên một nút kind, Kubernetes 1.33.0 và Cilium 1.18.3. Đây là ca phát triển của phương pháp theo quy tắc. Không tính vào số bản vá của mô hình. [Bảng dữ liệu](rq3-teastore-50320021994.json) lưu mã Git, mã băm bản vá, cấu hình và mã từng lượt đo.

| Giai đoạn | Quan hệ khớp | Sai lệch | Thời gian đo (giây) |
|---|---:|---|---:|
| Nền | 21/21 | Không | 1.062,863 |
| Xóa quy tắc chiều vào | 20/21 | Thiếu quyền r010 | 979,507 |
| Đo lại trước khi áp dụng | 20/21 | Thiếu quyền r010 | 966,283 |
| Áp dụng bản vá đã qua kiểm tra API | 21/21 | Không | 940,750 |
| Hoàn tác bản vá về chính sách lỗi | 20/21 | Thiếu quyền r010 | 959,764 |
| Khôi phục chính sách nền | 21/21 | Không | 932,664 |

Mỗi lần đo gồm 56 cặp điểm cuối × 3 lần thử và 840 phép đối chứng. Cả sáu lần có 1.008 lần thử chính và 5.040 phép đối chứng. Tổng thời gian đo là 5.841,831 giây, không bao gồm triển khai cụm và các thao tác giữa hai lần đo. Cụm tạm đã được dọn.

Bản vá cho phép teastore-webui kết nối đến teastore-auth qua TCP 8080. Chính sách nền cho phép nguồn có nhãn npg-application=teastore, rộng hơn bộ chọn của bản vá. [Phân tích tĩnh trên ca nguồn](rq3-rule-delta.json) ghi nhận năm quyền ngoài TAM chưa trở lại như nền. Phép đo này chỉ xác nhận không có sai lệch mới trên 21 quan hệ đã khai báo. Cần người phát triển xem xét trước khi sử dụng bản vá.

Để tái lập, giải nén NetPolGuard-rq3-50320021994.zip vào trial và chạy từ thư mục gốc với PYTHONPATH đã thiết lập. Đối chiếu phần stages với replay.json trong gói. Sáu OAM được dựng lại từ bằng chứng thô. Các tệp của bước nền khớp từng byte với gói nền tải riêng.

~~~sh
python -m scripts.audit_rq3_trial trial case00
python -m scripts.rq3_window trial/verify/after
~~~

Trong 16 ca có sai lệch của vòng nhỏ đầu tiên, phương pháp theo quy tắc tạo được 10 đề xuất. Sáu ca còn lại được giữ trong [bảng kết quả gốc](rq3-rule-replay.json). Mỗi ứng dụng có bốn ca thiếu quyền và một ca thừa quyền có đề xuất. Bộ này dùng lại các ca phát triển, chưa phải tập đánh giá độc lập.

## Đã kiểm tra ngoại tuyến

Nhóm tách từng ứng dụng vào một không gian tên mới có nhãn netpolguard.io/purpose=remediation-sandbox. Mỗi ca giữ nguyên cấu hình dịch vụ, nhãn và số bản sao của ứng dụng quy mô nhỏ. Chỉ chuyển không gian tên trong tài nguyên, TAM và cấu hình đối chứng. Tập lệnh từ chối trường hợp có namespaceSelector hoặc còn tham chiếu tên cũ trong tài nguyên. Cụm ban đầu chạy đồng thời hai ứng dụng. Mỗi ca ở đây chỉ triển khai một ứng dụng, nên không dùng thời gian của bộ này để so sánh RQ2.

NP-Guard đọc 10 cấu hình nền, 10 cấu hình lỗi và 10 cấu hình sau sửa. Trên 20/21 quan hệ TeaStore và 27/27 quan hệ Online Boutique, cấu hình nền và cấu hình sau sửa đều khớp kỳ vọng. Mỗi cấu hình lỗi tái hiện đúng quan hệ và chiều sai lệch theo phân tích tĩnh. Quan hệ tự kết nối r008 của TeaStore cần kiểm tra trên cụm. [Bảng kê](rq3-sandbox.json) ghi mã băm đầu vào và đích sai lệch. Phần phân tích tĩnh này chưa kiểm chứng bản vá trên cụm.

## Tạo lại bộ đầu vào

Từ thư mục gốc, đặt PYTHONPATH gồm src và thư mục hiện tại. Dùng gói gốc và tệp netpolicy khớp mã băm trong bảng kê. Thư mục đích phải mới.

~~~sh
python -m scripts.rq3_sandbox NetPolGuard-RQ3-rule-baseline-1812.zip /path/to/netpolicy sandbox
~~~

## Tạo đầu vào cho lượt đo mới

Khi chỉ cần triển khai và đo, chạy từ mã nguồn với thư mục đích mới. Ví dụ sau tạo ca mất quy tắc của TeaStore và ca thêm nguồn của Online Boutique.

~~~sh
python -m scripts.prepare_rq3_trial sandbox case00 case06
~~~

Mỗi thư mục gồm namespace.json, base.json, controls.json, tam.json, fault.json và restore.json. Chương trình kiểm tra mã băm TAM, chính sách lỗi, tài nguyên nền và cấu hình đối chứng trước khi ghi. Chính sách khôi phục lấy từ bộ nền. Không cung cấp bản vá tham chiếu hoặc OAM cũ cho bước tạo đề xuất. Bước bind bên dưới vẫn yêu cầu đo lại trên cụm và kiểm tra đề xuất với mã băm đã chốt. Việc dựng lại đầu vào chưa xác minh hiệu quả sửa lỗi.

## Trình tự trên cụm thử nghiệm khi được cấp quyền

1. Chọn một ca, ví dụ sandbox/case00. Tạo mới namespace.json bằng kubectl create trên cụm dùng riêng. Dừng nếu không gian tên đã tồn tại. Triển khai base.json, chờ các Deployment sẵn sàng. Giữ lại phiên bản Kubernetes, CNI, cấu hình cụm, thời điểm và mã Git.
2. Dùng netpolguard probe với tam.json, controls.json, context và kubeconfig tường minh, --strategy full-matrix --attempts 3. Lưu vào measured/base. Chỉ tiếp tục nếu đủ mọi quan hệ, mã 0.
3. Áp dụng fault.json trong đúng không gian tên, lặp phép đo vào measured/fault. Yêu cầu mã 1 và đúng sai lệch trong bảng kê. Tạo đề xuất mới từ bằng chứng của cụm này bằng lệnh dưới đây. Không sửa tên không gian trong OAM cũ.

~~~sh
python -m scripts.bind_rq3_sandbox sandbox/case00 measured/base measured/fault proposal.json
~~~

4. Dùng netpolguard.remediation verify với proposal.json, tam.json, controls.json và thư mục kết quả mới. Bộ kiểm chứng đo lại lỗi, kiểm tra API, thay chính sách trong môi trường cô lập, đo toàn ma trận và hoàn tác về chính sách lỗi. Tệp candidate-reference.json chỉ dùng để đối chiếu. Không áp dụng trực tiếp.
5. Sau khi xác nhận hoàn tác, dùng restore.json để trả về chính sách nền ban đầu và thăm dò lại. Lưu riêng kết quả từng bước, kể cả khi có lỗi. Chỉ thu hồi không gian tên do chính lượt thử tạo sau khi xuất bằng chứng và kiểm tra lại UID. Không tính ca thiếu bằng chứng là thành công. Mọi đề xuất đều cần người phát triển xem xét.

## Đối chiếu chính sách thực đo trước khi tạo đề xuất

Cùng một kết quả thiếu quyền có thể xuất hiện khi xóa quy tắc hoặc khai báo sai cổng. Vì vậy, sau khi phát lại hai ma trận, bind_rq3_sandbox kiểm tra thêm mã băm bộ tài nguyên nền và cấu hình đối chứng trong [bảng kê](rq3-sandbox.json). Trong cả hai lượt, toàn bộ NetworkPolicy ghi ở policySnapshot phải khớp cấu hình dự kiến, kể cả các chính sách hỗ trợ. Chỉ thay đúng chính sách trong fault.json ở lượt lỗi. Tập lệnh cho phép Kubernetes lược bỏ danh sách ingress rỗng với chính sách chỉ áp dụng Ingress.

Dùng cụm riêng, không có NetworkPolicy ngoài bộ thử. Mỗi ca TeaStore có chín chính sách, mỗi ca Online Boutique có 13. Hai lượt phải giữ nguyên danh sách Pod ứng dụng, Pod đối chứng, cấu hình đối chứng và thiết lập thăm dò. Không gian tên phải mang nhãn netpolguard.io/purpose=remediation-sandbox. Nếu Pod được tạo lại giữa hai lượt, lưu kết quả gián đoạn riêng và đo lại từ nền.

Ngày 18/12/2026, nhóm đối chiếu hồi cứu baseline2 và full-matrix của mười ca nguồn trong vòng nhỏ đầu tiên. Hai ứng dụng khi đó cùng chạy trên cụm. Cả mười cặp khớp tập chính sách dự kiến và giữ nguyên bốn trường originalInventory, controlInventory, controlConfig, effectiveConfig. Các lượt gốc dùng một lần thử, chưa đáp ứng quy trình ba lần thử trong không gian tên cô lập. Chưa tính thêm bản vá thành công.

Gói NetPolGuard-RQ3-Sandbox-10-bound.zip có SHA-256 `ebea31584f94b894422375980d20e66ef5c05f2d4f761e9608d40f8d42bafaf2`. So với gói trước, bảng kê bổ sung hai mã băm cho mỗi ca. Mười bộ tài nguyên nền, TAM, cấu hình đối chứng, chính sách lỗi và chính sách khôi phục giữ nguyên. Tạo lại theo lệnh ở đầu tài liệu và chạy `python -m unittest discover -s tests -p "test_rq3*.py"`.

## Lượt đo bị gián đoạn trên TeaStore

[Lượt 50306818592](https://github.com/hutusnov/KLTN/actions/runs/50306818592) ngày 18/12/2026, commit 88e93bcd21f5a1d90041b8f2c096ddb5067d05d2, chạy case00 trên GitHub Actions với cụm kind một nút. Đây là phép đo theo quy tắc. Cấu hình gồm 12 Pod TeaStore, ba Pod hỗ trợ, 12 Pod thăm dò tạm, giới hạn CPU 100m cho mỗi Pod thăm dò. Thời hạn kết nối hai giây, khoảng nghỉ một giây, ba lần thử cho mỗi cặp.

Đã dựng lại OAM nền từ dữ liệu thô. Cả 21 quan hệ khớp, 56 cặp điểm cuối tạo 168 lần thử chính. Thời gian ghi trong evidence.json là 1.550,61 giây, trong đó cửa sổ thăm dò chiếm 1.488,07 giây. Workflow bị hủy sau 45 phút khi đo chính sách lỗi. Thư mục fault chỉ có kế hoạch. Nhật ký có lệnh khôi phục nhưng thiếu OAM cuối. Bước dọn cụm thành công. Không tính lượt này vào số bản vá được đề xuất hoặc kiểm chứng.

Tệp NetPolGuard-rq3-50306818592.zip có SHA-256 032d3e10f6f01b4670842fbe0b3149a7c5d0a3b1ab8e12bfbca623ebfc5f0069. Sau khi giải nén vào thư mục trial, đối chiếu riêng bước nền.

~~~sh
python -c "from pathlib import Path; from scripts.bind_rq3_sandbox import read,replay; p=Path('trial'); print(replay(read(p/'input/case00/tam.json'),p/'base'))"
~~~

## Hai lượt đo nền độc lập

[Lượt 50315862820](https://github.com/hutusnov/KLTN/actions/runs/50315862820) dùng cùng sáu tệp đầu vào với lượt đầu. Cả hai đều khớp 21/21 quan hệ. Mỗi lượt có 168 lần thử chính và 840 lần đối chứng, gồm 336 lần kiểm tra dịch vụ lắng nghe, 336 kết nối cần được phép và 168 kết nối cần bị chặn. Giới hạn CPU là mức tối đa của mỗi Pod thăm dò.

| Lượt | CPU | Tổng (giây) | Cửa sổ đo | Đối chứng | Thử chính | Phần còn lại trong cửa sổ |
|---|---|---:|---:|---:|---:|---:|
| 50306818592 | 100m | 1.550,61 | 1.488,07 | 1.085,86 | 278,78 | 123,44 |
| 50315862820 | 1000m | 903,68 | 831,09 | 579,28 | 125,49 | 126,33 |

[Chương trình phân tích](../../scripts/rq3_window.py) dựng lại OAM và tính độ dài hợp các khoảng thời gian theo đồng hồ đơn điệu. Các đối chứng chạy song song chỉ được tính một lần khi trùng thời gian. Phần còn lại bao gồm thời gian nghỉ giữa các lần thử. Đối chứng chiếm khoảng 73% và 70% cửa sổ đo. Không quy toàn bộ chênh lệch cho CPU vì mỗi cấu hình chỉ chạy một lần trên máy khác nhau. Không gộp với thời gian RQ2.

Lượt thứ hai dừng trước khi tạo lỗi do vượt ngưỡng 540 giây. Tệp NetPolGuard-rq3-50315862820.zip có SHA-256 09e07333651fda19f0882d9137d741e665b9cb684c4bf9ee5801b94773de3afd. Tái lập từng dòng bằng `python -m scripts.rq3_window trial/base` sau khi giải nén từng gói riêng. [Kết quả chi tiết](rq3-windows.json).

Workflow dùng 1000m ở cả sáu phép đo, ngưỡng nền 1.200 giây, thời hạn mỗi lệnh thăm dò của bộ xác minh 1.800 giây, tối đa 150 phút toàn lượt. Các giới hạn này đủ cho lượt 50320021994. Khi có đầy đủ dữ liệu, chạy `python -m scripts.audit_rq3_trial trial case00` để đối chiếu sáu giai đoạn. Không ghép các lần đo thuộc hai cụm khác nhau.

## Đối chiếu tĩnh bốn bản vá theo nhóm sai lệch

Nhóm dùng NP-Guard để đọc tám cấu hình. Mỗi ứng dụng có cấu hình nền, cấu hình lỗi và hai cấu hình thay đúng một NetworkPolicy bằng bản vá Qwen3 hoặc bản vá theo quy tắc. Hai cách phân tích dùng cùng đầu vào. Kết quả chỉ cho biết mức nhất quán của dự đoán trên phạm vi đã xét.

| Ứng dụng | Quan hệ TAM đối chiếu được | Sai lệch trong TAM khi có lỗi | Còn sai lệch trong TAM sau mỗi cách sửa | Kết nối bổ sung vẫn bị chặn sau mỗi cách sửa |
|---|---:|---:|---:|---:|
| TeaStore | 20/21 | 1 | 0 | 5/5 |
| Online Boutique | 27/27 | 3 | 0 | 8/8 |

Hai công cụ cho cùng tập sai lệch và cùng chiều trên các quan hệ so sánh được ở cả bốn trạng thái. Các kết nối bổ sung được phép ở cấu hình nền, bị chặn khi gây lỗi và tiếp tục bị chặn sau sửa. Chúng nằm ngoài ý định khai báo trong TAM, nên chưa thể kết luận việc chặn chúng vi phạm yêu cầu nghiệp vụ.

Phép đối chiếu bỏ qua quan hệ cùng Deployment. TeaStore r008 nằm trong năm sai lệch mục tiêu và Online Boutique extra-6 nằm trong 14 kết nối bổ sung. Do đó NP-Guard chỉ đối chiếu được 4/5 sai lệch và 13/14 kết nối bổ sung. Chưa có bằng chứng Kubernetes chấp nhận bốn bản vá này hoặc xác nhận bằng thăm dò sau khi áp dụng. Không cộng vào số bản vá đã kiểm chứng.

Dùng bộ đề xuất tại commit 89c41ba8501faae1449537edfa27b5e0238f3f3f của nhánh work/viet-rq3-dec20. Đặt PYTHONPATH gồm src và thư mục gốc. Lệnh sau yêu cầu thư mục đầu ra mới.

```powershell
python -m scripts.rq3_group_npguard ../npguard-compare/deps/bin/netpolicy.exe ../viet-dec20-89c41ba8/docs/sprint-8/grouped/trial ../rq3-independent-new
```

[Chi tiết và mã băm công cụ](rq3-group-npguard.json). Gói NetPolGuard-RQ3-NPGuard-4b21f7e1.zip chứa tám bộ đầu vào, đầu ra, nhật ký và bản tổng hợp. SHA-256 của gói là `e7e8f126a98da2657d46e2375879e3c1123a490f22e9b1275ef23b739fe2c50c`.

## Đối chiếu phiên bản chính sách trong quá trình xác minh

Chương trình [phát lại thí nghiệm](../../scripts/tea_patch_trial.py) tìm đúng một NetworkPolicy theo tên và không gian tên ở từng giai đoạn. Chính sách phải giữ nguyên UID trong suốt phép thử. Bốn phiên bản tài nguyên phải khác nhau ở các bước gây lỗi, sửa, hoàn tác về lỗi và khôi phục nền. Chỉ kiểm tra tính khác nhau, không suy ra thứ tự từ giá trị resourceVersion. Trình tự dựa trên thời gian đo. Bước thăm dò ngoài TAM phải dùng cùng tập chính sách với bước tương ứng trong TAM.

| Bộ dữ liệu theo quy tắc | Gây lỗi | Sau sửa | Hoàn tác | Khôi phục nền |
|---|---|---|---|---|
| [TeaStore](https://github.com/hutusnov/KLTN/actions/runs/50500956968) | 2808 | 3724 | 4642 | 5219 |
| [Online Boutique](https://github.com/hutusnov/KLTN/actions/runs/50516726071) | 2299 | 2982 | 3664 | 4019 |

Hai bộ cũ cho phép kiểm tra tính liên tục của đối tượng qua các ảnh chụp cấu hình. Với đề xuất đã khóa, biên nhận từ API phải trùng UID và resourceVersion với chính sách được quan sát sau sửa. Nếu không khớp, chưa đủ căn cứ quy kết kết quả kết nối cho đề xuất. Phần đối chiếu biên nhận mới chỉ được kiểm thử bằng dữ liệu mô phỏng. Không dùng hai lượt cũ thay cho bốn bản vá đang chờ xác minh.

Lệnh phát lại từ hai thư mục đã giải nén với PYTHONPATH gồm src và thư mục gốc.

```powershell
python -m scripts.tea_patch_trial ../checked-tea-50500956968-tea/trial
python -m scripts.tea_patch_trial ../catalogpatch-50516726071-shop/trial --catalog
```

## Cách đọc kết quả của đề xuất đã khóa

Sau khi đối chiếu biên nhận API, toàn bộ phép đo và bước khôi phục, chương trình ghi `repairOutcome` trong `verified.json` của lượt dùng `--frozen-method`. Một lượt thu thập bằng chứng thành công vẫn có thể ghi nhận bản vá không đạt. Khi báo cáo cần đọc các trường sau.

| Trường | Ý nghĩa |
|---|---|
| targetFixed | Quan hệ mục tiêu đã khớp TAM sau sửa |
| unresolved | Các quan hệ sai trước khi sửa và vẫn sai sau sửa |
| newDrift | Các quan hệ trước đó khớp TAM nhưng sai sau sửa |
| acceptedWithinTam | Mục tiêu đã khớp, không có sai lệch mới và toàn bộ TAM đã khớp |
| outsideTam | Các sai lệch so với phép đo nền ngoài TAM, tách thành còn tồn tại, mới phát sinh và đã khôi phục |

Nếu có hai quan hệ thiếu quyền và bản vá chỉ sửa quan hệ mục tiêu, `targetFixed` là true nhưng `acceptedWithinTam` là false. Khi thiếu bằng chứng, không tự gán kết quả đạt hoặc suy ra nguyên nhân do bản vá. Giữ lần thử trong danh sách được giao, ghi bước bị gián đoạn và không tính vào tử số thành công. Đánh giá trên TAM chưa đủ để quyết định triển khai. Người rà soát cần xem riêng thay đổi ngoài TAM.

[Kiểm thử cách chấm](../../tests/test_frozen_outcome.py) dùng dữ liệu mô phỏng, không bổ sung ca thực nghiệm. Hai bộ dữ liệu theo quy tắc trước đây vẫn dùng định dạng gốc.
