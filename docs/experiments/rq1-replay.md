# RQ1 – Đối chiếu theo dạng thay đổi

> Cập nhật 24/12/2026. Đã xác nhận nhãn cho 18 ca EC2 theo [phương pháp điều chỉnh](../../research-design/rq1-reference.md). Các nhận định sơ bộ bên dưới phản ánh thời điểm đo. Kết quả tính lại không đổi.


Ngày 16/12/2026, chạy lại hàm compare của NetPolGuard tại 255c1986 trên 360 OAM toàn ma trận đã lưu trong [180 cặp EC2](ec2-180/README.md). Không thực hiện kết nối mới. Đây là cùng bộ số liệu với kết quả EC2. Bộ thí điểm Hubble 23 ca được [phân tích riêng](s3-replay.md) vì đối chứng lắng nghe cục bộ chưa thay thế được đối chứng mạng độc lập.

## Phạm vi của phiếu rà soát

Mỗi người đọc 9 × 21 quan hệ của TeaStore và 9 × 27 quan hệ của Online Boutique, tổng cộng 432 ô. Hai người đọc cùng bộ ô. Với mỗi ca, phép đo toàn ma trận còn kiểm tra ứng dụng bên cạnh. Như vậy 864 tổ hợp ca và quan hệ gồm hai nhóm bằng nhau. Mỗi tổ hợp được đo năm lần ở mỗi quy mô, tổng cộng 8.640 lượt.

| Phạm vi | Lượt đo | Phát hiện đúng theo nhãn sơ bộ | Báo nhầm trên lượt dự kiến khớp | Bỏ sót |
|---|---:|---:|---:|---:|
| Ứng dụng bị sửa chính sách | 4.320 | 40 thừa quyền, 120 thiếu quyền | 0/4.160 | 0/160 |
| Ứng dụng còn lại | 4.320 | Không có sai lệch dự kiến | 0/4.320 | Không xác định |

Khi trình bày RQ1 theo phạm vi phiếu, dùng mẫu số 4.160 cho tỷ lệ báo nhầm. Với ứng dụng còn lại, kỳ vọng khớp là giả định đối chứng. Không tính độ bao phủ cho nhóm này vì không có ca dương tính. 160 lượt phát hiện tương ứng 16 tổ hợp được đo lặp lại. Xem trường `metricsByApplicationRole` trong [kết quả tính lại](rq1-replay.json). Các số liệu vẫn dùng nhãn sơ bộ.

## Đơn vị và cách đọc

Mỗi dạng có hai ca, mỗi ứng dụng một ca. Mỗi ca chạy ở hai quy mô, mỗi quy mô năm lượt. Mỗi lượt kiểm tra 21 quan hệ TeaStore và 27 quan hệ Online Boutique. Do đó mỗi dòng gồm 20 × 48 = 960 lượt quan hệ. Nhãn tham chiếu của ứng dụng bị thay đổi lấy từ cases.json trong gói đầu vào. Với ứng dụng còn lại, kỳ vọng là không có sai lệch. Nhãn vẫn sơ bộ, chưa qua hai lượt rà soát độc lập.

| Mã | Thay đổi | Thừa quyền | Thiếu quyền | Khớp |
|---|---|---:|---:|---:|
| equivalent-peer | Thay đổi nguồn tương đương trên TAM | 0 | 0 | 960 |
| extra-open-rule | Thêm quy tắc mở rộng quyền | 20 | 0 | 940 |
| extra-peer | Thêm nguồn ngoài ứng dụng | 20 | 0 | 940 |
| missing-app-policy | Xóa chính sách ứng dụng tại đích | 0 | 20 | 940 |
| missing-rule | Xóa quy tắc cho phép | 0 | 20 | 940 |
| peer-mismatch | Bộ chọn nguồn không khớp | 0 | 20 | 940 |
| port-mismatch | Sai cổng | 0 | 20 | 940 |
| protocol-mismatch | Đổi quy tắc sang UDP, vẫn đo TCP | 0 | 20 | 940 |
| target-mismatch | Bộ chọn đích không khớp | 0 | 20 | 940 |
| Tổng | 18 ca, 180 lượt | 40 | 120 | 8.480 |

Hai cấu hình đều giữ chính sách npg-witness-access chọn các Pod ứng dụng. Khi xóa chính sách riêng tại đích, nguồn hợp lệ mất quy tắc cấp quyền và đích vẫn chịu chính sách hỗ trợ. Kết quả thiếu quyền của ca này phụ thuộc vào tập chính sách còn lại. Ca đổi giao thức chỉ đánh giá mất kết nối TCP.

## Chỉ số và giới hạn

Trong [kết quả từng dạng](rq1-replay.json), lớp dương là có sai lệch. Phân loại sai chiều được đếm riêng. Tổng hợp có 160 dương tính đúng, 8.480 âm tính đúng, không có dương tính giả, âm tính giả hoặc sai chiều so với nhãn sơ bộ. Precision, Recall và F1 đều bằng 1 trên tám nhóm có sai lệch. Nhóm equivalent-peer có tỷ lệ dương tính giả bằng 0/960, ba chỉ số còn lại không xác định. Chỉ bốn quan hệ khác nhau từng có sai lệch. Lặp cùng ca không làm tăng số dạng lỗi độc lập. Chưa thể suy rộng sang ứng dụng hoặc chính sách khác.

