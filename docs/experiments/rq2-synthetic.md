# Kiểm tra phạm vi lựa chọn độc lập ứng dụng mẫu

## Kết quả trên cụm Kubernetes

Mười kịch bản được chạy một lần trong mỗi bố trí, tổng cộng 20 cụm kind tạm, mỗi cụm một nút với Kubernetes 1.33.0 và Cilium 1.18.3. [Ca đầu](https://github.com/hutusnov/KLTN/actions/runs/50297452322), [ba ca tiếp theo](https://github.com/hutusnov/KLTN/actions/runs/50298689584) và [16 ca còn lại](https://github.com/hutusnov/KLTN/actions/runs/50300061264) dùng cùng mã thăm dò. Trong cả 20 ca, chín quan hệ đều khớp TAM tương ứng khi mở kết nối, áp chính sách nền và khôi phục. Hai bố trí cho cùng tập quan hệ được chọn và cùng phân loại sai lệch trong từng kịch bản.

| Phạm vi | Số ca | Lần thử toàn ma trận | Lần thử S2 | Sai lệch phát hiện cùng chiều |
|---|---:|---:|---:|---:|
| Chỉ thay đổi chính sách | 14 | 126 | 80 | 42/42 |
| Đổi nhãn Pod hoặc namespace, S2 đo toàn bộ | 4 | 36 | 36 | 4/4 |
| Đầu vào giữ nguyên | 2 | 18 | 0 | Không có quan sát S2 |

Trong 18 ca có thăm dò ở cả hai nhánh, S2 giảm 46/162 lần thử chính (28,40%). Riêng nhóm chỉ đổi chính sách giảm 46/126 (36,51%). Toàn ma trận ghi nhận 28 lượt thừa quyền và 18 lượt thiếu quyền. S2 phát hiện cùng chiều cả 46 lượt. Đây là số lượt quan hệ sai lệch lặp qua hai bố trí, không phải 46 lỗi độc lập. Hai ca giữ nguyên đầu vào trả mã 3 ở nhánh S2, không đưa vào hai tỷ lệ trên.

Kết quả cho thấy công cụ có thể kiểm tra các workload tự dựng ngoài TeaStore và Online Boutique trong phạm vi chín quan hệ TCP đã khai báo. Các ca dùng thứ tự cố định, toàn ma trận trước S2. Không gộp thời gian với phép đo EC2 có đảo thứ tự. Không suy rộng sang mọi chính sách hoặc coi dự đoán tĩnh là nhãn độc lập của RQ1.

### RQ2 – Ảnh hưởng của thời gian chờ

Trong bốn ca đổi nhãn, cả hai chiến lược thử đủ chín quan hệ. Dù số lần thử bằng nhau, trung vị mức giảm thời gian toàn lệnh là 38,49%. Nếu chỉ xét cửa sổ thăm dò, mức giảm tương ứng là 0,70%. Hai trung vị được tính riêng, không lấy hiệu để ước lượng chi phí chờ.

Ở ca đổi nhãn Pod trong cùng không gian tên, nhánh toàn ma trận chờ ứng dụng sẵn sàng 34,23 giây, còn S2 chờ 1,08 giây. Thời gian thăm dò lần lượt là 29,83 và 29,91 giây. Ở ca đổi nhãn không gian tên khi tách nguồn và đích, thời gian chờ Pod thăm dò và chính sách là 32,63 và 4,54 giây. Thứ tự chạy cố định có thể khiến nhánh đầu chịu phần lớn thời gian chờ sau thay đổi.

| Lần thử S2 trên 9 | Số ca | Trung vị mức giảm toàn lệnh | Trung vị mức giảm trong cửa sổ thăm dò |
|---:|---:|---:|---:|
| 4 | 6 | 32,25% | 50,58% |
| 5 | 2 | 34,08% | 41,64% |
| 7 | 2 | 14,71% | 22,39% |
| 8 | 4 | 6,64% | 9,25% |
| 9 | 4 | 38,49% | 0,70% |

[Bảng theo ca](synthetic-windows.csv) lấy thời gian toàn lệnh từ synthetic.time.json và thời gian từng giai đoạn từ stageSeconds trong evidence.json. Trong từng nhóm, tính 100 × (1 − thời gian S2 / thời gian toàn ma trận) cho từng cặp rồi lấy trung vị. Hai ca không thăm dò có ô thời gian thăm dò trống. Các nhóm khác nhau về loại thay đổi, số kết nối bị chặn và số quan hệ được chọn. Bảng chỉ mô tả các lượt đã đo. Không dùng để suy ra mức tăng tốc do thuật toán, hiệu chỉnh kết quả EC2 hay trừ thời gian chờ khỏi số đo gốc.

Chạy `python -m scripts.synthetic_windows ./archives windows-local.csv` với bộ ZIP gốc để dựng lại bảng. Lệnh in bốn cột theo thứ tự như trên.

### RQ1 – Đối chiếu bổ sung với NP-Guard

Nhóm chạy lại NP-Guard trên các cấu hình đã lưu và dựng lại OAM từ 20 gói thực nghiệm. Mỗi ca chỉ lấy lần đo toàn ma trận sau thay đổi, kể cả hai ca đối chứng giữ nguyên đầu vào. Với từng quan hệ, nhóm so quyền do NP-Guard dự đoán với TAM để xác định sai lệch dự kiến, sau đó đối chiếu với phân loại từ OAM. Dữ liệu S2 không tham gia phép tính này.

| Bố trí | Thừa quyền | Thiếu quyền | Khớp TAM | Báo sai | Bỏ sót | Sai chiều |
|---|---:|---:|---:|---:|---:|---:|
| Chung không gian tên | 14 | 9 | 67 | 0 | 0 | 0 |
| Tách nguồn và đích | 14 | 9 | 67 | 0 | 0 | 0 |

Trên 180 lượt quan hệ, độ chính xác của cảnh báo là 46/46, độ bao phủ sai lệch là 46/46, F1 bằng 1 và tỷ lệ dương tính giả là 0/134. Đối với ba kịch bản không có sai lệch ở cả hai bố trí, các chỉ số có mẫu số bằng 0 được ghi là null. [Chi tiết theo dạng thay đổi](synthetic-study-scores.json).

Các kết quả này đo mức nhất quán với một công cụ phân tích tĩnh trên mười kịch bản tự dựng. Hai công cụ dùng chung cấu hình đầu vào và TAM. NP-Guard đã được dùng để kiểm tra các kịch bản trước khi chạy. Vì vậy, kết quả không chứng minh TAM phản ánh đúng nhu cầu nghiệp vụ và không thay cho hai lượt đọc nhãn độc lập của bộ 18 ca EC2. Không gộp 180 lượt quan hệ này với 180 cặp đo EC2.

### Kiểm tra lại dữ liệu gốc

[Danh sách 20 tệp và SHA-256](synthetic-study-manifest.json) · [Kết quả từng ca](synthetic-study-results.json) · [Chương trình đọc lại](../../scripts/replay_synthetic_study.py). Đặt các ZIP gốc trong cùng thư mục và dùng tên tệp đầu ra mới. Chương trình kiểm tra từng giai đoạn trước khi tổng hợp.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_synthetic_study ./archives docs/experiments/synthetic-study-manifest.json replay.json
git diff --no-index --ignore-cr-at-eol docs/experiments/synthetic-study-results.json replay.json
~~~

## Thiết kế kịch bản

[Chương trình tạo dữ liệu](../../scripts/rq2_synthetic.py) tạo bốn workload logic, hai nguồn client và guest, hai đích alpha và beta. Mỗi nguồn có hai quan hệ TCP tới mỗi đích trên cổng 80 và 81. Nền chỉ cho phép client tới cổng 80 của hai đích. Quan hệ thứ chín cho phép client tới guest ở cổng 80, dùng để kiểm tra phạm vi khi sửa Egress. Mỗi ca bắt đầu lại từ cùng cấu hình nền.

Chạy cùng mười tình huống trong một namespace chung và trong hai namespace tách nguồn khỏi đích. Bản mô tả Deployment chỉ gồm thông tin cần cho mô hình. Không dùng các đối tượng này để triển khai trực tiếp. [Kiểm thử](../../tests/test_rq2_synthetic.py) đổi tên Deployment, namespace và giá trị nhãn định danh, giữ nguyên mã logic để đối chiếu. Kết quả lựa chọn không đổi trong các lần đổi tên đã thử.

| Thay đổi | S1 chung / tách | S2 chung / tách | Quan hệ đổi quyền theo mô hình, mỗi bố trí |
|---|---:|---:|---:|
| Xóa chính sách alpha | 9 / 8 | 4 / 4 | 3 |
| Chính sách thứ hai giữ quyền cũ | 9 / 8 | 4 / 4 | 0 |
| Chuyển đích từ alpha sang beta | 9 / 8 | 8 / 8 | 3 |
| Một bộ chọn áp dụng cho cả hai đích | 9 / 8 | 8 / 8 | 6 |
| Chặn Egress của client | 9 / 9 | 5 / 5 | 3 |
| Đồng thời đổi Ingress và Egress | 9 / 9 | 7 / 7 | 5 |
| Đổi bộ chọn namespace của nguồn | 9 / 8 | 4 / 4 | 1 |
| Đổi nhãn namespace | 9 / 9 | 9 / 9 | 2 |
| Đổi nhãn Pod ngoài nhãn định danh | 9 / 9 | 9 / 9 | 0 |
| Không thay đổi | 0 / 0 | 0 / 0 | 0 |

[Bảng kết quả máy đọc được](rq2-synthetic.json) ghi riêng lựa chọn, sai lệch dự kiến và quan hệ bỏ qua. S0 xét đủ 9 quan hệ mỗi tình huống. Khi đổi nhãn, S2 quay về toàn ma trận. Khi không thay đổi, kế hoạch rỗng chưa xác nhận CI đạt. Trên 20 tổ hợp này, S1 và S2 không bỏ qua quan hệ nào được mô hình dự đoán đổi quyền. Không dùng con số đó để kết luận độ bao phủ thực tế hoặc thời gian chạy.

Trường hợp chuyển đích minh họa vì sao phải xét cả chính sách cũ. Nếu chỉ xét beta, kế hoạch bỏ qua alpha dù ba kết nối tới alpha đã đổi quyền theo mô hình. Trường hợp chính sách chồng lấn cho thấy thay đổi văn bản có thể giữ nguyên quyền. Hai tình huống chọn nhiều đích trong bố trí tách namespace không tiết kiệm thêm so với S1.

## Ranh giới phụ thuộc trong mã

- [S1](../../src/netpolguard/probe_planner/planning.py) và [S2](../../src/netpolguard/probe_planner/relation_pilot.py) nhận TAM và manifest. S2 hiện chỉ xét Deployment với nhãn mẫu cố định và bộ chọn matchLabels. Chưa chứng minh tính tổng quát trên các loại workload khác.
- [Trình chạy thực nghiệm](../../src/netpolguard/experiments/runner.py) giới hạn tiền tố kltn-s4- để cô lập bộ đo. Giữ nguyên điều kiện này. [Bộ cấu hình quy mô](../../scripts/single_node_scale.py) chứa quy tắc bản sao riêng của ứng dụng, nằm ngoài thuật toán chọn.
- [Kiểm tra hạ tầng](../../src/netpolguard/runtime/preflight.py) nhắc tên Train Ticket trong cảnh báo tài nguyên. Đây không phải nhánh lựa chọn quan hệ. Phép thử tổng hợp không xác nhận đường thực thi, đại diện định danh Pod hoặc tính đúng của CNI.

## Tái lập

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.rq2_synthetic synthetic-new.json
python -m unittest discover -s tests -p 'test_rq2_synthetic.py'
~~~

Dùng tệp đầu ra mới. [Định hướng nghiên cứu](../../research-design/dinh-huong-va-bang-chung.md) giải thích cách sử dụng kết quả trong khóa luận.

## Minh họa S2 qua dòng lệnh

Chạy từ thư mục gốc của kho mã. Ví dụ tạo dữ liệu giả lập trong thư mục mới, không cần cụm Kubernetes. Hai ảnh cấu hình chỉ chứa các trường cần cho bộ lập kế hoạch. Không triển khai chúng lên cụm.

~~~powershell
$env:PYTHONPATH = 'src'
$d = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
python -c "import json,sys,pathlib; from scripts.rq2_synthetic import scenarios; p=pathlib.Path(sys.argv[1]); p.mkdir(); case,t,b,a=next(scenarios(False)); print(case); [ (p/(k+'.json')).write_text(json.dumps(v)) for k,v in [('tam',t),('before',b),('after',a)] ]" $d
foreach ($rule in 'namespace-endpoints-v1','relation-endpoints-v1') {
    $plan = python -m netpolguard plan-probes --tam "$d/tam.json" --baseline-tam "$d/tam.json" --before "$d/before.json" --after "$d/after.json" --strategy change-aware --selection-rule $rule | ConvertFrom-Json
    $plan.selectionRule
    $plan.summary
    $plan.selectedRelations.relationId
}
python -m unittest discover -s tests -p 'test_selector_cli.py'
~~~

Ca remove xóa chính sách chiều vào của alpha. Bốn thành phần cùng namespace nên S1 chọn cả 9 quan hệ. S2 chọn 4 quan hệ có đích alpha. Trong số đó, mô hình dự kiến 3 quan hệ đổi trạng thái. Quan hệ thứ tư vẫn cần kiểm tra vì thuộc phạm vi tác động. Năm quan hệ còn lại chưa được đo.

Lệnh probe cũng nhận hai tùy chọn --strategy change-aware và --selection-rule relation-endpoints-v1. Nếu bỏ tùy chọn thứ hai, quy tắc vẫn là S1. Chỉ thử S2 khi đã kiểm chứng cấu hình gốc bằng toàn ma trận, các Deployment ổn định và ảnh cấu hình phản ánh đúng nhãn Pod. Khi thiếu TAM gốc, TAM thay đổi hoặc gặp thay đổi ngoài chính sách, kế hoạch chọn toàn bộ quan hệ. Kiểm tra fallbackReason trong logical-plan.json.

Bài kiểm thử thay bộ thăm dò bằng hàm giả lập, xác nhận 4 luồng được chuyển tới hàm và cố ý ngắt trước khi gửi gói tin. Mã thoát 3 trong phép thử này biểu thị thiếu bằng chứng. Để đánh giá RQ2 trên cụm cần thu riêng kết quả toàn ma trận và S2 với cùng cấu hình, đối chiếu từng mã quan hệ và lưu cả những ca không đủ bằng chứng. Không ghép vào 180 cặp EC2 của S1.

## Đối chiếu S2 với nhãn Pod đã quan sát

Kế hoạch dùng nhãn trong mẫu Deployment. Để kiểm tra giả định này, nhóm tính lại tập quan hệ từ các Pod trong originalInventory. Với chính sách được sửa, xét bộ chọn trước và sau thay đổi trong đúng không gian tên. Nếu ít nhất một bản sao khớp, lấy các quan hệ đi đến thành phần đó đối với Ingress hoặc đi từ thành phần đó đối với Egress. So sánh với tập mã quan hệ S2 đã chọn. Bước này không dùng nhãn sai lệch RQ1.

| Quy mô | Cặp | Danh sách Pod toàn ma trận | Danh sách Pod S2 | Lượt ghi nhận Pod | Danh sách cho tập quan hệ khác kế hoạch |
|---|---:|---:|---:|---:|---:|
| [Nhỏ, năm vòng](s2-live-small.json) | 90 | 180 | 90 | 3.780 | 0 |
| [Vừa, vòng đầu](s2-live-medium.json) | 18 | 36 | 18 | 1.782 | 0 |

Trong mỗi cặp, toàn ma trận ghi danh sách Pod của hai ứng dụng. S2 chỉ chạy trên ứng dụng có quan hệ được chọn. Với ứng dụng còn lại, nhóm chỉ đối chiếu được bằng danh sách từ toàn ma trận. Một Pod có thể xuất hiện trong nhiều lượt. Cả 5.562 lượt đều khác mẫu Deployment ở nhãn pod-template-hash và không có khác biệt nhãn nào khác. Các bộ chọn đích của 18 ca này không phụ thuộc vào nhãn đó.

Đây là kiểm tra thành viên của bộ chọn tại thời điểm đo trên cấu hình sau thay đổi. Cả bộ chọn cũ và mới đều được đối chiếu trên cùng danh sách Pod của từng lượt. Kết quả không chứng minh trạng thái Pod trước thay đổi, không xác nhận chính sách đã có hiệu lực và không bảo đảm S2 luôn chọn đủ quan hệ.

Chạy trên các thư mục đã giải nén và xác minh trước đó, dùng tên đầu ra mới. Đợt đầu quy mô vừa chỉ dùng sáu ca có verified.json, ca bị ngắt được lấy từ đợt sau.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.s2_live_scope small live-small.json r1/out r2/out r3a/out r3b/out r4/out r5/out
python -m scripts.s2_live_scope medium live-medium.json recovered/out m06/out m10/out m14/out
~~~

## Kiểm tra bổ sung khi nhãn Pod khác mẫu Deployment

Ca mô phỏng dùng hai không gian tên. Thay đổi thứ nhất xóa chính sách của alpha. Thay đổi thứ hai thêm chính sách Ingress chọn nhãn extra=yes. Trong mẫu Deployment, không có thành phần nào mang nhãn này. Khi một trong hai bản sao của beta có thêm nhãn, phạm vi chọn ban đầu chỉ có bốn quan hệ đến alpha, còn phạm vi tính từ Pod phải xét thêm bốn quan hệ đến beta. Đây là chênh lệch phạm vi cần thử, chưa phải bằng chứng cả bốn quan hệ đều đổi quyền.

Lệnh probe dùng relation-endpoints-v1 với kế hoạch chọn một phần sẽ kiểm tra nhãn Pod sau khi các thành phần sẵn sàng, trước khi tạo Pod thăm dò. Bộ lập kế hoạch xét cả nhãn trong mẫu lẫn nhãn của từng bản sao cho bộ chọn cũ và mới. Nếu còn quan hệ cần xét ngoài kế hoạch, quá trình dừng với mã 3. Xem liveScope.missing và liveScope.fallbackReason trong evidence.json. Cần kiểm tra lại cấu hình và chạy toàn ma trận trong một lượt riêng. Không tự đưa lượt này vào so sánh thời gian S2.

Trong kiểm thử giả lập, bộ kiểm tra ghi đúng bốn mã quan hệ bị bỏ qua và dừng trước khi tạo Pod. Khi dùng lại danh sách Pod của ứng dụng được S2 thử ở 90 cặp nhỏ và 18 cặp vừa, tập quan hệ không thay đổi. Phiên bản đo cũ chưa có bước kiểm tra này. Kết quả phát lại không cho biết chi phí bổ sung trên cụm. Kế hoạch rỗng vẫn không có danh sách Pod trực tiếp của nhánh S2. Nếu nhãn đã biến mất trước thời điểm thu thập, bước kiểm tra cũng không dựng lại được lịch sử nhãn.

~~~powershell
$env:PYTHONPATH = "src;."
python -m unittest discover -s tests -p test_selector_cli.py
~~~

### Phân biệt kiểm tra khi chạy và kiểm tra hồi cứu

Trong các tệp s2-live-small.json và s2-live-medium.json, replayOnly lần lượt bằng 90 và 18. Đây là số lượt S2 chọn một phần TAM mà nhóm có thể tính lại phạm vi từ danh sách Pod đã lưu. Không có bằng chứng bước kiểm tra bổ sung đã chạy trên cụm trong các lượt này. Mỗi cặp còn có một ứng dụng mà S2 không thăm dò (noS2Inventory). Hai số đếm này mô tả hai ứng dụng trong cùng một cặp.

Với mã mới, run_s2_block yêu cầu trường liveScope khi S2 chọn một phần TAM. Trước khi ghi verified.json, chương trình tính lại phạm vi từ originalInventory rồi đối chiếu với liveScope. Thiếu trường, khác kết quả hoặc có quan hệ cần thử nằm ngoài kế hoạch đều ngăn xác nhận lượt đo mới. recordedGuard đếm các lượt có bản ghi khớp. Khi phát lại dữ liệu cũ, nếu phát hiện quan hệ thiếu, công cụ lưu guardMissing trong differences để người đọc thấy trường hợp đó. Không thêm trường vào bằng chứng lịch sử. Không gộp thời gian chạy hai phiên bản.

## Hai chính sách cùng cấp quyền cho một đích

Ngày 18/12/2026, nhóm kiểm tra một tình huống mà [68 ca ghép khác đích](train-ticket-pilot.md) chưa thể hiện. Một kết nối vẫn được cấp quyền nếu còn một trong hai quy tắc tương đương. Vì vậy, chỉ gộp các cảnh báo của từng thay đổi riêng lẻ có thể bỏ sót tác động khi áp dụng đồng thời.

Trên mỗi ứng dụng, nhóm chọn một chính sách Ingress, sao chép với tên npg-overlap rồi dùng cấu hình có hai chính sách làm nền thử nghiệm. NP-Guard 1.4.4 không dự đoán sai lệch trên cấu hình gốc và nền có bản sao. Nhóm lần lượt đặt ingress thành danh sách rỗng ở chính sách gốc, bản sao và cả hai. Mỗi lần đều bắt đầu từ cùng một nền. Các chính sách vẫn tồn tại. Thí nghiệm giữ nguyên nhãn và TAM. NP-Guard bỏ qua quan hệ tự kết nối r008 của TeaStore.

| Chính sách được sao chép | Số quan hệ NP-Guard đối chiếu | Thiếu quyền khi sửa riêng bản gốc / bản sao | Thiếu quyền khi sửa cả hai | Số quan hệ S2 chọn mỗi ca |
|---|---:|---:|---:|---:|
| TeaStore · app-teastore-registry | 20/21 | 0 / 0 | 5 | 6 |
| Online Boutique · app-currencyservice | 27/27 | 0 / 0 | 2 | 3 |
| Train Ticket · app-ts-station-service | 216/216 | 0 / 0 | 11 | 12 |

Trong ba ca sửa đồng thời, S2 chọn đủ 18 quan hệ thiếu quyền mà NP-Guard dự đoán. Trong sáu ca sửa riêng, S2 vẫn chọn 42 lượt quan hệ mặc dù NP-Guard không dự đoán sai lệch. Lý do là S2 chọn theo đích của chính sách thay đổi, chưa loại các quyền được chính sách khác cấp trùng. Một quan hệ được chọn chỉ có nghĩa cần kiểm tra. Cảnh báo thực tế phải dựa trên kết quả thăm dò.

Đây là đối chiếu tĩnh có chủ đích trên ba đích. Không dùng để tính độ chính xác RQ1, thời gian thực thi hoặc số lần kết nối trên cụm. [Kết quả từng ca](rq2-overlap.json) lưu mã băm đầu vào và danh sách quan hệ. Tái lập tại mã nền 694a9a70 kèm tập lệnh trong bản cập nhật này, dùng tệp netpolicy có SHA-256 khớp bảng kê và một thư mục mới.

~~~sh
python -m scripts.rq2_overlap /path/to/netpolicy overlap-new
python -m unittest discover -s tests -p "test_rq2_overlap.py"
~~~

## Bộ cấu hình Kubernetes cho 20 ca độc lập ứng dụng

Chạy từ gốc kho mã với thư mục đầu ra mới. Tập lệnh chỉ tạo tệp trên máy cá nhân.

~~~sh
python -m scripts.synthetic_lab lab-input
python -m unittest discover -s tests -p "*synthetic*.py"
~~~

Mỗi cách bố trí (single, split) có mười ca. Mỗi ca gồm bốn Deployment ứng dụng, một nguồn kiểm tra cổng đích (witness) và một đích đối chứng (sentinel), mỗi Deployment yêu cầu một bản sao. Cổng TCP 80 và 81 trong mô hình chuyển thành 8080 và 8081 để tiến trình chạy với người dùng không đặc quyền. Mã quan hệ giữ hậu tố cũ để so sánh với mô hình. Dùng trường port của TAM khi đọc kết quả. Kiểm tra trực tiếp địa chỉ Pod, không qua Service.

| Giai đoạn | Tệp cấu hình | Cách kiểm chứng dự kiến |
|---|---|---|
| Trước chính sách ứng dụng | opened.json, open_tam.json | Cả chín kết nối phải thông. Giữ chính sách đối chứng trên sentinel. |
| Nền | before.json, tam.json | Cả chín quan hệ phải khớp khi kiểm tra toàn ma trận. |
| Thay đổi | after.json, tam.json, plan.json | Đo toàn ma trận và S2 trên cùng trạng thái. plan.json chỉ ghi kế hoạch tĩnh. |
| Khôi phục | before.json, tam.json | Trả đúng tập tài nguyên về nền rồi kiểm tra lại toàn ma trận. |

Dùng controls.json ở mọi giai đoạn. Nguồn witness cùng không gian tên với hai máy chủ. Quy tắc cho witness nằm trong chính sách ứng dụng để khi xóa chính sách cuối cùng ở đích, quy tắc bổ sung không vô tình duy trì trạng thái cô lập. Khi chặn lưu lượng đi của client, vẫn cho phép đường tới sentinel. Sentinel cho phép TCP 8090 và chặn TCP 8091.

Chỉ dùng trên cụm thử nghiệm biệt lập, mỗi lần một ca với không gian tên mới. Các tệp là ảnh chụp đầy đủ. Chỉ chạy kubectl apply sẽ giữ lại đối tượng đã biến mất khỏi ảnh sau, ví dụ chính sách one trong ca remove. Khi chuyển trạng thái phải đối chiếu danh sách tài nguyên, xử lý đúng đối tượng đã bỏ và xác nhận lại trước khi đo.

Kiểm tra tĩnh đối chiếu chín quan hệ, năm đường kiểm tra cổng đích và bốn đường tới sentinel trong từng trạng thái. Kế hoạch S2 khớp mô hình ban đầu ở 20/20 ca. Thử bỏ ngoại lệ tới sentinel trong ca egress làm kiểm tra đối chứng thất bại dù chín quan hệ ứng dụng giữ nguyên. Bước phân tích tĩnh không sử dụng Kubernetes API. Kết quả trên cụm được trình bày riêng.

### Đối chiếu cấu hình hoàn chỉnh bằng NP-Guard

Ngày 18/12/2026, nhóm dùng NP-Guard 1.4.4 để tính tập kết nối từ YAML của bộ thử trên. Mỗi ca có ba trạng thái gồm trước khi áp chính sách ứng dụng, cấu hình nền và sau thay đổi. Trong 60 lượt đối chiếu có 22 đầu vào khác nhau theo mã băm của cấu hình và ma trận mở rộng. Mỗi cách bố trí dùng chung trạng thái mở và nền, ca unchanged giữ nguyên nền. Mỗi đầu vào chỉ chạy công cụ một lần.

NP-Guard và mô hình của nhóm cho cùng kết quả trên chín quan hệ ứng dụng và chín đường đối chứng của từng đầu vào. Tất cả đường đối chứng giữ đúng kỳ vọng. [Bảng kết quả](npguard-synthetic.json) ghi mã băm từng trạng thái và chiều sai lệch sau thay đổi.

| Mỗi cách bố trí | Số ca | Lượt thừa quyền | Lượt thiếu quyền |
|---|---:|---:|---:|
| S2 xét thay đổi chính sách hoặc giữ nguyên cấu hình | 8 | 14 | 7 |
| S2 chuyển sang toàn ma trận khi đổi nhãn namespace hoặc Pod | 2 | 0 | 2 |

Cả hai cách bố trí có cùng phân bố. Tổng cộng 14/20 ca có sai lệch dự đoán. Trong 46 lượt sai lệch, 42 nằm trong phạm vi lựa chọn ở các ca không chuyển sang toàn ma trận. Bốn lượt còn lại thuộc hai ca đổi nhãn namespace. Nếu chỉ báo cáo 46/46 mà bỏ qua cơ chế chuyển sang toàn ma trận, người đọc có thể đánh giá quá cao khả năng thu hẹp phạm vi của S2. Hai công cụ dùng cùng dữ liệu đầu vào nên sự đồng thuận này chưa chứng minh kết nối thực tế.

Tái lập với bộ sinh tại 6808c26b và tập lệnh đối chiếu đi kèm bảng kết quả. Thư mục đầu ra phải chưa tồn tại. Chương trình kiểm tra mã băm công cụ trước khi chạy. Gói NetPolGuard-Synthetic-NPGuard-22.zip chứa YAML, kết quả, nhật ký và bảng tổng hợp, SHA-256 `acc03a0f91003f534c2b735ee0209c0533975911c79b8ac4fe60b34256380228`.

~~~sh
python -m scripts.compare_synthetic_lab /path/to/netpolicy output-new
python -m unittest discover -s tests -p "*synthetic*.py"
~~~

### Điều kiện trước khi đo bằng Cilium

Tại 65a9989b, bộ chuyển đổi chính sách trong dedicated.py đọc được 20/20 trạng thái mở nhưng từ chối cả 20 trạng thái nền và 20 trạng thái sau thay đổi do gặp namespaceSelector. Vì vậy kết quả tĩnh của NP-Guard chưa đủ để xác nhận có thể bắt đầu đo.

Bản sửa hỗ trợ namespaceSelector có matchLabels không rỗng, dùng riêng hoặc cùng podSelector trong một phần tử from hoặc to. Ví dụ khi client thuộc namespace có nhãn zone=front và đích ở back, điều kiện nhập vào Cilium phải đồng thời khớp nhãn Pod của client và nhãn zone của namespace nguồn. Không tự thêm yêu cầu nguồn phải thuộc back. Cách ghép dựa trên [mã chuyển đổi của Cilium 1.18.3](https://github.com/cilium/cilium/blob/v1.18.3/pkg/k8s/network_policy.go#L80-L130) và [hằng số nhãn namespace](https://github.com/cilium/cilium/blob/v1.18.3/pkg/k8s/apis/cilium.io/const.go#L30-L46). Các trường hợp namespaceSelector rỗng, matchExpressions và ipBlock vẫn bị từ chối.

Chạy `python -m unittest discover -s tests -p "test_runtime*.py"` và các kiểm thử synthetic ở trên. Sau sửa, cả 60 lượt cấu hình qua bước chuyển đổi TAM và chính sách. Các lượt dùng lại trạng thái nền, không tính thành 60 mẫu độc lập. Chưa có dữ liệu từ cilium-dbg để xác nhận quy tắc đã được nhập trên từng nút. Khi đo phải giữ bước so sánh chính sách đã nhập và kiểm tra trạng thái điểm cuối. Dừng nếu hai bên chưa khớp.

### Khi nhãn namespace thay đổi trước khi thăm dò

Trong ca namespace-label, nhãn zone của namespace nguồn đổi nhưng NetworkPolicy vẫn giữ nguyên. Chỉ so phiên bản chính sách không cho biết Cilium đã nhận giá trị zone mới của từng Pod hay chưa. Với chính sách sử dụng namespaceSelector có matchLabels, bước kiểm tra trước và sau thăm dò đối chiếu tên namespace và các khóa được sử dụng ở cả Ingress và Egress với nhãn trong danh tính Cilium của từng điểm cuối tham gia. Bản ghi namespaceLabels lưu null nếu khóa vắng mặt, chuỗi rỗng nếu nhãn tồn tại với giá trị rỗng. Cấu trúc dữ liệu tham chiếu [Identity của Cilium 1.18.3](https://github.com/cilium/cilium/blob/v1.18.3/api/v1/models/identity.go#L18-L27) và [cách xuất nhãn](https://github.com/cilium/cilium/blob/v1.18.3/pkg/labels/labels.go#L574-L581).

Trong [kiểm thử mô phỏng](../../tests/test_runtime_namespace_barrier.py), cả kho chính sách và điểm cuối cùng ở phiên bản 5. Điểm cuối ở trạng thái sẵn sàng nhưng còn nhãn cũ bị từ chối. Khi nhãn khớp, bước kiểm tra thành công. Ca xóa nhãn cũng yêu cầu nhãn cũ biến mất. Cấu hình không dùng bộ chọn namespace giữ cách kiểm tra trước đây. Kết quả này chưa xác nhận độ trễ đồng bộ trên cụm hoặc sự hội tụ trên mọi nút từ xa.

### Lệnh chuẩn bị và chạy một ca trên kind

Từ gốc kho mã, đặt PYTHONPATH gồm src và thư mục hiện tại. Lệnh đầu tạo bảy tệp đầu vào và sequence.json trong thư mục mới, không liên hệ Kubernetes.

~~~sh
python -m scripts.run_synthetic_lab split remove plan-remove
~~~

Chỉ dùng lệnh tiếp theo khi đã có một cụm kind dùng riêng tên npg-synthetic, một nút npg-synthetic-control-plane, Cilium đang chạy và chưa có NetworkPolicy. Dùng kubeconfig riêng của cụm. Lệnh có ghi tài nguyên vào cụm. Không dùng trên cụm chia sẻ.

~~~sh
python -m scripts.run_synthetic_lab split remove run-remove --execute-kind /path/to/kubeconfig
~~~

Tập lệnh tạo namespace mới, ghi UID và kiểm tra lại trước khi chuyển giai đoạn. Thứ tự chạy gồm mở kết nối, kiểm tra nền, đo toàn ma trận sau thay đổi, đo S2 trên cùng trạng thái và kiểm tra sau khôi phục. Mỗi cặp Pod thử một lần, thời hạn kết nối 1 giây, chờ sẵn sàng tối đa 240 giây mỗi bước chờ, kiểm tra cách nhau 2 giây. Thứ tự cố định phục vụ kiểm tra chức năng. Không ghép thời gian vào chuỗi EC2 có đảo thứ tự.

Đọc run.json, cluster.json và commands.jsonl để biết mã nguồn, cấu hình và thao tác. Mỗi giai đoạn lưu lệnh, thời gian, nhật ký và dữ liệu thăm dò trong thư mục riêng. comparison.json chỉ được ghi khi kiểm tra lại bằng chứng thành công, bao gồm lượt sau khôi phục. Trường omittedDrift liệt kê sai lệch toàn ma trận phát hiện ở các quan hệ bị S2 bỏ qua. Khi S2 không chọn quan hệ nào, số lần thử bằng 0 và không có bằng chứng kết nối mới.

Sau khi bắt đầu áp thay đổi, tập lệnh cố gắng trả về nền kể cả khi đo lỗi. Nếu bị ngắt cưỡng bức hoặc khôi phục thất bại, giữ nhật ký và kiểm tra cụm trước khi dùng lại. Tập lệnh giữ namespace sau phép đo để đối chiếu, không tự xóa cụm. Dùng cụm thử mới cho ca tiếp theo sau khi lưu kết quả và dọn cụm thử cũ.

Đã tạo kế hoạch cho 20 ca, thử luồng CLI không chọn quan hệ với kubeconfig không tồn tại và kiểm thử mô phỏng các nhánh lỗi. Đã chạy đủ 20 ca trên cụm tạm.

### Khi hai chiến lược cùng cho kết quả khác dự đoán

Trước khi đo, static_labels.json lưu phân loại dự kiến của chín quan hệ sau thay đổi. Chạy lại scripts.compare_synthetic_lab với NP-Guard cho cùng danh sách sai lệch và cùng chiều ở 20 ca. Trong mỗi bố trí, 90 lượt quan hệ gồm 67 khớp, 14 thừa quyền và 9 thiếu quyền theo mô hình. Hai bố trí lặp cùng mười kịch bản. Đây là dự đoán tĩnh, chưa phải kết quả RQ1 trên cụm.

Sau khi khôi phục thành công, đọc staticVsFull trong comparison.json để xem từng quan hệ mà toàn ma trận khác dự đoán. Nếu cả hai chiến lược cùng báo khớp trong khi dự đoán là thiếu quyền, disagreementOnTested vẫn rỗng nhưng staticVsFull ghi nhận khác biệt. Cần xem lại chính sách, mô hình và bằng chứng thăm dò trước khi quy nguyên nhân. Phép tính RQ2 vẫn dùng toàn ma trận làm tham chiếu. Khi toàn ma trận không thấy sai lệch, sameDirectionRecall là null.

## Kiểm chứng trên Kubernetes với hai namespace

Ngày 18/12/2026, [lượt 50297452322](https://github.com/hutusnov/KLTN/actions/runs/50297452322) chạy split/remove ở commit 0dc1351d08091e6afa5838fcc72e3a656fb53ae6 trên Ubuntu 24.04 của GitHub Actions. Cụm kind 0.28.0 một nút dùng Kubernetes 1.33.0 và Cilium 1.18.3. [Lượt trước](https://github.com/hutusnov/KLTN/actions/runs/50297058194) dừng trước khi đo vì Cilium chưa sẵn sàng. Lượt sau chờ DaemonSet sẵn sàng. Cả hai lượt đã dọn cụm.

| Giai đoạn | Lần thử chính | Kết quả | Giây tính từ khi gọi CLI |
|---|---:|---|---:|
| Mở kết nối | 9 | 9 khớp với TAM mở | 49,43 |
| Chính sách nền | 9 | 9 khớp | 44,17 |
| Xóa npg-split-one, toàn ma trận | 9 | 6 khớp, 3 thừa quyền | 41,09 |
| Giữ nguyên thay đổi, S2 | 4 | 1 khớp, 3 thừa quyền, 5 chưa thử | 26,98 |
| Khôi phục chính sách | 9 | 9 khớp | 45,15 |

Sau khi xóa chính sách chiều vào của alpha, client kết nối được tới TCP 8081 và guest kết nối được tới TCP 8080 và 8081 trái với TAM. Cả hai chiến lược phát hiện đúng ba quan hệ trên. Năm quan hệ S2 không thử đều khớp khi đo toàn ma trận. Số lần thử chính giảm 5/9 (55,56%). Một lần chạy theo thứ tự cố định chỉ chứng minh luồng kiểm thử hoạt động trong ca này. Không gộp thời gian với EC2 hoặc suy ra hiệu quả cho các ca khác.

[Tóm tắt gốc](synthetic-50297452322.json) · [Workflow](../../.github/workflows/synthetic-kind.yml). Tệp NetPolGuard-synthetic-50297452322.zip có SHA-256 d912dfeb586608c8d17cc8eccb17ca8f6afd9d5bd089e7b44217e7611845f79e. Sau khi giải nén, dùng thư mục trial để kiểm tra lại dữ liệu từng giai đoạn mà không cần cụm.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_synthetic_lab split remove ./trial
~~~

## Thay đổi nhãn, thay đổi hai chiều và ca đối chứng

[Lượt 50298689584](https://github.com/hutusnov/KLTN/actions/runs/50298689584) tại commit 7ec5c45f chạy ba ca trên ba cụm riêng, cùng cấu hình một nút Kubernetes 1.33.0 và Cilium 1.18.3. Trong từng ca, cả chín quan hệ khớp ở bước mở kết nối, kiểm tra nền và khôi phục theo TAM tương ứng. [Dữ liệu tổng hợp và mã băm tệp gốc](synthetic-50298689584.json) lưu kết quả theo từng ca.

| Ca | Số lần thử toàn ma trận / S2 | Quan sát | Thời gian CLI toàn ma trận / S2 (giây) |
|---|---:|---|---:|
| namespace-label | 9 / 9 | Hai chiến lược cùng ghi nhận 2 thiếu quyền | 81,07 / 52,04 |
| combined | 9 / 7 | Hai chiến lược cùng ghi nhận 3 thiếu quyền và 2 thừa quyền | 55,69 / 47,03 |
| unchanged | 9 / 0 | Toàn ma trận khớp 9 quan hệ. S2 không đo | 47,15 / 0,16 |

Khi nhãn namespace thay đổi, S2 chuyển sang đo toàn ma trận vì có thay đổi ngoài chính sách. Client mất quyền kết nối tới alpha và beta tại TCP 8080. Chênh lệch thời gian trong ca này xuất hiện dù số lần thử bằng nhau. Với một lượt theo thứ tự cố định, chưa thể quy chênh lệch cho thuật toán lựa chọn.

Khi thay đổi đồng thời Ingress và Egress, S2 bỏ qua hai quan hệ mà toàn ma trận xác nhận khớp. Khi không có thay đổi, S2 trả mã 3 và trạng thái not-run. Khoảng 0,16 giây là thời gian xử lý lệnh, không có quan sát mới để xác nhận chín quan hệ. Không tính tỷ lệ phát hiện cho ca không có sai lệch.

Để tái lập, giải nén từng tệp vào thư mục riêng theo tên ca rồi chạy từ thư mục gốc dự án.

~~~powershell
$env:PYTHONPATH = 'src;.'
foreach ($case in 'namespace-label','combined','unchanged') {
    python -m scripts.replay_synthetic_lab split $case "./$case/trial"
}
~~~

### Tái lập phép đối chiếu RQ1

Đặt 20 ZIP trong archives, dùng tệp thực thi NP-Guard đã ghim mã băm trong npguard-ticket.json và thư mục đầu ra mới. Lệnh đối chiếu lại các đầu vào tĩnh, kiểm tra mã băm gói gốc, dựng lại các phép đo rồi tính chỉ số.

~~~powershell
python -m scripts.score_synthetic_study ./archives ./netpolicy.exe ./cross-check
git diff --no-index --ignore-cr-at-eol docs/experiments/synthetic-study-scores.json ./cross-check/scores.json
python -m unittest discover -s tests -p '*synthetic*.py'
~~~


## Giới hạn khi Pod có thêm nhãn ngoài mẫu Deployment

Phép phân tích tĩnh riêng này không thuộc 20 lần chạy trên cụm. Giả sử Pod của beta có thêm nhãn `injected=yes` từ trước khi thay đổi chính sách. Mẫu Deployment cung cấp cho S2 không chứa nhãn này. Thay đổi duy nhất là thêm một NetworkPolicy cho phép truy cập TCP 8081 đến Pod mang nhãn đó. Các mã quan hệ có hậu tố 81 tương ứng cổng 8081 trong cấu hình triển khai.

Để NP-Guard mô hình hóa cùng nhãn Pod, nhóm bổ sung nhãn vào mẫu beta trong **cả hai** đầu vào trước và sau của công cụ đối chiếu. Trong cả bố trí một và hai namespace, NP-Guard dự đoán cấu hình nền khớp TAM và sau thay đổi có hai quan hệ thừa quyền từ client và guest đến beta. [Kết quả ngoại tuyến](s2-injected-labels.json) cho thấy S2 chỉ đọc mẫu gốc chọn 0/9 quan hệ. Khi truyền danh sách Pod mô phỏng vào hàm chọn, S2 chọn 4/9 quan hệ, bao gồm cả hai quan hệ trên.

Với kế hoạch rỗng, lệnh thăm dò bỏ qua bước đọc Pod và trả về not-run, mã 3. Vì vậy hai sai lệch dự đoán chưa được kiểm tra. Không được coi kế hoạch rỗng là bằng chứng hệ thống an toàn. Nếu chính sách thay đổi mà không chọn được quan hệ nào và chưa xác nhận nhãn thực tế, cần chạy toàn ma trận. Kết quả chạy riêng trên cụm được trình bày bên dưới.

Tái lập từ gốc kho mã bằng phiên bản NP-Guard đã khóa và thư mục đầu ra mới. Các thư mục single-base, single-change, split-base và split-change lưu đầu vào và kết quả đối chiếu.

~~~powershell
python -m scripts.s2_injected_labels ../npguard-compare/deps/bin/netpolicy.exe ./label-check
python -m unittest discover -s tests -p test_s2_injected_labels.py
~~~


### Kiểm tra bổ sung khi kế hoạch rỗng

Khi chạy `netpolguard probe` với `--strategy change-aware --selection-rule relation-endpoints-v1`, thêm `--check-empty-scope` để kiểm tra nhãn Pod ngay cả khi kế hoạch rỗng. Tùy chọn này đọc trạng thái workload trong TAM sau khi kiểm tra giới hạn namespace. Không tạo Pod thăm dò khi kế hoạch rỗng.

- Nếu xuất hiện quan hệ cần đo, xem `liveScope.missing` trong evidence.json. Lệnh trả trạng thái failed, mã 3. Chạy lại toàn ma trận để xác định quyền thực tế.
- Nếu kế hoạch vẫn rỗng, trạng thái là not-run, mã 3. Không tính lần kiểm tra nhãn này là một lần đo kết nối.
- Nếu không đọc được Pod, kiểm tra trường error. Không suy luận quyền truy cập từ lỗi đọc thông tin.

Trường `emptyScopeInventory` lưu thông tin Pod dùng để kiểm tra lại phạm vi. Dữ liệu chỉ phản ánh thời điểm đọc. Chi phí đọc nhãn chưa được tách riêng để so sánh thời gian. Các lần đo cũ giữ nguyên cấu hình mặc định không dùng tùy chọn này.


### Kiểm chứng trên Kubernetes khi chỉ Pod mang nhãn bổ sung

[Đợt chạy 50439178083](https://github.com/hutusnov/KLTN/actions/runs/50439178083) tại phiên bản 891747cc dùng hai cụm kind tạm, mỗi cụm một nút Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi bố trí chạy một lần. Bốn workload client, guest, alpha, beta có một bản sao mỗi workload. Mỗi quan hệ được thử một lần, thời gian chờ TCP một giây. [Tệp kết quả](s2-label-runtime.json) lưu thông số, mã băm hai gói dữ liệu và UID của beta.

Sau khi kiểm tra kết nối mở, nhóm gắn nhãn injected=yes lên Pod beta, giữ nguyên mẫu Deployment. Nhãn đã có khi đo cấu hình nền. Thay đổi được đánh giá là thêm chính sách extra-access cho phép truy cập TCP 8081 đến Pod có nhãn này. UID của beta không đổi từ khi mở kết nối đến sau khôi phục.

| Bố trí | Khớp nền | Thừa quyền theo toàn ma trận | S2 mặc định đã đo | Phạm vi cảnh báo khi đọc Pod | Khớp sau khôi phục |
|---|---:|---:|---:|---:|---:|
| Chung namespace | 9/9 | 2 | 0/9 | 4/9 | 9/9 |
| Tách namespace nguồn và đích | 9/9 | 2 | 0/9 | 4/9 | 9/9 |

Toàn ma trận ghi nhận client và guest đều kết nối được tới beta qua TCP 8081 dù TAM yêu cầu từ chối. S2 mặc định bỏ qua cả hai quan hệ, trả mã 3 vì chưa đo. Kiểm tra nhãn Pod xác định bốn quan hệ cần đo tới beta trên hai cổng 8080 và 8081, rồi dừng với mã 3. Chỉ kết quả toàn ma trận xác nhận hai sai lệch. Trong thử nghiệm này toàn ma trận được chạy trước S2 để làm tham chiếu.

Đây là phản ví dụ cho giả định nhãn trên Deployment luôn đủ để chọn quan hệ. Hai lần chạy cùng một kịch bản được báo cáo riêng với 20 ca ban đầu. Không tính kế hoạch rỗng là tiết kiệm 100% chi phí, không tính cảnh báo phạm vi là phát hiện đúng sai lệch và không suy rộng tần suất bỏ sót từ hai bố trí này.

Sau khi giải nén từng gói, chạy từ thư mục gốc với đường dẫn tương ứng. Lệnh đối chiếu lại OAM, nhãn và UID của Pod, phạm vi kiểm tra, chính sách và kết quả khôi phục.

~~~powershell
python -m scripts.replay_synthetic_lab single injected-label ../label-50439178083-single/trial
python -m scripts.replay_synthetic_lab split injected-label ../label-50439178083-split/trial
~~~


### Có thể dùng lại nhãn đã lưu nếu UID của Pod không đổi không?

Nhóm [lập lại kế hoạch từ 22 gói dữ liệu](s2-inventory-age.jsonl), giữ nguyên TAM và cặp chính sách của từng ca. Hai lần đọc nhãn đều diễn ra trước khi áp chính sách gây lỗi. Kết quả toàn ma trận sau thay đổi chỉ dùng để kiểm tra quan hệ nào nằm ngoài kế hoạch.

| Dữ liệu dùng để chọn | 20 lượt ban đầu, số quan hệ chọn | Hai lượt gắn nhãn, số quan hệ chọn | Sai lệch ngoài kế hoạch ở hai lượt gắn nhãn |
|---|---:|---:|---:|
| Mẫu Deployment | 116/180 | 0/18 | 4/4 |
| Nhãn khi mở kết nối | 116/180 | 0/18 | 4/4 |
| Nhãn khi kiểm tra cấu hình nền | 116/180 | 8/18 | 0/4 |

Ở 20 lượt ban đầu, ba cách chọn cùng tập quan hệ, bao gồm 46 lượt sai lệch. Trong hai lượt bổ sung, UID của từng Pod vẫn giữ nguyên giữa hai lần đọc. Chỉ beta có thêm nhãn injected=yes. Nếu dùng lại nhãn cũ chỉ vì UID không đổi, kế hoạch vẫn rỗng ở cả hai bố trí. Nhãn tại thời điểm kiểm tra cấu hình nền giúp chọn bốn quan hệ mỗi bố trí, gồm cả hai quan hệ thừa quyền.

Đây là phép phát lại ngoại tuyến. Không có thêm lần thăm dò nào. Phạm vi bao phủ đủ trên dữ liệu đã lưu không bảo đảm nhãn sẽ giữ nguyên sau khi kiểm tra cấu hình nền. Vì vậy, khi tái sử dụng thông tin Pod, cần xác nhận lại các nhãn mà chính sách dùng để chọn Pod.

Từ gốc kho mã, đặt 20 tệp ZIP trong [danh sách gốc](synthetic-study-manifest.json) và hai tệp NetPolGuard-label-{single,split}-50439178083-1.zip trong cùng thư mục. Thay đường dẫn đầu vào cho phù hợp.

~~~powershell
python -m scripts.s2_inventory_age ../.. inventory-local.jsonl
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-inventory-age.jsonl inventory-local.jsonl
~~~

## Chạy toàn ma trận sau cảnh báo phạm vi

[Lượt 50447850768](https://github.com/hutusnov/KLTN/actions/runs/50447850768) trên kind, mã nguồn `de5e75a8`, một lần mỗi bố trí. Khi nhãn `injected=yes` chỉ xuất hiện trên Pod beta, S2 lập kế hoạch rỗng. Tùy chọn `--check-empty-scope` phát hiện 4 quan hệ tới beta cần xem lại. Lệnh trả mã 3, chưa thăm dò quan hệ nào. Kịch bản thử nghiệm gọi riêng lệnh toàn ma trận. Bản thân S2 chưa tự chạy lại.

Ở cả hai bố trí, 7/9 quan hệ khớp. Hai nguồn client và guest đều kết nối được tới beta qua TCP/8081 dù yêu cầu từ chối. Pod beta giữ nguyên UID. Trước khi thay đổi và sau khi khôi phục chính sách, cả 9 quan hệ đều khớp.

| Bố trí | Kiểm tra phạm vi (s) | Xác minh cảnh báo (s) | Chạy lại và kiểm tra kết quả (s) | Tổng (s) |
|---|---:|---:|---:|---:|
| Một namespace | 1,287 | 0,005 | 47,556 | 48,847 |
| Hai namespace | 1,400 | 0,005 | 48,484 | 49,889 |

Tổng tính từ lúc gọi lệnh kiểm tra phạm vi đến khi đọc và kiểm tra kết quả toàn ma trận, trước khi khôi phục. Các cột làm tròn độc lập. Thời gian riêng của lệnh toàn ma trận (47,541 và 48,466 giây) đã nằm trong cột chạy lại. Mỗi quan hệ thử một lần, giới hạn chờ 1 giây. Hai quan sát này không đủ để ước lượng chi phí tăng thêm so với chạy toàn ma trận ngay từ đầu. Không gộp vào 20 ca tổng hợp hoặc chuỗi EC2.

Để đối chiếu [số liệu](s2-scope-retry.json), giải nén hai gói của lượt chạy vào thư mục single và split rồi chạy từ gốc kho mã.

```sh
python -m scripts.audit_scope_retry single/trial split/trial replay.json
```

SHA-256 của gói gốc theo thứ tự single, split

- `4e0392ac8bbc34251539fa1e19f2d8908f16e77684c349a663c757c56234b3bd`
- `58b7c5f03e0e6cfa8707731df4419ec45740f34d8dee55a64cf21a9ab3a123e2`

## Đo trực tiếp khi S2 kiểm tra một phần và chưa thấy lỗi

[Lượt 50449484019](https://github.com/hutusnov/KLTN/actions/runs/50449484019), mã nguồn `d3228a06`, dùng ca `overlap` có các chính sách chồng lấp nhưng giữ nguyên quyền kết nối. Cả hai cụm kind dùng Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi bố trí chạy một lần, mỗi quan hệ thử một lần với giới hạn chờ một giây.

S2 kiểm tra hai nguồn client và guest đến alpha ở hai cổng. Cả bốn quan hệ đều khớp. Năm quan hệ còn lại chưa được kiểm tra nên lệnh trả mã 3. Kịch bản thử nghiệm gọi toàn ma trận trên cùng tập Pod và chính sách. Cả chín quan hệ đều khớp, lệnh trả mã 0. Sau khôi phục, chín quan hệ tiếp tục khớp. Hai lượt chạy liên tiếp cần 13 lần thử chính, trong đó bốn quan hệ được kiểm tra hai lần.

| Bố trí | Lệnh S2 (giây) | Lệnh toàn ma trận sau S2 (giây) | Ngoài hai lệnh (giây) | Tổng (giây) |
|---|---:|---:|---:|---:|
| Một namespace | 29,292 | 43,123 | 0,019 | 72,434 |
| Hai namespace | 33,993 | 49,141 | 0,022 | 83,155 |

Tổng được đo từ lúc bắt đầu bước S2 tới lúc xác minh kết quả toàn ma trận. Phần ngoài hai lệnh gồm chuẩn bị lệnh, ghi và đọc lại bằng chứng, kiểm tra điều kiện chạy tiếp và đối chiếu kết quả. Các cột làm tròn độc lập. Không tính dựng cụm, kiểm tra ban đầu hay khôi phục. Không có lượt toàn ma trận độc lập trên cùng cụm để ước tính mức tăng so với chạy riêng. Hai quan sát xác nhận được đường đi từ mã 3 đến mã 0 trong kịch bản này. Không dùng chúng để suy ra thời gian trên EC2 hay tần suất cần chạy lại trong thực tế.

Để tái lập [số liệu](s2-overlap-retry.json), giải nén các gói bằng chứng vào hai thư mục rồi chạy từ gốc kho mã.

```sh
python -m scripts.audit_overlap_retry single/trial split/trial replay.json
```

SHA-256 của các gói gốc

- single `de09d4c23ebfa43b60e841ba38a2bcfdd7f0a3d1393df40813222c40f9991b5d`
- split `a9b939cf919aa5c4cd4e2bbe2ece050e123ada55177bdbf9eb9969c556ba4d6b`

## Xác nhận tự động bằng một lệnh CLI

Từ phiên bản `55f6a542`, lệnh `probe` hỗ trợ tùy chọn `--confirm-partial`. Chỉ dùng cùng `--strategy change-aware --selection-rule relation-endpoints-v1` và danh sách `--allowed-namespaces` tường minh. Nếu bỏ tùy chọn này, cách chạy và cấu trúc đầu ra cũ giữ nguyên.

Khi S2 hoàn thành một phần TAM, mọi quan hệ đã thử đều khớp, tập Pod ổn định và đã dọn Pod thăm dò, công cụ có thể chạy toàn ma trận đúng một lần. Lượt sau chỉ được dùng phần hạn mức còn lại. Nếu không đủ, công cụ không cấp thêm hạn mức. Không kích hoạt khi S2 đã phát hiện lỗi, không có phép đo, cảnh báo phạm vi nhãn Pod hoặc gặp sự cố thực thi. Khi Pod gốc, chính sách hoặc đối chứng khác giữa hai lượt, kết quả khớp của lượt sau không đủ để trả mã 0.

Khi ghép hai lượt, phiên bản hiện tại còn đối chiếu nút, UID của Pod Cilium, mã điểm cuối và danh tính mạng của từng Pod ứng dụng và Pod đối chứng. Mỗi lượt phải có đủ bằng chứng ổn định trước và sau khi đo. Pod thăm dò được tạo lại nên không so sánh mã điểm cuối của chúng giữa hai lượt. Nếu thiếu bằng chứng hoặc danh tính thay đổi, `decision.json` ghi `sameContext=false`, `confirmed=false`. Kết quả toàn ma trận khớp khi đó chỉ cho mã 3. Nếu toàn ma trận phát hiện sai lệch, mã 1 vẫn chặn thay đổi nhưng không được tính là một cặp đã xác nhận.

Kiểm tra lại trên dữ liệu lưu từ các lượt [50450321116](https://github.com/hutusnov/KLTN/actions/runs/50450321116), [50451078905](https://github.com/hutusnov/KLTN/actions/runs/50451078905) và [50451769911](https://github.com/hutusnov/KLTN/actions/runs/50451769911), mỗi lượt có hai bố trí, cả sáu cặp đều giữ nguyên danh tính. Đây là phép đối chiếu ngoại tuyến. Kiểm thử mô phỏng việc đổi danh tính giữa hai lượt nằm trong [test_confirmation.py](../../tests/test_confirmation.py).

Đọc mã thoát của tiến trình và `decision.json` ở thư mục đầu ra. Tệp này chỉ đến báo cáo được dùng để quyết định. Xem `selected/` để kiểm tra S2 và `full/` nếu đã chạy xác nhận. Không dùng riêng mã của báo cáo con để quyết định CI. Lỗi đầu vào hoặc ghi tệp có thể trả mã 2 trước khi tạo quyết định.

[Lượt 50450321116](https://github.com/hutusnov/KLTN/actions/runs/50450321116) chạy ca đối chứng overlap trên hai cụm kind riêng. Mỗi bố trí đo một lần với Kubernetes 1.33.0, Cilium 1.18.3, một lần thử mỗi quan hệ, giới hạn chờ một giây.

| Bố trí | S2 (giây) | Xác nhận (giây) | Toàn tiến trình CLI (giây) |
|---|---:|---:|---:|
| Một namespace | 32,845 | 49,152 | 82,182 |
| Hai namespace | 36,447 | 54,192 | 90,877 |

Cả hai lượt đều đi từ 4/9 quan hệ khớp (mã 3) tới 9/9 khớp (mã 0). Hạn mức lượt sau còn 97 Pod, 9.996 lần thử chính và 59.976 lần thử kể cả đối chứng. Đây là giới hạn cho phép, không phải mức tiêu thụ. Mỗi bố trí thực hiện 13 lần thử chính. Thời gian toàn tiến trình gồm khởi động, lập kế hoạch và ghi kết quả, chưa gồm dựng cụm, kiểm tra nền và khôi phục. Các số liệu này tách riêng với thí nghiệm hai lệnh và phép ước tính EC2. Chưa đo trường hợp CLI tự xác nhận rồi phát hiện sai lệch trên cụm.

Giải nén hai gói vào single và split. Đối chiếu [kết quả](s2-cli-confirmation.json) bằng lệnh sau.

```sh
python -m scripts.audit_cli_confirmation single/trial split/trial replay.json
```

SHA-256 của các gói gốc

- single `2fe39cbae5981b3f9c97f1aea13b69acf5dab51649449d08ff8311235017fecc`
- split `68d945ab24592d60dfd583d7fb57cc46c80fc0b3cd7558c0e0f308652d5c9d23`

## Khi hồ sơ thay đổi thiếu một chính sách đã sửa

[Lượt 50451078905](https://github.com/hutusnov/KLTN/actions/runs/50451078905) dùng mã nguồn `bad75edc` trên kind, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi bố trí chạy một lần với một lần thử cho mỗi quan hệ, thời hạn một giây. Chính sách cơ sở cho phép client kết nối tới beta qua TCP 8080 và từ chối TCP 8081. Hồ sơ đưa cho bộ lập kế hoạch chỉ ghi thay đổi ở alpha như ca đối chứng overlap. Khi triển khai, nhóm đổi thêm cổng được phép ở beta từ 8080 sang 8081. Hai lượt thăm dò dùng cùng Pod và cùng chính sách thực tế.

| Bố trí | S2 với hồ sơ thiếu | Toàn ma trận tự động | Mã cuối | Thời gian tiến trình |
|---|---|---|---:|---:|
| Một namespace | 4 khớp, 5 chưa thử | 7 khớp, 1 thiếu quyền, 1 thừa quyền | 1 | 89,986 giây |
| Hai namespace | 4 khớp, 5 chưa thử | 7 khớp, 1 thiếu quyền, 1 thừa quyền | 1 | 73,326 giây |

S2 chỉ thử tới alpha và trả mã 3. Nhờ `--confirm-partial`, toàn ma trận phát hiện client mất quyền tới beta qua TCP 8080 và thừa quyền qua TCP 8081. CLI trả mã 1 đúng như kỳ vọng nên bài kiểm thử trên GitHub Actions thành công. Cả hai cụm đều khớp 9/9 quan hệ trước thay đổi và sau khôi phục. Thời gian trên chưa tính dựng cụm, kiểm tra cơ sở và khôi phục.

NP-Guard dự đoán không có sai lệch theo hồ sơ khai báo và dự đoán đúng hai sai lệch theo cấu hình đã áp dụng. Khi lập kế hoạch ngoại tuyến với cấu hình đầy đủ, S2 chọn 8/9 quan hệ, gồm cả hai quan hệ trên. Lượt này chỉ lập kế hoạch cho nhánh 8 quan hệ. Phép đo ghép cặp bên dưới kiểm tra trực tiếp nhánh đó. Ca thử chỉ ra rủi ro khi hồ sơ đầu vào thiếu thay đổi. Không dùng ca này để ước lượng tỷ lệ bỏ sót với đầu vào đầy đủ hoặc gộp với 108 cặp EC2.

### Kiểm tra lại bằng chứng

Giải nén hai gói vào single và split. So sánh [kết quả thực thi](s2-unreported.json) với [phân tích tĩnh](npguard-unreported.json). Dùng đúng tệp thực thi NP-Guard có mã SHA-256 ghi trong kết quả.

```sh
python -m scripts.audit_cli_confirmation single/trial split/trial replay.json --unreported
python -m scripts.check_unreported path/to/netpolicy.exe new-output
```

SHA-256 của các gói gốc

- single `871a1f7cbf4b2fb4a1ee77764a14ea741709b3fe23358f3ffa1119964f6f7f25`
- split `a4eeb507bcbc9f3bf422e280aa9cc2073542b7b7256d04e8c93800c019f64c67`

## So sánh hai hồ sơ trên cùng cấu hình thực tế

[Lượt 50451769911](https://github.com/hutusnov/KLTN/actions/runs/50451769911), mã nguồn `4f1bd43e`. Mỗi bố trí dùng một cụm kind một nút, Kubernetes 1.33.0 và Cilium 1.18.3. Nhóm triển khai thay đổi ở alpha và đổi cổng được phép ở beta từ TCP 8080 sang 8081. Sau đó nhóm chạy hai lệnh trên cùng cụm, giữ nguyên TAM, Pod, chính sách, cấu hình đối chứng và tùy chọn `--confirm-partial`. Hai lệnh chỉ khác tệp `--after` và thư mục đầu ra. Mỗi quan hệ được thử một lần trong mỗi lượt thăm dò, giới hạn chờ một giây.

| Bố trí | Hồ sơ chạy trước | Thời gian với hồ sơ đủ | Thời gian với hồ sơ thiếu |
|---|---|---:|---:|
| Một namespace | Đủ | 47,07 giây | 84,25 giây |
| Hai namespace | Thiếu | 46,16 giây | 83,11 giây |

- Với hồ sơ đầy đủ, S2 thử 8/9 quan hệ. Sáu quan hệ khớp, client thiếu quyền đến beta qua TCP 8080 và thừa quyền qua TCP 8081. Công cụ trả mã 1 ngay, không chạy thêm. Quan hệ thứ chín chưa được S2 kiểm tra.
- Với hồ sơ thiếu thay đổi ở beta, cả bốn quan hệ đến alpha đều khớp. Mã 3 kích hoạt kiểm tra cả chín quan hệ, phát hiện đúng hai sai lệch trên và trả mã 1. Tổng cộng có 13 lần thử chính, trong đó bốn quan hệ được thử hai lần.

Trước thay đổi và sau khôi phục, cả chín quan hệ đều khớp. Các thời gian trên tính cho tiến trình CLI, không gồm tạo cụm, kiểm tra cơ sở và khôi phục. Mỗi bố trí chỉ có một cặp, chưa thể suy ra mức tiết kiệm thời gian điển hình. Hai nhánh cùng từ chối thay đổi nhưng khác phạm vi bằng chứng. Kết quả không bảo đảm S2 phát hiện mọi lỗi khi hồ sơ đầy đủ.

### Tái lập phép so sánh

Chọn kịch bản `paired` trong quy trình `Full matrix confirmation on kind`. Để kiểm tra lại [số liệu đã lưu](s2-input-pair.json), giải nén hai gói gốc vào single và split, sau đó chạy từ gốc kho mã.

```sh
python -m scripts.audit_input_pair single/trial split/trial replay.json
```

SHA-256 của hai gói gốc

- single `af70ca22597b7539bc26fdfed0d9e6ecec889d832759d8e1ae8e2f119531bb15`
- split `32758d5586f0455bbec9b546274bea2aeab46a1545aad458af78f742ec723390`

### Có cảnh báo nhưng còn bỏ sót quan hệ nào?

Ở ca `combined`, chính sách chiều vào của beta được mở rộng đồng thời với việc giới hạn chiều ra của client. Toàn ma trận đã ghi nhận ba quan hệ thiếu quyền và hai quan hệ thừa quyền trong mỗi bố trí. Kết quả trùng với [dự đoán của NP-Guard](npguard-synthetic.json).

Giữ nguyên [kết quả quan sát](synthetic-study-results.json), nhóm thay đổi thông tin cung cấp cho bộ lập kế hoạch rồi lấy giao của tập được chọn với năm quan hệ sai lệch. Cả hai bố trí một và nhiều không gian tên cho kết quả giống nhau. Bảng trình bày từng bố trí, không cộng hai lần.

| Thay đổi được khai báo | Quan hệ được chọn | Sai lệch nằm trong tập chọn | Sai lệch ngoài tập chọn |
|---|---:|---:|---|
| Cả hai | 7/9 | 5/5 | Không có |
| Chỉ chiều vào | 4/9 | 3/5 | Thiếu quyền ở client-alpha-80 và other |
| Chỉ chiều ra | 5/9 | 3/5 | Thừa quyền ở guest-beta-80 và guest-beta-81 |
| Giữ nguyên hồ sơ cũ | 0/9 | 0/5 | Cả năm |

Với thông tin chỉ một chiều, nếu các quan sát giữ nguyên thì S2 có đủ bằng chứng để từ chối thay đổi nhưng chỉ phát hiện 60% quan hệ sai lệch. Ví dụ, nếu chỉ biết thay đổi chiều ra, người sửa có thể thấy ba kết nối bị chặn mà chưa biết guest được phép truy cập beta trên cả hai cổng. Khi cần lập danh sách lỗi để sửa, nên kiểm tra toàn ma trận nếu hồ sơ có thể thiếu thay đổi. Tập chọn rỗng không đủ để kết luận đạt.

Tại thời điểm phát lại, chỉ dòng đầu có lần đo S2 thực tế cho ca này. Ba dòng còn lại là phân tích ngoại tuyến, không phát sinh lượt đo mới, không dùng để tính thời gian hay gộp vào 18 ca EC2. Chạy `python -m scripts.replay_partial_inputs` để tái lập [danh sách theo từng quan hệ](s2-partial-inputs.json).

### Kiểm chứng trên cụm khi hồ sơ thiếu một chiều thay đổi

[Lần chạy 50493697089](https://github.com/hutusnov/KLTN/actions/runs/50493697089) tại `1395d9a0` dùng hai cụm kind một nút, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi bố trí chạy một lần. Nhóm áp cả hai thay đổi rồi giữ nguyên chính sách và danh tính điểm cuối trong bốn lượt so sánh. Chỉ hồ sơ cung cấp cho bộ lập kế hoạch khác nhau. Bố trí tách không gian tên chạy bốn lượt theo thứ tự ngược lại.

| Phương án trên mỗi cụm | Lần thử chính | Thiếu quyền | Thừa quyền | Mã thoát |
|---|---:|---:|---:|---:|
| Toàn ma trận | 9 | 3 | 2 | 1 |
| S2 đủ hồ sơ | 7 | 3 | 2 | 1 |
| S2 chỉ biết chiều vào | 4 | 1 | 2 | 1 |
| S2 chỉ biết chiều ra | 5 | 3 | 0 | 1 |

Cả hai bố trí đều cho kết quả như bảng. Các quan hệ bị bỏ sót trùng với dự đoán ngoại tuyến. Mã 1 cho biết đã phát hiện sai lệch, không cho biết đã tìm đủ lỗi. Chỉ khai báo chiều ra khiến cả hai kết nối thừa quyền bị bỏ sót dù CI đã từ chối thay đổi. Mức 3/5 chỉ áp dụng cho ca này. Hồ sơ không thay đổi vẫn chỉ được phân tích ngoại tuyến.

Mỗi cụm có thêm ba lượt kiểm tra khi mở kết nối, khi áp chính sách nền và sau khôi phục. Mỗi lượt đều khớp 9/9 với ma trận tương ứng, mã 0. Tổng cộng 104 lần thử chính trên hai cụm, mỗi quan hệ thử một lần, thời hạn một giây. Cả hai cụm đã được xóa. Số liệu được tách riêng khỏi các lượt EC2.

Chọn `partial` trong quy trình `Full matrix confirmation on kind`. [Bản tổng hợp](s2-partial-runtime.json) lưu SHA-256 hai gói, cấu hình, thứ tự và kết quả từng lượt. Sau khi giải nén vào single và split, chạy từ gốc kho mã với `src` trong PYTHONPATH để dựng lại OAM từ bằng chứng và đối chiếu.

```python
from scripts.run_partial_inputs import DOCS, Path, audit, read
for layout, expected in read(DOCS / "s2-partial-runtime.json").items():
    root = Path(layout) / "trial"
    assert audit(root, layout) == read(root / "verified.json") == {
        k: v for k, v in expected.items() if k != "sha256"
    }
```

## S2 có phụ thuộc vào tên trong bộ 18 ca EC2 không?

Nhóm kiểm tra lại [18 ca ở hai quy mô](s2-rename.json) bằng cách đổi đồng thời tên ứng dụng trong TAM, không gian tên, tên Deployment và NetworkPolicy, mã đơn vị triển khai, mã quan hệ, khóa và giá trị nhãn. Mỗi định danh được ánh xạ nhất quán theo loại và giá trị ban đầu. Nhóm đảo thứ tự tài nguyên, đơn vị triển khai và quan hệ. Cổng, giao thức, kỳ vọng kết nối và số bản sao giữ nguyên.

Với mỗi ca, nhóm lấy thông tin định danh, bộ chọn, nhãn mẫu Pod và số bản sao từ Deployment cùng đặc tả NetworkPolicy. Nhóm so sánh kết quả chọn trên phần dữ liệu này với kế hoạch từ bộ đầu vào đầy đủ, sau đó đổi tên và quy đổi kết quả về mã ban đầu. Mô hình tĩnh kiểm tra lại khả năng kết nối trước và sau đột biến trên cả hai cách đặt tên.

| Mỗi quy mô | Số ca | Số quan hệ S2 chọn mỗi ca ở ứng dụng thay đổi | Số quan hệ đổi quyền theo mô hình mỗi ca |
|---|---:|---:|---:|
| Có sai lệch | 16 | 2 | 1 |
| Đối chứng tương đương | 2 | 2 | 0 |

Cả 18 ca đều giữ nguyên tập quan hệ được chọn và kết quả mô hình ở cả hai quy mô. Ứng dụng còn lại không có quan hệ được chọn. Ví dụ, khi xóa quy tắc của TeaStore, S2 vẫn chọn r010 và r015 sau quy đổi. Mô hình chỉ dự đoán thay đổi ở r010.

Đây là kiểm tra ngoại tuyến về sự phụ thuộc vào tên và thứ tự dữ liệu. Hai quy mô dùng lại cùng 18 ca. Không cộng thêm lượt đo EC2. Phép thử chưa đánh giá ứng dụng có cấu trúc mới, Service, bộ chọn không gian tên hay biểu thức chọn nhãn. Mô hình tĩnh không thay thế OAM hoặc nhãn độc lập.

Để tái lập từ gốc kho, dùng tên tệp đầu ra mới.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.s2_rename rename-check.json
python -m unittest discover -s tests -p test_s2_rename.py
```

## Xác nhận khi danh tính Cilium ổn định

[Lượt 50677535993](https://github.com/hutusnov/KLTN/actions/runs/50677535993) tại fb7c43e1 chạy bốn cụm kind tạm, mỗi cụm một nút, Kubernetes 1.33.0, Cilium 1.18.3. Hai bố trí dùng một hoặc hai không gian tên. Mỗi lần thử TCP có thời hạn một giây, không lặp. Thời gian chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi hai giây. Mỗi Pod thăm dò có giới hạn CPU 1000m.

| Kịch bản | Không gian tên | S2 (giây) | Toàn ma trận (giây) | Cả lệnh (giây) | Mã cuối |
|---|---:|---:|---:|---:|---:|
| Khớp kỳ vọng | 1 | 33,84 | 49,15 | 83,18 | 0 |
| Khớp kỳ vọng | 2 | 29,09 | 42,11 | 71,33 | 0 |
| Thiếu thay đổi trong tệp khai báo | 1 | 31,98 | 47,14 | 79,28 | 1 |
| Thiếu thay đổi trong tệp khai báo | 2 | 35,55 | 53,16 | 88,92 | 1 |

Trong cả bốn lượt, S2 đo bốn quan hệ đều khớp, còn năm quan hệ chưa đo nên trả mã 3. Toàn ma trận đo cả chín quan hệ trong hạn mức còn lại. Hai lượt thiếu khai báo có cảnh báo về chính sách và phát hiện client thiếu quyền tới beta qua TCP 8080, thừa quyền qua TCP 8081. Mã 1 là kết quả mong đợi trong hai lượt này. Các bước mở, kiểm tra nền và khôi phục đều khớp 9/9. Thời gian cả lệnh gồm hai lượt và chi phí điều phối, chưa tính dựng cụm, triển khai hay khôi phục. Mỗi tổ hợp chỉ đo một lần.

Danh tính Cilium của các Pod ứng dụng và đối chứng ổn định giữa hai lượt trên cả bốn cụm. Khi phát lại ngoại tuyến, nhóm thay một danh tính trong bản sao bằng chứng của lượt toàn ma trận, giữ nguyên giá trị đã thay ở đầu và cuối lượt đó. Hàm so sánh từ chối ghép trong cả tám phép thử, gồm bốn lần đổi danh tính Pod ứng dụng và bốn lần đổi Pod đối chứng. Chưa thực hiện thay đổi danh tính trực tiếp trên cụm.

Giải nén NetPolGuard-Confirmation-50677535993.zip vào thư mục raw, giữ nguyên bốn ZIP con. SHA-256 của gói là `9f43ae6f5e833a9867f5906e91d8bb06b281f7a8b1af080a4c792afe57c75700`. Với PYTHONPATH gồm src và thư mục gốc, chạy `python -m scripts.replay_confirmation_kind raw checked-new.json` rồi đối chiếu với [kết quả và mã băm từng gói](confirmation-kind.json).

### Kiểm tra sự phụ thuộc vào số cổng

Phép thử trước giữ nguyên cổng dịch vụ. Để kiểm tra liệu S2 có phụ thuộc vào các số cổng quen thuộc của ứng dụng mẫu, nhóm dịch mỗi cổng số p thành 1 + ((p − 1 + 32.768) mod 65.535) trong TAM và trong cả hai phiên bản NetworkPolicy. Ánh xạ một đối một này giữ nguyên việc hai số cổng bằng nhau hay khác nhau. Ví dụ, TCP 8080 thành TCP 40848. Giao thức được giữ nguyên, kể cả ca đổi nhầm TCP sang UDP.

Với mỗi ca và quy mô, nhóm so sánh bốn cấu hình gồm bản gốc, chỉ đổi tên, chỉ đổi cổng và đổi cả hai. Sau khi quy mã quan hệ về mã gốc, tập quan hệ được chọn và kết quả mô hình hóa trước và sau thay đổi phải bằng bản gốc trên cả hai ứng dụng. Chương trình từ chối kết quả nếu phải chuyển sang toàn ma trận.

[Kết quả ngoại tuyến](s2-port-transfer.json) khớp ở cả 18 ca tại hai quy mô. Mỗi quy mô giữ nguyên 16 trường hợp thay đổi quyền và hai đối chứng. Đây vẫn là cùng 18 ca. Phép thử kiểm tra tính nhất quán của bộ lập kế hoạch trên cấu trúc cũ, chưa xác minh ứng dụng thật lắng nghe cổng mới. Cổng có tên và dải cổng nằm ngoài phép thử này.

~~~powershell
python -m scripts.s2_rename ports-local.json --ports
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-port-transfer.json ports-local.json
python -m unittest discover -s tests -p test_s2_rename.py
~~~

## Kiểm tra phụ thuộc vào tên trong hai ca Ledger

Kịch bản phát lại ban đầu ghép tên đích với hậu tố `-access` để lấy chính sách lỗi. Quy ước này chỉ có trong khâu chuẩn bị đầu vào của thí nghiệm Ledger. Để bỏ giả định đó, kịch bản hiện so sánh phần spec của các NetworkPolicy theo cặp namespace và tên. Kịch bản chỉ chấp nhận đúng một chính sách đã sửa có bộ chọn khớp chính xác với đích. Trường hợp thêm, xóa, trùng, thay đổi nhiều chính sách hoặc không có thay đổi đều bị từ chối. Cách xác định này cần hai phiên bản khai báo và chưa giải quyết bài toán tìm nguyên nhân sai lệch trong trường hợp tổng quát.

Trên hai ca của [phiên 51613838538](ledger-51613838538.md), nhóm đổi đồng thời tên tài nguyên, namespace, mã quan hệ, nhãn và cổng rồi đảo thứ tự khai báo trong dữ liệu phân tích. Sau khi quy đổi mã, S2 vẫn chọn đúng sáu trong 12 quan hệ ban đầu ở mỗi ca, gồm quan hệ bị ảnh hưởng. Cả hai ca đều tìm lại đúng chính sách tương ứng. Đây là kiểm tra ngoại tuyến trên cùng cấu trúc. Phiên GitHub chỉ chạy toàn ma trận, vì vậy không dùng hai ca này để tính thời gian hoặc độ bao phủ thực đo của S2.

Khi phát lại dữ liệu gốc bằng kịch bản đã sửa, cả mười tệp của hai ca (TAM, OAM, chính sách, yêu cầu cho mô hình và bảng tổng hợp mỗi ca) trùng từng byte với gói đã lưu. Bảng tổng hợp phân tích tĩnh bản vá cũng không đổi. Dùng lệnh sau tại gốc kho mã để kiểm tra phép đổi tên và các trường hợp phải từ chối.

~~~powershell
$env:PYTHONPATH = "src;."
python -m unittest discover -s tests -p test_replay_ledger.py
~~~
