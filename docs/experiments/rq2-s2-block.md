# Đợt đo riêng cho S2 trên cụm một nút

## Lịch sau đợt đo chỉ số 6–9 ngày 18/12/2026

Đã kiểm tra 90 cặp nhỏ và [10 cặp vừa](s2-medium-r1.md) theo lịch năm vòng mỗi quy mô. Còn tám vị trí cuối vòng 1 và bốn vòng đủ 18 vị trí. Tổng 80 cặp còn lại dự kiến cần 37.840 lần thử chính toàn ma trận và 1.920 lần theo S2, chưa tính nền và khôi phục. Giữ riêng 180 cặp S1.

[Kết quả đếm từ dữ liệu gốc](s2-direction-counts.json) lấy trường detection của từng quy mô trong progress.json. Mỗi lượt sai lệch là một quan hệ trong một cặp đo. Ca đối chứng được nhận diện bằng tên equivalent-peer trước khi xem kết quả.

| Quy mô | Cặp | Ca khác nhau | Lượt thiếu quyền | Lượt thừa quyền | Cặp đối chứng | Cặp khác toàn ma trận |
|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | 90 | 18 | 60 | 20 | 10 | 0 |
| Vừa | 10 | 10 | 8 | 2 | 0 | 0 |

Ở quy mô nhỏ cả hai chiến lược đều không cảnh báo trong 10 lượt đối chứng. Quy mô vừa chưa có lượt đối chứng nên chưa tính tỷ lệ cảnh báo trên nhóm này. Sự trùng khớp với toàn ma trận chỉ là đối chiếu giữa hai chiến lược. Đánh giá độ chính xác theo nhãn độc lập của RQ1 vẫn còn sơ bộ.

Ca tiếp theo là TeaStore equivalent-peer (đối chứng). Nếu đủ thời gian cho bốn cặp, dùng `--round 1 --offset 10 --count 4`. Đối chiếu chính sách nền và kiểm tra trạng thái cụm trước khi đo. Hai đợt vừa có khác biệt về bộ nhớ nút nên chỉ tổng hợp số vị trí đã hoàn thành.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.remaining_s2 plan-10 --batch small ../verify-s2-1612/out --batch small ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out --interrupted ../verify-s2-1712-r3a/out --batch small ../verify-s2-1712-r4/out --batch small ../verify-s2-1712-r5/out --batch medium ../med18-combined/out --recovered-medium-r1 ../med18-combined/out --batch medium ../verify-m06-1812/out
~~~

Mục tiêu là đo trực tiếp chi phí của `relation-endpoints-v1` và mức phát hiện so với toàn ma trận trên cùng một thay đổi. S2 đã được khảo sát trên các ca này khi phát lại dữ liệu. Vì vậy, đây là phép đo chi phí trên tập đã biết, chưa chứng minh khả năng khái quát sang ứng dụng mới. Giữ nhãn RQ1 ở mức sơ bộ.

## Chuẩn bị ngoại tuyến