## Có báo nhầm ở chính đích đang thay đổi không?

Trong 8.480 lượt quan hệ được gán nhãn khớp, chỉ 200 lượt cùng đích với chính sách bị sửa (2,36%). Nhóm phát lại 360 OAM toàn ma trận và chia theo bộ chọn đích của chính sách **trước thay đổi**. Cách này giữ được đích ban đầu khi chính sách bị xóa hoặc bộ chọn bị sửa sai. Việc chia nhóm dùng không gian tên và nhãn trong TAM, độc lập với kết quả quan sát và kế hoạch S2.

| Phạm vi | Lượt quan hệ | Phát hiện đúng sai lệch | Báo nhầm / lượt dự kiến khớp |
|---|---:|---:|---:|
| Cùng đích theo chính sách nền | 360 | 160 | 0/200 |
| Đích khác trong cùng ứng dụng | 3.960 | 0 | 0/3.960 |
| Ứng dụng còn lại | 4.320 | 0 | 0/4.320 |

Mỗi lượt kiểm thử có hai quan hệ tới đích đang xét. Trong 160 lượt có lỗi, một quan hệ sai và một quan hệ khớp. Trong 20 lượt đối chứng, cả hai đều khớp. Vì vậy mẫu số tại cùng đích là 160 + 20 × 2 = 200. Trong nhóm này, hệ thống phát hiện đúng chiều 40 lượt thừa quyền và 120 lượt thiếu quyền. Hai nhóm còn lại không có sai lệch theo nhãn sơ bộ nên không tính được độ bao phủ phát hiện lỗi cho hai nhóm đó.

Kết quả chỉ xét hai đích teastore-auth và adservice với các lần đo lặp. Chưa thể suy ra tỷ lệ báo nhầm trên đích mới. [Số liệu theo đích](rq1-destination.json) dùng lại đúng 180 lượt EC2. Tái lập bằng `python -m scripts.replay_rq1_ec2 ../reconcile-main/results destination-new.json --by-destination`.

## Nếu mỗi lượt kiểm thử chỉ đưa ra một quyết định thì sao?

Một lượt được tính là có cảnh báo nếu có ít nhất một quan hệ thừa hoặc thiếu quyền trong 48 quan hệ của hai ứng dụng. Để kiểm tra cảnh báo có chỉ đúng lỗi hay không, nhóm còn so sánh nhãn của từng quan hệ với nhãn tham chiếu sơ bộ. Báo nhầm đích hoặc nhầm chiều vẫn có thể phát hiện được sự tồn tại của lỗi nhưng không đạt phép so sánh chi tiết này.

[Kết quả theo ca](rq1-cases.json) được tính lại từ 360 OAM toàn ma trận của S1. Cả 16 ca có lỗi đều phát hiện đúng trong 10 lượt mỗi ca. Hai ca equivalent-peer không phát sinh cảnh báo trong 10 lượt mỗi ca. Tất cả 180 lượt đều khớp đủ 48 nhãn, kể cả ứng dụng không thay đổi. Đây là kết quả phát lại dữ liệu, chưa bao gồm lỗi vận hành của quy trình CI.

Tỷ lệ cảnh báo giả theo lượt là 0/20, còn theo quan hệ là 0/8.480. Mẫu số thứ hai bao gồm cả các quan hệ vốn không bị ảnh hưởng trong lượt có lỗi. Hai ca đối chứng cùng thuộc một dạng thay đổi trên hai ứng dụng nên chưa đủ để ước lượng tỷ lệ cảnh báo giả trên các thay đổi hợp lệ khác.

Chạy lại bằng `python -m scripts.replay_rq1_ec2 ../reconcile-main/results rq1-cases-local.json --cases-only`.

## 18 ca phản ánh bao nhiêu kết quả khác nhau?

Nhóm đối chiếu lại vòng đầu của S2 ở từng quy mô, tách khỏi 180 cặp S1. [Bảng phân nhóm](rq1-effects.json) cho cùng kết quả ở quy mô nhỏ và vừa. Mỗi ca được tính một lần trong từng quy mô.

| Tiêu chí so sánh | Số nhóm trên 18 ca | Cách xác định |
|---|---:|---|
| Cấu hình sau thay đổi | 18 | So sánh nội dung danh sách tài nguyên đã đọc từ YAML |
| Bảng kết nối dự đoán | 11 | So sánh toàn bộ cặp nguồn, đích và chuỗi kết nối do NP-Guard 1.4.4 xuất, bỏ qua thứ tự các dòng |
| Sai lệch quan sát trên TAM | 5 | So sánh tập mã quan hệ kèm chiều sai lệch từ thăm dò toàn ma trận trên 47 quan hệ đối chiếu được |

Hai ca đối chứng cùng không có sai lệch. Trên mỗi ứng dụng, sáu thay đổi cùng làm thiếu quyền ở một quan hệ và hai thay đổi cùng làm thừa quyền ở một quan hệ khác. Như vậy có bốn kiểu cảnh báo và một kiểu không cảnh báo. Quan hệ tự kết nối r008 của TeaStore được loại theo [phạm vi của phép đối chiếu](npguard-comparison.md).

Ví dụ, thêm một nguồn và mở rộng cả quy tắc tạo ra hai bảng kết nối dự đoán khác nhau nhưng cho cùng cảnh báo trong TAM của từng ứng dụng. Ngược lại, xóa chính sách, xóa quy tắc, sai bộ chọn nguồn và sai bộ chọn đích cho cùng bảng kết nối dự đoán trong từng ứng dụng. Vì vậy, cùng một cảnh báo chưa đủ để suy ra nguyên nhân hay chọn bản vá. Con số 11 chỉ mô tả đầu ra của công cụ trên cấu hình đã xét. Không suy ra các chính sách tương đương trên mọi cụm và không coi 18 ca là 18 tác động độc lập.

Để tái lập, giải nén NetPolGuard-NPGuard-static-1712.zip vào small và NetPolGuard-NPGuard-medium-R1-1812.zip vào medium. Lệnh dưới đây kiểm tra mã băm các tệp, đối chiếu cấu hình với kế hoạch và tính lại sai lệch dự đoán từ bảng kết nối đã lưu.

~~~sh
python -m scripts.rq1_effects small medium effects-new.json
~~~

## Độ ổn định qua hai quy mô

Ngày 17/12/2026, nhóm đối chiếu lại từng tổ hợp gồm ứng dụng bị sửa, mã ca, ứng dụng được đo và mã quan hệ. Mỗi tổ hợp phải có đủ năm lượt ở quy mô nhỏ và năm lượt ở quy mô vừa, với cùng nhãn tham chiếu. Có 18 × 48 = 864 tổ hợp. Cả 864 đều giữ nguyên kết quả phân loại trong mười lượt và phù hợp với nhãn sơ bộ.

| Phạm vi quan sát | Tổ hợp | Khớp | Thừa quyền | Thiếu quyền |
|---|---:|---:|---:|---:|
| Ứng dụng có thay đổi | 432 | 416 | 4 | 12 |
| Ứng dụng còn lại | 432 | 432 | 0 | 0 |

Như vậy, 160 lượt phát hiện sai lệch xuất phát từ 16 tổ hợp. Mỗi ứng dụng có sáu ca ảnh hưởng đến cùng một quan hệ hợp lệ (TeaStore r010, Online Boutique r008) và hai ca ảnh hưởng đến cùng một quan hệ bị cấm (TeaStore r015, Online Boutique r017). Kết quả cho thấy tính lặp lại trên cấu hình đã đo. Các tổ hợp dùng chung chính sách và đích nên không thể xem là 864 mẫu độc lập. Việc rà soát nhãn tập trung vào 432 tổ hợp của ứng dụng có thay đổi.

## Tái lập

Từ gốc kho mã với các gói gốc tại thư mục kết quả, chọn đường dẫn đầu ra mới. Chương trình kiểm tra SHA-256 từng gói, mã phiên quan sát, TAM, độ bao phủ, phân loại và số liệu từng cặp. Nếu có kết quả chưa đủ bằng chứng, chương trình dừng thay vì loại âm thầm.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.replay_rq1_ec2 ../reconcile-main/results rq1-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq1-replay.json rq1-local.json
python -m unittest discover -s tests -p test_replay_rq1_ec2.py
~~~

## Phân loại khi bằng chứng thăm dò thay đổi