Từ gốc kho mã trong PowerShell, dùng môi trường Python đã cài phụ thuộc của dự án. Chọn thư mục đích chưa tồn tại. Lệnh chỉ tạo tệp và không truy cập Kubernetes.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.prepare_s2 small results/s2-plan-small
python -m scripts.prepare_s2 medium results/s2-plan-medium
```

Mỗi thư mục chứa dữ liệu triển khai trong `inputs`, cấu hình trước thay đổi trong `before.json` và lịch cùng mã kiểm tra trong `schedule.json`. Trường `runtimeExecuted: false` mô tả kế hoạch. Mỗi quy mô có 18 ca, lặp năm vòng, mỗi vòng có chín ca toàn ma trận chạy trước và chín ca S2 chạy trước. Lịch chỉ lấy thứ tự, tên ứng dụng và mã ca từ bộ cũ. Các ca được tạo lại từ cấu hình nền và phép thay đổi đã lưu.

| Quy mô | Cặp dự kiến | Toàn ma trận | S2 | S2 mỗi ca TeaStore / Online Boutique |
|---|---:|---:|---:|---:|
| Nhỏ | 90 | 7.470 | 360 | 6 / 2 |
| Vừa | 90 | 42.570 | 2.160 | 42 / 6 |

**Kiểm tra trước khi tăng số bản sao.** Chạy `python -m unittest discover -s tests -p test_s2_block.py` với PYTHONPATH trỏ tới src. [Kiểm thử so sánh hai quy mô](../../tests/test_s2_block.py) đối chiếu 90 vị trí theo vòng, chỉ số ca, mã ca và thứ tự hai chiến lược. Sau khi đưa số bản sao về cùng giá trị, cấu hình nền và cấu hình sau từng thay đổi phải trùng nhau. TAM, chính sách đối chứng, quy tắc lập kế hoạch và tập quan hệ S2 chọn cũng phải giữ nguyên.

Năm Deployment của TeaStore tăng từ hai lên sáu bản sao, chín Deployment của Online Boutique tăng từ một lên ba. Số lần thử chính tính theo tích số bản sao nguồn và đích của từng quan hệ. Toàn ma trận tăng từ 83 lên 473 lần mỗi ca. S2 tăng từ 6 lên 42 lần với TeaStore và từ 2 lên 6 lần với Online Boutique. Các giá trị quy mô vừa là dự kiến. Khi có dữ liệu cụm, cần kiểm tra số Pod thực sự sẵn sàng, số lần thử quan sát được và cấu hình máy trước khi giải thích chênh lệch thời gian.

Các số trên là lần kết nối chính dự kiến từ số bản sao, chưa bao gồm đối chứng, kiểm tra nền và phục hồi. Không suy ra mức giảm thời gian từ bảng.

## Đo khi có cụm thử nghiệm được phép sử dụng

Cần cụm kind một nút riêng, Cilium và đúng hai ứng dụng đã triển khai theo `inputs`, bao gồm chính sách nền và đối chứng. Mỗi namespace phải do lab quản lý với nhãn `netpolguard-lab=rq-single`. Không gắn nhãn cho namespace đang phục vụ người dùng. Trình chạy không tạo hạ tầng, không triển khai ứng dụng và không tắt máy. Không chạy đồng thời hai đợt trên cùng cụm.

Ví dụ dưới đây thực hiện một cặp đầu tiên. Chỉ chạy khi đã xác định đúng tệp cấu hình và ngữ cảnh lab. Lệnh này thay đổi hoặc xóa tạm một NetworkPolicy rồi áp dụng lại bản nền.

```powershell
python -m scripts.run_s2_block small results/s2-small-r1-00 --context kind-lab --kubeconfig ./lab.config --round 1 --offset 0 --count 1 --execute-isolated-lab
```

Chỉ số ca bắt đầu từ 0 đến 17 trong từng vòng 1 đến 5. Chọn số ca phù hợp thời gian còn lại của lab. Để chạy tiếp, dùng thư mục mới và chỉ số chưa có kết quả hợp lệ. Dùng mã đã commit và ghi nhận mọi thay đổi môi trường. Nếu bị mất máy hoặc tiến trình bị buộc dừng, kiểm tra lại chính sách và Pod trước khi tiếp tục. Khối khôi phục trong mã không thể bảo đảm chạy khi máy bị tắt đột ngột.

## Đọc bằng chứng

- `block.json`, `nodes.json`, `version.json`, `cilium.json`, `*-deployments.json` và `operations.jsonl` ghi cấu hình, lệnh quản trị và mã nguồn. Các tệp có thông tin nội bộ của cụm, cần rà soát trước khi chia sẻ.
- Ba lượt toàn ma trận ban đầu phải khớp với TAM. Mỗi ca chạy lần lượt hai chiến lược theo lịch, mỗi chiến lược gọi hai tiến trình ứng dụng song song. `elapsed.json` tính thời gian thực của cả nhánh, gồm khởi động tiến trình và lập kế hoạch. Không cộng hai thời gian ứng dụng và không tính triển khai, khôi phục vào thời gian nhánh.
- Chỉ dùng `caseNN/verified.json` khi đã kiểm tra kết quả, số lần thử và khôi phục toàn ma trận. `complete.json` chỉ xác nhận xong phần lịch đã yêu cầu. Mọi ca lỗi giữ lại riêng để báo cáo, tránh chỉ chọn lượt nhanh nhất. Mã 3 do bỏ qua một phần TAM không phải kết luận CI đạt.
- Xem [quy tắc chấm từng cặp](rq2-replay.md) và [cấu hình đo](ec2-reproduction.md). Không gộp với kết quả lịch sử S1. Khi tổng hợp, báo riêng theo ứng dụng và quy mô, giữ cả cặp có thời gian tăng và các ca không có sai lệch.

## Hai thước đo thời gian trong verified.json

- strategyWallSeconds là thời gian toàn nhánh. Bộ chạy dùng cùng đồng hồ đơn điệu của tiến trình điều phối để ghi startMonotonic và endMonotonic. Khi kiểm tra lại, hai khoảng phải có độ dài dương, khớp wallSeconds và không chồng lấn theo thứ tự trong order.json. Chỉ so sánh các mốc trong cùng một lần chạy của tiến trình.
- probeWindowSeconds là thời gian của bước probe theo từng ứng dụng, từ sau kiểm tra sẵn sàng đến trước kiểm tra ổn định sau đo. Khoảng này gồm cả phép thử đối chứng và thời gian chờ giữa các lần thử. Mỗi giá trị phải dương và không vượt thời gian tiến trình tương ứng. Hai ứng dụng chạy song song nên không cộng các khoảng này để suy ra thời gian toàn nhánh.
- timeReductionPct tính trên toàn nhánh. probeWindowReductionPct tính riêng từng ứng dụng. Cả hai dùng 100 × (1 − thời gian S2 / thời gian toàn ma trận) trong cùng cặp. Giữ giá trị âm. Ứng dụng không được thăm dò có cửa sổ và tỷ lệ giảm bằng null. Khi báo trung vị theo ứng dụng cần nêu số cặp có đủ hai cửa sổ và số cặp bỏ qua.
- Tệp cũ chỉ có wallSeconds không đủ bằng chứng để kiểm tra lại thứ tự theo cách này. Không điền bù thời điểm hoặc áp dụng tiêu chí mới hồi tố cho 180 cặp S1.

Kiểm tra ngoại tuyến bằng hai lệnh sau. Các thời gian trong bài kiểm thử là dữ liệu giả lập.

~~~powershell
python -m unittest discover -s tests -p test_s2_block.py
python -m unittest discover -s tests -p test_runtime_integration.py
~~~

## Tổng hợp nhiều đợt cùng quy mô

Dùng các thư mục gốc của từng đợt đã hoàn thành. Ví dụ dưới đây minh họa hai đợt quy mô nhỏ. Lệnh chỉ đọc bằng chứng tại máy, cần chọn tệp đầu ra mới.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.summarize_s2 small results/s2-small-summary.json results/s2-small-01 results/s2-small-02
python -m unittest discover -s tests -p test_summarize_s2.py
~~~

Lệnh đối chiếu cấu hình đầu vào với kế hoạch được tạo lại, ba lượt nền mỗi đợt, phép sửa, thứ tự, số lần thử, kết quả từng cặp và lượt khôi phục. Nếu thiếu complete.json, trùng mã lần chạy, trùng vị trí trong lịch hoặc khác commit, phiên bản Kubernetes, kubelet, ảnh Cilium hay dung lượng nút, lệnh dừng. Những thông tin này chưa đủ để xác nhận cùng tải nền hoặc cùng loại máy vật lý. Cần giữ nhật ký mọi lần chạy lỗi và báo cáo riêng các lần thử lại. Lệnh chỉ phát hiện trùng trong các thư mục được cung cấp.

- scheduleComplete chỉ xác nhận đủ 90 vị trí của một quy mô. Nếu còn missing, bảng chỉ phản ánh tiến độ. Không chọn bỏ các cặp có thời gian tăng.
- byApplication phân nhóm theo ứng dụng bị sửa. Số lần thử và thời gian toàn nhánh tính cho cả hai ứng dụng. medianTargetWindowReductionPct chỉ dùng cửa sổ thăm dò của ứng dụng bị sửa. byFirstStrategy giúp so sánh hai thứ tự chạy.
- sameDirectionRecall lấy tổng số lượt sai lệch trùng quan hệ và chiều chia tổng số lượt sai lệch do toàn ma trận ghi nhận. Khi mẫu số bằng 0, chỉ số để trống (null). Đây là mức phát hiện tương đối cho RQ2. Ca không có sai lệch vẫn được tính khi đánh giá chi phí.
- omittedDrifts đếm sai lệch thuộc quan hệ bị bỏ qua. disagreements đếm kết luận khác nhau trên quan hệ đã đo, gồm cả khi toàn ma trận ghi nhận khớp nhưng S2 ghi nhận sai lệch. Không cộng hai số này để suy ra số âm tính giả.

## Kiểm tra ứng dụng nằm ngoài phạm vi thay đổi

Ngày 16/12/2026, dùng lịch và dữ liệu từ 499b7625 cùng phép kiểm tra trong tests/test_s2_skipped.py. Thử 18 thay đổi ở mỗi quy mô, mỗi thay đổi một lần. Chạy hàm xử lý CLI của ứng dụng còn lại ngay trong tiến trình Python, chặn việc tạo tiến trình ngoài và dùng tệp tạm. Không kết nối cụm. Không dùng thời gian của bài thử này trong RQ2.

| Chính sách thay đổi thuộc | Ứng dụng kiểm tra trạng thái | Lượt mỗi quy mô | Quan hệ chưa đo mỗi quy mô |
|---|---|---:|---:|
| TeaStore | Online Boutique | 9 | 9 × 27 = 243 |
| Online Boutique | TeaStore | 9 | 9 × 21 = 189 |

Cả 36 lần gọi đều trả mã 3, không có mẫu kết nối và không ghi nhận sai lệch hay kết quả khớp cho 864 lượt quan hệ ngoài phạm vi. Thử sửa cờ runtimeExecuted thành true hoặc xóa mã băm cấu hình trong bằng chứng khiến bước đối chiếu từ chối. Phép thử kiểm tra trạng thái nhánh bỏ qua. Cần đo trực tiếp nhánh được chọn và đối chiếu toàn ma trận để biết có sai lệch thực tế nào bị bỏ sót.

~~~powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -p test_s2_skipped.py
python -m unittest discover -s tests -p test_runtime_integration.py
~~~

## Ghép các vòng và kiểm tra ảnh hưởng của thứ tự chạy

Ngày 17/12/2026, nhóm đối chiếu lịch với [vòng nhỏ đầu tiên](s2-small-r1/README.md). Để ghép tiếp với vòng này, giữ mã chạy 6029999eca6669a81ca7b1d0ac4cebdcf16f0036. Dùng mã phân tích mới trên máy cục bộ. Chương trình tổng hợp đối chiếu mã Git, phiên bản Kubernetes, kubelet, ảnh Cilium, tài nguyên nút và dữ liệu đầu vào giữa các đợt. Nếu điều kiện khác nhau, cần phân tích riêng. Mỗi lần tổng hợp chỉ dùng một quy mô.

| Quy mô | Vòng chưa đo | Cặp | Lần thử chính toàn ma trận dự kiến | Lần thử chính S2 dự kiến |
|---|---|---:|---:|---:|
| Nhỏ | 2–5 | 72 | 5.976 | 288 |
| Vừa | 1–5 | 90 | 42.570 | 2.160 |

Phân tích bổ sung này được đề ra sau khi xem vòng 1. Giữ toàn bộ năm vòng cho chỉ số chính. Trong mỗi quy mô, ghép cùng mã ứng dụng và ca giữa vòng 1–2, rồi 3–4. Mỗi nhóm hai vòng phải đảo thứ tự chiến lược. Lấy mức giảm thời gian khi S2 chạy trước trừ mức giảm khi toàn ma trận chạy trước, tính bằng điểm phần trăm. Nếu đủ lịch, có 36 chênh lệch cho 18 ca ở mỗi quy mô. Báo cáo trung vị của các chênh lệch. Giá trị dương nghĩa là mức giảm thường cao hơn khi S2 chạy trước. Thời điểm đo cũng thay đổi giữa các vòng nên chưa thể quy kết nguyên nhân cho thứ tự.

Vòng 5 và các lượt thiếu đối ứng được liệt kê riêng trong orderDiagnostic.unmatched. Với dữ liệu vòng nhỏ đầu tiên, cả 18 lượt đều chưa ghép được, medianDifferencePp là null. Hai trung vị theo thứ tự ở vòng 1 thuộc các ca khác nhau.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.summarize_s2 small order-r1.json ../verify-s2-1612/out --verify-round docs/experiments/s2-small-r1 --order-diagnostic
python -m unittest discover -s tests -p test_s2_order.py
~~~

Khi có nhiều vòng, truyền lần lượt các thư mục dữ liệu sau đường dẫn tệp kết quả mới và giữ --order-diagnostic. Chỉ dùng --verify-round khi đối chiếu riêng một vòng đã công bố.

## Dựng lại lịch sau ba vòng nhỏ

Dùng [công cụ lập lịch còn lại](../../scripts/remaining_s2.py) với các thư mục đã giải nén từ [vòng 1](s2-small-r1/README.md) và [vòng 2–3](s2-small-r23/README.md). Mỗi nhóm --batch chứa các đợt cùng quy mô và môi trường. Liệt kê đầy đủ các đợt đã có, kể cả đợt bị ngắt. Công cụ không tự tìm các đợt khác ngoài danh sách. Khi có kết quả mới, thêm thư mục tương ứng và chọn thư mục đầu ra mới.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.remaining_s2 plan-r3 --batch small ../verify-s2-1612/out --batch small local-r2/out local-r3a/out local-r3b/out --interrupted local-r3a/out
python -m unittest discover -s tests -p test_remaining_s2.py
~~~

Công cụ dựng lại lịch từ mã nguồn, kiểm tra schedule.json của mỗi đợt, đối chiếu từng cặp với dữ liệu gốc và kiểm tra trùng vị trí giữa các nhóm. Chỉ tổng hợp số cặp, không gộp thời gian. Tệp progress.json ghi số cặp theo quy mô, môi trường và các lượt bị loại. Tệp remaining.csv giữ thứ tự, mã ca, chiến lược chạy trước, số lần thử dự kiến và mã băm cấu hình sau thay đổi.

| Quy mô | Đã kiểm chứng | Còn theo lịch 5 vòng | Toàn ma trận dự kiến còn lại | S2 dự kiến còn lại |
|---|---:|---:|---:|---:|
| Nhỏ | 54 | 36 | 2.988 | 144 |
| Vừa | 0 | 90 | 42.570 | 2.160 |

Vòng nhỏ 4 và 5 mỗi vòng có 18 cặp, chín cặp chạy toàn ma trận trước. Giữ mã chạy 6029999eca6669a81ca7b1d0ac4cebdcf16f0036. Mỗi vòng nhỏ dự kiến chạy trong một phiên riêng vì máy có hẹn giờ tự dừng sau bốn giờ. Kiểm tra nền và xuất dữ liệu đầy đủ từng phiên. Không suy ra thời gian chạy quy mô vừa từ quy mô nhỏ.

## Phân tách thời gian S2 ở quy mô nhỏ

Từ 90 cặp trong [vòng 1](s2-small-r1/README.md), [vòng 2, 3](s2-small-r23/README.md) và [vòng 4, 5](s2-small-r45/README.md), nhóm đọc lại 180 tệp evidence.json của ứng dụng có thay đổi. Mỗi cặp gồm một lượt toàn ma trận và một lượt S2. Vòng 3 dùng các ca 00–11 của đợt đầu và 12–17 của đợt chạy lại. Không dùng lượt 12 bị gián đoạn. Đây là phân tích lại cùng dữ liệu, không bổ sung quan sát cho 180 cặp S1.

**Ví dụ ở vòng 1.** Mỗi ô là trung vị thời gian tính bằng giây của chín ca trên ứng dụng tương ứng.

| Thành phần | TeaStore toàn ma trận | TeaStore S2 | Online Boutique toàn ma trận | Online Boutique S2 |
|---|---:|---:|---:|---:|
| Chuẩn bị thăm dò | 14,29 | 8,40 | 13,24 | 9,01 |
| Giai đoạn thăm dò | 139,87 | 23,01 | 79,14 | 11,42 |
| Trong đó, kết nối chính | 28,61 | 7,28 | 18,65 | 2,43 |
| Trong đó, đối chứng trước và sau | 104,21 | 10,82 | 51,99 | 3,61 |
| Dọn dẹp | 35,65 | 11,83 | 20,96 | 8,82 |
| Toàn nhánh kiểm thử | 193,82 | 46,87 | 190,68 | 32,83 |

Chuẩn bị gồm kiểm tra trạng thái ứng dụng và điều kiện thực thi, tạo Pod thăm dò, chờ Pod và chính sách sẵn sàng. Giai đoạn thăm dò tính theo probeWindow, bao gồm cả khoảng đợi giữa các thao tác. Với mỗi lần thử, nhóm tính từ lúc bắt đầu đối chứng đầu tiên tới lúc kết thúc đối chứng cuối cùng của từng nhóm trước và sau, rồi cộng hai khoảng đó. Hai dòng “Trong đó” đã nằm trong giai đoạn thăm dò. Tệp kết quả còn lưu thời gian kiểm tra độ ổn định và tạo OAM.

Toàn nhánh dùng thời gian thực trôi qua của chiến lược trên cả hai ứng dụng chạy song song. Tên cột cho biết ứng dụng bị sửa. Không cộng thời gian của hai ứng dụng hoặc cộng các trung vị để suy ra tổng. Khi sửa Online Boutique, toàn ma trận vẫn phải đợi TeaStore hoàn thành. Đây là lý do cần phân biệt thời gian của ứng dụng bị sửa với thời gian của cả nhánh. Thời gian này chưa bao gồm toàn bộ quy trình CI.

**Trung vị mức giảm theo từng cặp.** Với mỗi đại lượng, tính 100 × (1 − S2 / toàn ma trận) trong từng cặp rồi lấy trung vị của chín ca. Không chia hai trung vị trong bảng trên.

| Vòng | Ứng dụng bị sửa | Kết nối chính | Đối chứng | Giai đoạn thăm dò | Toàn nhánh |
|---|---|---:|---:|---:|---:|
| 1 | TeaStore | 74,92% | 89,64% | 83,56% | 76,19% |
| 2 | TeaStore | 74,83% | 89,68% | 83,63% | 76,01% |
| 3 | TeaStore | 75,24% | 89,53% | 83,54% | 76,20% |
| 4 | TeaStore | 75,05% | 89,73% | 83,54% | 76,00% |
| 5 | TeaStore | 75,04% | 89,68% | 83,66% | 76,20% |
| 1 | Online Boutique | 87,08% | 92,97% | 85,58% | 82,79% |
| 2 | Online Boutique | 87,09% | 93,04% | 85,78% | 82,85% |
| 3 | Online Boutique | 86,94% | 93,06% | 85,50% | 82,86% |
| 4 | Online Boutique | 87,14% | 93,04% | 85,58% | 82,70% |
| 5 | Online Boutique | 86,90% | 92,96% | 85,42% | 82,48% |

Với TeaStore ở vòng 1, số lần thử chính của cả nhánh giảm từ 83 xuống 6. Riêng ứng dụng TeaStore giảm từ 56 xuống 6. Dù còn ít kết nối, S2 vẫn cần chuẩn bị và dọn dẹp. Vì vậy, mức giảm số lần thử trên cả nhánh (92,77%) không thể dùng thay mức giảm thời gian thực tế (76,19%). Các số liệu trên không cho biết tác động của việc bỏ đối chứng vì cả hai chiến lược đều giữ đối chứng.

[Tệp kết quả năm vòng](s2-small-r45/target-costs-five.json) được tạo từ [mã phân tích](../../scripts/s2_target_costs.py) dùng lại [cách tính thời gian đối chứng](../../scripts/scale_stage_costs.py). Sau khi đối chiếu mã băm các gói gốc theo từng vòng, dùng sáu thư mục out đã giải nén theo đúng thứ tự và một đường dẫn đầu ra mới.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.s2_target_costs ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out s2-costs-local.json
python -m unittest discover -s tests -p test_s2_target_costs.py
~~~