[Luận văn của Bischoff, mục 5.1.4, trang in 41, trang PDF 52](../../literature/papers/illuminatio-thesis-2018.pdf#page=52) mô tả ca 12 của Illuminatio gặp lỗi phân giải tên khi chính sách chặn cả lưu lượng DNS. Trong NetPolGuard, [phép thử TCP](../../src/netpolguard/runtime/probe.py) kết nối trực tiếp tới IP Pod. Kết quả này không xác nhận khả năng phân giải tên hay khả năng truy cập qua Service. Nhóm kiểm tra một vấn đề liên quan ở bước phân loại, khi kết nối không thành công thì điều kiện nào đủ để ghi nhận thiếu quyền.

Ngày 17/12/2026, dùng [mã phân loại](../../src/netpolguard/diff/comparison.py) tại 0fa2f2ce. Đầu vào gồm 36 OAM toàn ma trận của vòng nhỏ đầu tiên trong 180 cặp EC2. Với mỗi OAM, chọn quan hệ TCP đầu tiên theo mã có kỳ vọng cho phép và kết quả khớp. Chỉ có hai quan hệ riêng biệt, r001 của từng ứng dụng. Mỗi lần tạo một bản sao mới và thay kết quả của toàn bộ phép thử thuộc quan hệ đó. Giữ nguyên các quan hệ còn lại.

| Điều kiện mô phỏng | Kết quả ở quan hệ được sửa |
|---|---|
| TCP hết thời gian chờ, các đối chứng đạt | 36/36 thiếu quyền |
| TCP hết thời gian chờ, không xác nhận được dịch vụ đích đang lắng nghe | 36/36 chưa đủ bằng chứng |
| TCP hết thời gian chờ, đối chứng mạng không đạt | 36/36 chưa đủ bằng chứng |
| Kết nối bị từ chối ngay, các đối chứng đạt | 36/36 chưa đủ bằng chứng |

[144 lượt mô phỏng](rq1-sensitivity.json) chỉ kiểm tra quy tắc xử lý OAM. Không có lần đo mới, không cộng vào chỉ số RQ1. Trạng thái thiếu quyền cho biết kết nối không đáp ứng kỳ vọng theo quy tắc đo. Chỉ từ trạng thái này chưa thể khẳng định NetworkPolicy là nguyên nhân duy nhất. Thử nghiệm không tái hiện lỗi DNS của Illuminatio và không đánh giá độ tin cậy của bản thân các đối chứng trên cụm.

Dùng dữ liệu từ [gói demo](../demo-thesis.md) đã tạo với tùy chọn `--ec2`. Đặt PYTHONPATH=src, chọn đường dẫn đầu ra mới rồi chạy lệnh sau.

```text
python -m scripts.rq1_sensitivity <demo>/data/rq1.json <output.json>
python -m unittest discover -s tests -p test_rq1_sensitivity.py
```

[Xuất xứ chín dạng thay đổi và bốn phép đối chiếu ngoại tuyến với dữ liệu Zenodo](rq1-selector-transfer.md). Các phép đối chiếu này không làm thay đổi số ca hay nhãn trong bảng trên.

## Đối chiếu phiếu độc lập với dữ liệu EC2

Khi đối chiếu phiếu, chương trình so tên người đọc sau khi chuẩn hóa Unicode NFC, khoảng trắng và chữ hoa, chữ thường. Dấu tiếng Việt được giữ nguyên. Mã SHA-256 của mỗi phiếu được tính trên chính dữ liệu đã đọc để đối chiếu. Hai tên khác nhau chưa chứng minh hai người đọc độc lập. Cần lưu phiếu gốc, khai báo việc đã xem nhãn dự kiến và ghi lý do xử lý từng bất đồng trước khi xem xét sử dụng kết quả.

Ngày 18/12/2026, hai gói phiếu trong NetPolGuard-RQ1-Phieu-1712 có cùng dữ liệu đầu vào. JSON nhúng trong từng trang HTML khớp với phiếu và tệp cấu hình trong gói. Các ô nhãn độc lập ban đầu đều trống. Gói NetPolGuard-RQ1-Viet-1712.zip có cùng các tệp như slot-2.zip, chỉ khác nội dung README.md.

Với mỗi ca ẩn tên, ghép chính sách sau thay đổi của ứng dụng đang xét với chính sách nền của ứng dụng kia và chính sách hỗ trợ của cả hai. Đối chiếu toàn bộ nội dung NetworkPolicy, bỏ qua thứ tự tài nguyên và thứ tự khóa JSON. Mỗi tập cấu hình xác định duy nhất một trong 18 ca. Cả 180 tệp lưu của S1 khớp với ca tương ứng qua năm vòng ở hai quy mô. Hai TAM trong mỗi cặp đều trùng với đầu vào rà soát (360/360 lượt đối chiếu).

Kết quả xác nhận sự nhất quán giữa tệp cấu hình sau sửa đã lưu và tài liệu người đọc nhận được. Phép kiểm tra không xác minh trạng thái trực tiếp của cụm tại thời điểm đo, tính độc lập của người đọc hay tính đúng đắn của nhãn. Không xuất bảng nối mã phiếu với tên lỗi cho người rà soát. Nhãn vẫn sơ bộ.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.rq1_packet_binding ../../NetPolGuard-RQ1-Phieu-1712 ../reconcile-main/results
python -m unittest discover -s tests -p test_rq1_packet_binding.py
~~~

Mã SHA-256 của hai gói đã đối chiếu

- slot-1.zip `d710138a26b0e47cb2ec4f2a9b4dbd83ec166d86cf00fede3c7a461c63461156`
- slot-2.zip `4a4d2301705fb1d241fccc920c21b50e96e5dcfb3e45e4beb798c0b6a8676287`

## Khi chỉ một cặp Pod có kết quả khác

Ngày 18/12/2026, nhóm kiểm tra hàm so sánh tại mã nền 7b2b6733 trên bản sao hai OAM nền của đợt 14–17, vòng 1 S2 quy mô vừa, thư mục baseline0. Toàn ma trận ban đầu khớp cả 48 quan hệ với 356 lần thử TeaStore và 117 lần thử Online Boutique. Có 19/21 quan hệ TeaStore và 24/27 quan hệ Online Boutique có ít nhất hai cặp nguồn và đích khác nhau theo UID. Năm quan hệ chỉ có một cặp không tham gia phép thử này.

Mỗi quan hệ có ba biến thể độc lập. Nhóm sắp mã phép thử theo thứ tự chuỗi như hàm compare. Để tạo sai lệch, nhóm đổi kết quả của cặp đầu tiên từ thành công sang hết thời gian chờ TCP hoặc ngược lại, giữ các điều kiện kiểm tra hợp lệ. Để mô phỏng thiếu bằng chứng, nhóm đặt controlsHealthy của cặp thứ hai thành false. Các cặp khác giữ nguyên.

| Biến thể | Thiếu quyền | Thừa quyền | Chưa đủ bằng chứng | Mã thoát |
|---|---:|---:|---:|---:|
| Một cặp sai lệch | 29 | 14 | 0 | 1 |
| Chỉ mất đối chứng ở một cặp | 0 | 0 | 43 | 3 |
| Một cặp sai lệch, cặp khác mất đối chứng | 29 | 14 | 0 | 1 |

Ở hàng cuối, hệ thống vẫn báo sai lệch đã quan sát được nhưng giảm số quan hệ có đủ bằng chứng đi một đơn vị. Ví dụ, TeaStore còn 20/21 quan hệ có đủ bằng chứng. Không dùng kết quả đa số để bỏ qua sai lệch của một cặp Pod.

[129 biến thể](rq1-replicas.json) kiểm tra cách tổng hợp kết quả sau khi đã có OAM. Phép thử chưa xác minh khả năng tạo hoặc quan sát lỗi cục bộ trên cụm, chưa kiểm tra S2 có chọn được quan hệ đó hay không và không được cộng vào 180 cặp EC2. Tệp kết quả lưu mã phiên, SHA-256 của TAM và OAM gốc cùng mã hai phép thử đã chọn.

```sh
python -m scripts.rq1_replica_replay baseline0 replicas-new.json
python -m unittest discover -s tests -p "test_rq1_replica_replay.py"
```

## Khi một lần cập nhật sửa cả hai ứng dụng

Nhóm ghép từng ca trong chín ca TeaStore với từng ca trong chín ca Online Boutique. Mỗi tổ hợp sửa hai NetworkPolicy thuộc hai không gian tên riêng. Trước khi lập kế hoạch, mô hình tĩnh dùng nhãn trên mẫu Pod của Deployment để kiểm tra cấu hình nền và đối chiếu từng quan hệ sau cả hai thay đổi với nhãn sơ bộ của ca đơn tương ứng. Không dùng nhãn này làm đầu vào cho bộ lập kế hoạch.

Trong 81 tổ hợp, 64 tổ hợp dự kiến có sai lệch ở cả hai ứng dụng, 16 ở một ứng dụng và một tổ hợp không có sai lệch. Ví dụ, khi cùng xóa chính sách ứng dụng ở hai bên (missing-app-policy), mô hình dự đoán TeaStore thiếu quyền tại r010 và Online Boutique thiếu quyền tại r008. S2 chọn r010, r015 của TeaStore và r008, r017 của Online Boutique. Cần đọc mã quan hệ kèm tên ứng dụng.

Ở cả hai cấu hình nhỏ và vừa, S2 giữ nguyên tập lựa chọn của từng ứng dụng so với khi sửa riêng, không chuyển sang toàn ma trận. Bốn quan hệ được chọn trong mỗi tổ hợp bao phủ 144 lượt sai lệch dự kiến trên 81 tổ hợp của mỗi cấu hình. Hai cấu hình cho cùng [bảng kết quả](s2-joint.csv), mỗi tổ hợp có hai dòng. Cột missed ghi quan hệ dự kiến sai lệch bị bỏ qua, symmetricDifference ghi quan hệ được chọn khác so với sửa riêng và fallback ghi lý do chuyển sang toàn ma trận.

Đây là phép kiểm tra tĩnh, không cộng vào 180 cặp EC2. Các tổ hợp dùng lại bốn quan hệ từng có sai lệch. Kết quả chưa kiểm chứng chính sách liên không gian tên, hai thay đổi tương tác trên cùng đích hoặc hành vi mạng thực tế sau khi triển khai đồng thời.

Chạy từ gốc kho mã để đối chiếu cả hai quy mô với bảng đã lưu.

~~~sh
python -m scripts.s2_joint small
python -m scripts.s2_joint medium
python -m unittest discover -s tests -p test_s2_joint.py
~~~

## Đối chứng bổ sung trên Online Boutique tại đích productcatalogservice

Trong [48 ca mô phỏng](rq2-pilot.csv), xóa quy tắc tại productcatalogservice cho số quan hệ dự kiến thiếu quyền cao nhất trong Online Boutique. Nhóm chọn có chủ đích ca này để kiểm tra liệu một thay đổi có thể làm hỏng nhiều kết nối cùng lúc. Đích này khác adservice của bộ 18 ca. Kết quả riêng trên kind không cộng vào 180 cặp EC2 hay thay thế phiếu rà soát độc lập.

[GitHub Actions 50513193296](https://github.com/hutusnov/KLTN/actions/runs/50513193296), ngày 19/12/2026 UTC, commit ea8d421d. Cụm kind đơn nút, Kubernetes 1.33.0, Cilium 1.18.3, 2 vCPU, bộ nhớ có thể phân bổ 8.121.948 KiB. Không gian tên kltn-s4-online-boutique gồm 12 Pod ứng dụng và 3 Pod hỗ trợ, mỗi Deployment một bản sao. Có 12 Service nội bộ, 11 ServiceAccount khai báo riêng và 13 NetworkPolicy ở nền. Mỗi lần thăm dò thử một lần, giới hạn một giây. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi hai giây. Giới hạn CPU của Pod thăm dò là 1000m.

| Theo thứ tự thực hiện | Lần thử chính | Thời gian lệnh (giây) | Mã thoát |
|---|---:|---:|---:|
| Kiểm tra mở kết nối | 27 | 165,20 | 0 |
| Chính sách nền | 27 | 129,92 | 0 |
| Xóa quy tắc, S2 | 4 | 53,88 | 1 |
| Giữ nguyên lỗi, toàn ma trận | 27 | 131,62 | 1 |
| Khôi phục chính sách nền | 27 | 128,60 | 0 |

Cả hai chiến lược ghi nhận checkoutservice (r006), frontend (r012) và recommendationservice (r016) không kết nối được tới productcatalogservice qua TCP 3550 dù TAM yêu cầu cho phép. Nguồn npg-outsider (r024) vẫn bị chặn đúng yêu cầu. S2 dùng 5 Pod thăm dò, toàn ma trận dùng 7 theo sourceMapping. S2 giảm 23/27 lần thử chính (85,19%). Chỉ toàn ma trận xác nhận 23 quan hệ còn lại khớp. Đây là một cặp đo, S2 chạy trước, chưa đủ để ước lượng mức giảm thời gian ổn định.

[Lượt đầu 50512501168](https://github.com/hutusnov/KLTN/actions/runs/50512501168) tại 4fc3455d dừng khi cartservice còn Pending, độ bao phủ 0/27. Không đủ dữ liệu để quy nguyên nhân cho CPU. Lượt sau giới hạn mức yêu cầu CPU của mỗi container Deployment ở 50m, giữ nguyên yêu cầu thấp hơn và giới hạn CPU. Cả hai lượt đã dọn cụm. Gói đầu NetPolGuard-Catalog-retry-shop-50512501168-1.zip có SHA-256 f3b08834a2fa7f66e783113e2a3faada91cb1c277b9f4fd9ade0a56dc735d55c.

[Mã băm, mã lượt và kết quả](catalog-runtime.json). Giải nén NetPolGuard-Catalog-retry-shop-50513193296-1.zip, đặt PYTHONPATH gồm src và thư mục dự án rồi chạy `python -m scripts.tea_recommender_trial trial --catalog` tại thư mục chứa trial. Tham số thứ hai là đường dẫn kubeconfig chỉ dùng khi đo mới trên cụm tạm. Các tệp before.json, after.json, tam.json, accounts.json và controls.json trong trial lưu cấu hình và phiên bản ảnh. Để đo mới, chọn catalog trong quy trình Full matrix confirmation on kind.

## Phân loại có thay đổi giữa hai đợt đo EC2 không?

Nhóm ghép các lượt có cùng ứng dụng thay đổi, dạng đột biến, quy mô và số vòng. Trong từng lượt, nhóm so sánh theo ứng dụng và mã quan hệ. Mỗi lượt có 48 quan hệ. Chỉ 108 trong 180 lượt của đợt S1 có lượt tương ứng trong đợt S2.

| Quy mô | Lượt ghép | Lượt quan hệ được so sánh giữa hai lần chạy toàn ma trận | S2 kiểm tra | S2 bỏ qua | Thừa quyền | Thiếu quyền |
|---|---:|---:|---:|---:|---:|---:|
| Nhỏ, 5 vòng | 90 | 4.320 | 180 | 4.140 | 20 | 60 |
| Vừa, vòng 1 | 18 | 864 | 36 | 828 | 4 | 12 |

Hai lần chạy toàn ma trận cho cùng phân loại ở cả 5.184 lượt quan hệ. Trong 216 lượt S2 trực tiếp kiểm tra, 120 lượt khớp kỳ vọng và 96 lượt sai lệch đúng vị trí và chiều như lần chạy toàn ma trận của đợt S1. Tất cả 4.968 lượt S2 bỏ qua đều khớp theo hai lần chạy toàn ma trận. S2 tự nó không xác nhận được trạng thái của các lượt này.

Đây là bằng chứng về tính nhất quán trên cùng 18 ca. Các lần chạy dùng chung công cụ nên có thể cùng mắc một lỗi. Số vòng trùng nhau chỉ dùng để ghép dữ liệu, không thể hiện hai phép đo đồng thời. Kết quả không thay thế nhãn độc lập cho RQ1.

[Xem từng ca](s2-cross-replay.json). Chạy từ thư mục gốc với các gói gốc đã giải nén theo hướng dẫn RQ1 và [RQ2](s2-coverage.md).

```text
python -m scripts.s2_cross_replay ../reconcile-main/results ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out --medium ../med18-combined/out ../verify-m06-1812/out ../verify-m10-1812/out ../verify-m14-1812/out
```

## Chính sách đối chứng có ảnh hưởng đến nhãn RQ1 không?

Có, trong bốn ca của cấu hình nhỏ. Nhóm giữ nguyên TAM, Deployment và thay đổi đang xét, chỉ loại bỏ npg-witness-access trong không gian tên của ứng dụng bị thay đổi ở cả cấu hình nền và cấu hình sau thay đổi. Đây là phân tích tĩnh. Nhóm không gỡ chính sách này trên cụm, vì nguồn đối chứng cần truy cập đích để kiểm tra dịch vụ có đang lắng nghe.

| Ứng dụng và đích | Ca | Có chính sách hỗ trợ, đã đo | Bỏ chính sách hỗ trợ, dự đoán |
|---|---|---|---|
| TeaStore, teastore-auth TCP 8080 | target-mismatch, missing-app-policy | Thiếu quyền từ teastore-webui (r010) | Thừa quyền từ npg-outsider (r015) |
| Online Boutique, adservice TCP 9555 | target-mismatch, missing-app-policy | Thiếu quyền từ frontend (r008) | Thừa quyền từ npg-outsider (r017) |

Ở cấu hình nền, cả hai biến thể đều khớp TAM. Sau khi xóa chính sách ứng dụng hoặc làm bộ chọn đích không còn khớp, chính sách hỗ trợ vẫn chọn đích và chỉ cho phép nguồn đối chứng. Khi bỏ chính sách hỗ trợ, trong cấu hình đang xét không còn chính sách giới hạn lưu lượng vào đích này. Nguồn hợp lệ được phép trở lại, đồng thời nguồn ngoài cũng truy cập được theo mô hình. Mười bốn ca còn lại giữ nguyên phân loại dự đoán.

Mô hình nội bộ và NP-Guard thống nhất trên các quan hệ so sánh được. NP-Guard loại quan hệ tự kết nối r008 của TeaStore, khác với r008 của Online Boutique. Nhóm đối chiếu biến thể có chính sách hỗ trợ với [18 lượt toàn ma trận vòng đầu](s2-small-r1/pairs.csv). Bốn ca đổi chiều cho thấy nhãn phụ thuộc vào toàn bộ cấu hình kiểm thử. Không chuyển nhãn này sang môi trường khác chỉ dựa vào tên dạng lỗi. Giữ nguyên số liệu RQ1 sơ bộ và không cộng dự đoán vào kết quả thực đo.

[Tệp so sánh](rq1-witness-sensitivity.json) ghi riêng từng ca. Dùng tệp thực thi NP-Guard theo mã SHA-256 đã lưu và chạy `python -m scripts.rq1_witness_sensitivity path/to/netpolicy.exe new-output` với PYTHONPATH gồm src và thư mục gốc. Chương trình lưu 40 bộ đầu vào và đầu ra, gồm hai ứng dụng, mỗi ứng dụng có một cấu hình nền và chín thay đổi, mỗi cấu hình có hai biến thể.

### Có thể giữ đối chứng mà không làm thay đổi chiều sai lệch không?

Nhóm thử một biến thể ngoại tuyến dành cho bộ chuẩn. Trong không gian tên đang xét, nhóm bỏ chính sách riêng npg-witness-access và chép nguyên quy tắc cấp quyền cho npg-witness vào từng chính sách ứng dụng hiện có. Nhóm thực hiện cùng phép biến đổi trên cấu hình nền và cấu hình sau thay đổi. Nếu chính sách bị xóa hoặc không còn chọn đích, quy tắc đối chứng đi kèm cũng không còn chọn đích. Không sửa TAM hay cấu hình gốc đã dùng trên EC2.

| Chỉ số dự đoán cho 18 ca ở quy mô nhỏ | Chính sách hỗ trợ riêng | Bỏ chính sách hỗ trợ | Quy tắc đi kèm |
|---|---:|---:|---:|
| Ca thiếu quyền | 12 | 8 | 8 |
| Ca thừa quyền | 4 | 8 | 8 |
| Ca không có sai lệch | 2 | 2 | 2 |

Khi chỉ bỏ chính sách hỗ trợ, mô hình dự đoán nguồn đối chứng bị chặn ở 156/162 lượt. Với quy tắc đi kèm, cả 162 lượt được dự đoán cho phép (9 ca × 7 đích TeaStore và 9 ca × 11 đích Online Boutique). Đây là các tổ hợp đích, giao thức và cổng trong TAM, chưa có kết nối TCP mới. Tập quan hệ do S2 chọn không đổi và bao gồm các sai lệch dự đoán ở cả 18 ca. NP-Guard cho cùng kết quả trên phạm vi đối chiếu, trừ quan hệ tự kết nối r008 của TeaStore mà công cụ không xét.

Biến thể thay đổi nội dung chính sách ứng dụng nên chỉ dùng trong thí nghiệm riêng. Kết quả không chứng minh dịch vụ lắng nghe hoặc đối chứng hoạt động trên cụm. Trước khi dùng cần kiểm tra nguồn đối chứng, lặp lại hai ca đổi chiều trên mỗi ứng dụng, đo lại toàn ma trận và khôi phục cấu hình. Không thay thế nhãn hoặc cộng vào các lượt EC2 đã đo.

[Chi tiết từng ca](rq1-witness-variant.json). Chạy `python -m scripts.rq1_witness_variant path/to/netpolicy.exe new-output` với cùng tệp thực thi và môi trường của phép thử trên. Thư mục đầu ra chứa cấu hình và kết quả NP-Guard cho hai cấu hình nền và 18 ca.

## Kiểm chứng ảnh hưởng của chính sách đối chứng trên cụm đơn nút

[Lượt 50667082945](https://github.com/hutusnov/KLTN/actions/runs/50667082945) tại be168626 dùng cụm kind riêng cho từng ca, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi ứng dụng có 12 Pod ứng dụng, hai Pod nguồn phụ trợ và một Pod đối chứng mạng trước khi tạo Pod thăm dò. Hai ca trên mỗi ứng dụng gồm xóa chính sách đích và sửa bộ chọn để chính sách không còn chọn Pod đích.

Khi chính sách đối chứng đứng riêng, nó vẫn chọn Pod đích và duy trì cô lập lưu lượng vào dù chính sách ứng dụng không còn tác dụng. Trong biến thể, quy tắc cho phép nguồn đối chứng nằm trong từng chính sách ứng dụng. Khi Pod đích không còn được chính sách nào chọn để cô lập chiều vào, nguồn ngoài dự kiến bị chặn lại truy cập được.

| Ứng dụng | Dự đoán với chính sách riêng | Quan sát ở biến thể trong cả hai ca | S2 / toàn ma trận theo quan hệ | S2 / toàn ma trận theo lần thử chính |
|---|---|---|---|---|
| TeaStore | Thiếu quyền r010 | Thừa quyền r015, outsider đến auth TCP 8080 | 2 / 21 | 6 / 56 |
| Online Boutique | Thiếu quyền r008 | Thừa quyền r017, outsider đến adservice TCP 9555 | 2 / 27 | 2 / 27 |

TeaStore có hai bản sao cho auth, image, persistence, recommender và webui. Một quan hệ có thể cần nhiều lần thử giữa các bản sao. Các số trên tính cho từng ca sau thay đổi, chưa tính đối chứng. Cả bốn ca đều khớp ở bước nền và sau khôi phục. S2 chạy trước, phát hiện cùng tập sai lệch và cùng chiều với toàn ma trận. Đây là bốn ca được chọn vì dự đoán thay đổi, chỉ có hai quan hệ sai lệch phân biệt. Lượt này chỉ đo biến thể. Phép đo ghép cặp được trình bày ở mục tiếp theo. Không suy rộng thành độ chính xác toàn bộ RQ1 hoặc mức tiết kiệm thời gian RQ2. Giữ nguyên nhãn sơ bộ và dữ liệu EC2.

Lần đầu đổi bộ chọn Online Boutique dừng ở bước mở vì emailservice chưa sẵn sàng. Cả 27 quan hệ chưa kết luận được, số lần thử bằng 0. Chỉ chạy lại ca này, giữ cả hai nhật ký.

Giải nén NetPolGuard-Witness-50667082945.zip vào thư mục raw, giữ nguyên năm tệp ZIP bên trong. Đặt PYTHONPATH như trên rồi chạy `python -m scripts.replay_witness_trial raw replay-new.json`. Đối chiếu kết quả với [dữ liệu đã kiểm tra](rq1-witness-runtime.json). [Danh sách SHA-256](rq1-witness-downloads.json) bao gồm lần gián đoạn. Mỗi gói có cấu hình cụm, lệnh, thời gian, chính sách, TAM và bằng chứng từng bước đã chạy.

## So sánh ghép cặp trên cùng các Pod

[Lượt 50671377643](https://github.com/hutusnov/KLTN/actions/runs/50671377643) tại 5712139b kiểm tra lại bốn ca trên, mỗi ca trong một cụm kind đơn nút riêng. Trong từng ca, nhóm giữ nguyên TAM, các Pod ứng dụng, nguồn phụ trợ, Pod đối chứng và điểm cuối đích qua bảy giai đoạn. Pod thăm dò được tạo và thu hồi theo từng lượt. Nhóm đo toàn ma trận khi mở kết nối, sau đó đo nền, gây lỗi và khôi phục lần lượt cho từng cách bố trí quy tắc. Bước mở dùng ma trận cho phép kết nối. Cả 20 bước mở, nền và khôi phục đều khớp kỳ vọng.

| Ứng dụng | Thay đổi | Cấu hình đo trước | Đối chứng đứng riêng | Quy tắc gắn vào chính sách ứng dụng |
|---|---|---|---|---|
| TeaStore | Sai bộ chọn đích | Gắn vào ứng dụng | Thiếu quyền r010 | Thừa quyền r015 |
| TeaStore | Xóa chính sách đích | Đứng riêng | Thiếu quyền r010 | Thừa quyền r015 |
| Online Boutique | Sai bộ chọn đích | Đứng riêng | Thiếu quyền r008 | Thừa quyền r017 |
| Online Boutique | Xóa chính sách đích | Gắn vào ứng dụng | Thiếu quyền r008 | Thừa quyền r017 |

Trong cấu hình đứng riêng, truy cập hợp lệ từ webui đến auth hoặc từ frontend đến adservice bị chặn. Khi gắn quy tắc vào chính sách ứng dụng, truy cập hợp lệ được khôi phục nhưng nguồn ngoài cũng truy cập được dịch vụ đích. Như vậy, cùng thao tác gây lỗi có thể ảnh hưởng tới một quan hệ khác và theo chiều ngược lại. Khi gán nhãn cần xét cả chính sách phụ trợ còn hiệu lực sau thay đổi.

Mỗi giai đoạn có 56 lần thử chính cho TeaStore hoặc 27 cho Online Boutique, tổng cộng 1.162 lần trong 28 giai đoạn. Đây là bốn cặp có chủ đích. Mỗi cặp chỉ chạy một thứ tự, thứ tự được cân bằng giữa các ca. Không dùng bốn cặp để ước lượng tỷ lệ đổi chiều trong thực tế, điều chỉnh điểm RQ1 cũ hoặc so sánh thời gian RQ2.

Giải nén NetPolGuard-Paired-50671377643.zip vào thư mục riêng và giữ nguyên bốn ZIP con. Từ gốc dự án với PYTHONPATH gồm src và thư mục hiện tại, chạy `python -m scripts.replay_paired_witness raw-paired paired-new.json` với raw-paired là thư mục vừa giải nén. Đối chiếu [kết quả từng giai đoạn](paired-witness-runtime.json) và [mã băm](paired-witness-downloads.json).
