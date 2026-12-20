# NetPolGuard – Báo cáo tiến độ và minh họa trong ba phút

## Hệ thống phát hiện điều gì?

Sau khi sửa chính sách mạng Kubernetes, một dịch vụ có thể mất kết nối cần thiết hoặc được truy cập ngoài dự kiến. Nhóm xây dựng NetPolGuard để phát hiện hai dạng sai lệch này. Người phát triển khai báo quyền mong muốn trong bảng TAM. Hệ thống tạo Pod thăm dò mang nhãn của nguồn, thử kết nối TCP và ghi kết quả vào bảng OAM. Phần so sánh hai bảng quyết định kết quả kiểm thử. Mô hình chỉ hỗ trợ đề xuất cách sửa.

## Một ca thực tế trên TeaStore

Ở vòng đầu quy mô vừa, nhóm xóa quy tắc cho phép giao diện web gọi dịch vụ xác thực qua TCP 8080. Hai nguồn đều bị chặn nhưng chỉ một nguồn gặp lỗi.

| Nguồn đến dịch vụ xác thực | Mong muốn | Quan sát | Kết luận |
|---|---|---|---|
| Giao diện web (r010) | Cho phép | 6 nguồn × 6 đích, cả 36 lần bị chặn | Thiếu quyền |
| Pod ngoài ứng dụng (r015) | Từ chối | 1 nguồn × 6 đích, cả 6 lần bị chặn | Đúng yêu cầu |

Kiểm tra toàn ma trận gồm 21 quan hệ của TeaStore và 27 của Online Boutique. Với nhiều bản sao, 48 quan hệ cần 473 lần thử chính. Chiến lược S2 xét đích chịu ảnh hưởng của thay đổi, chọn hai quan hệ trên và thực hiện 42 lần thử. Hai cách cùng phát hiện lỗi r010. Thời gian giảm từ 897,94 xuống 177,58 giây. S2 để 46 quan hệ còn lại ở trạng thái chưa kiểm tra.

## Kết quả đến nay

**RQ1.** Nhóm thử 18 ca gồm 16 ca gây lỗi và hai ca đối chứng. Hai quy mô, mỗi quy mô năm vòng, tạo ra 180 cặp so sánh toàn ma trận với S1. Toàn ma trận ghi nhận 40 lượt thừa quyền và 120 lượt thiếu quyền, phù hợp với nhãn sơ bộ. Các lỗi tập trung ở bốn quan hệ. Hai thành viên còn phải rà soát nhãn độc lập.

**RQ2.** S1 kiểm tra các quan hệ thuộc không gian tên bị ảnh hưởng. S2 xét cụ thể nguồn hoặc đích liên quan. Nhóm đo S2 riêng trên một nút Kubernetes 1.33.0 dùng Cilium 1.18.3. Bảng ghi trung vị mức giảm thời gian của chín ca trên từng ứng dụng trong mỗi vòng.

| Quy mô | Pod TeaStore / Online Boutique | Cặp đã đo | Khi sửa TeaStore | Khi sửa Online Boutique |
|---|---:|---:|---:|---:|
| Nhỏ, năm vòng | 12 / 12 | 90 | 76,00–76,20% | 82,48–82,86% |
| Vừa, một vòng | 32 / 30 | 18 | 80,22% | 93,87% |

Mỗi vòng S2 phát hiện đủ 16 sai lệch mà toàn ma trận ghi nhận. Bảng chỉ tính thời gian chạy từng chiến lược. Nếu phân bổ cả thời gian kiểm tra nền và sau khôi phục cho mỗi phương án, mức giảm tính trên tổng thời gian vòng vừa ước đạt 33,09%. Chưa thể suy ra mức tiết kiệm hóa đơn đám mây.

**Kiểm tra ngoài ứng dụng mẫu.** Nhóm chạy 10 kịch bản ở hai cách bố trí không gian tên. Toàn ma trận khớp NP-Guard trên 46 lượt sai lệch và 134 lượt đúng kỳ vọng. Trong 18 ca có thay đổi, S2 giảm từ 162 xuống 116 lần thử (28,40%) và giữ đủ 46 lượt sai lệch. Hai ca không thay đổi không có phép đo S2. Do toàn ma trận luôn chạy trước và có thể phải chờ ứng dụng sẵn sàng lâu hơn, nhóm chỉ dùng số lần thử để so sánh chi phí ở bộ này.

**RQ3.** Trên hai ca phát triển, cả Qwen3 4B và phương pháp theo quy tắc đều có bản vá khôi phục đủ ba quan hệ. Trên TeaStore, bản vá theo quy tắc khôi phục 21/21 quan hệ. Hoàn tác làm lỗi r010 xuất hiện lại. Chưa đủ dữ liệu để so sánh hai phương pháp trên ứng dụng này.

## Demo và công việc tiếp theo

Mở NetPolGuard-Demo-Scope-50493697089.html bằng trình duyệt. Dữ liệu thực nghiệm đã được nhúng trong tệp. Không cần mạng hoặc cụm đang chạy.

### Lời dẫn trong một phút

- **Đổi cổng 1** — “Giả sử nhóm phát triển yêu cầu chuyển kết nối từ client đến beta sang cổng 8081. Chính sách đang dùng vẫn đúng với yêu cầu cũ. Theo yêu cầu mới, cổng 8080 còn mở nên thừa quyền, còn cổng 8081 bị chặn nên thiếu quyền.”
- **Đổi cổng 2** — “Sau khi sửa chính sách, cả chín quan hệ khớp với yêu cầu mới. Nếu vẫn dùng yêu cầu cũ, ta sẽ báo lỗi cho chính thay đổi đã được duyệt. Ở cả hai bước, S2 kiểm tra đủ chín quan hệ vì TAM thay đổi.” Hai cột đo đủ là hai lượt riêng cho cùng cấu hình. Có thể đổi cách bố trí không gian tên để kiểm tra lại.
- **Hồ sơ 1 · Chỉ biết chiều ra** — “Nhóm áp hai thay đổi lên cụm. Cột TAM là quyền mong muốn, cột toàn ma trận là kết quả đo đủ chín kết nối. S2 chỉ nhận thông tin thay đổi chiều ra nên thử năm kết nối. Hệ thống phát hiện ba lỗi và chặn thay đổi. Tuy nhiên, hai dòng guest đến beta cho thấy khách vẫn truy cập được cả hai cổng dù lẽ ra phải bị chặn.”
- **Hồ sơ 2 · Chỉ biết chiều vào** — “Giữ nguyên chính sách trên cụm, nhóm đổi thông tin đầu vào. Lúc này S2 phát hiện hai kết nối thừa quyền, nhưng bỏ sót hai kết nối hợp lệ bị chặn.”
- **Hồ sơ 3 · Đủ cả hai chiều** — “Khi biết cả hai thay đổi, S2 thử bảy trong chín kết nối và phát hiện đủ năm lỗi trong ca này. Cả ba lần đều trả mã 1. Vì vậy, biết cần dừng triển khai chưa cho biết đã tìm đủ lỗi để sửa.”

Đây là [dữ liệu chạy thật được phát lại](rq2-synthetic.md#kiểm-chứng-trên-cụm-khi-hồ-sơ-thiếu-một-chiều-thay-đổi). Chỉ khi so với toàn ma trận mới xác định được ô nào bị bỏ sót. Bản thân S2 không biết kết quả của quan hệ chưa thử.

### Các ca minh họa khác

1. Mở ca “Nhãn chỉ có trên Pod beta”. TAM yêu cầu chặn hai kết nối đến beta ở cổng 8081 nhưng cả hai đều thành công. S2 mặc định không chạy vì nhãn thiếu trong mẫu Deployment. Mã 3 nghĩa là chưa thể kết luận đạt. Cột “Đọc nhãn Pod” chỉ ra bốn quan hệ cần đo. Hai dòng màu cam là sai lệch đã được toàn ma trận xác nhận.
2. Chọn ca xóa chính sách của alpha. Chỉ ra kết nối client đến alpha cổng 8081 bị yêu cầu chặn nhưng lại kết nối được. S2 thử 4/9 quan hệ, phát hiện cả ba lượt thừa quyền. Năm dòng chưa thử không thể dùng để xác nhận kết nối.
3. Chọn đổi nhãn không gian tên. S2 quay về đo cả chín quan hệ. Chọn giữ nguyên cấu hình để minh họa trường hợp không có kết quả mới từ S2.
4. Chuyển sang TeaStore, theo dõi dòng r010 qua sáu bước. Khi xóa quy tắc, giao diện web mất quyền gọi dịch vụ xác thực. Bản vá theo quy tắc khôi phục quyền. Hoàn tác tái hiện lỗi và trả về nền khôi phục đủ 21 quan hệ. Mở phần quy tắc chiều vào để xem bộ chọn và cổng. Chưa thể kết luận bản vá giữ nguyên mọi quyền ngoài TAM.

Tạo lại tệp từ thư mục chứa 20 ZIP trong [bảng kê](synthetic-study-manifest.json), hai ZIP NetPolGuard-label-{single,split}-50439178083-1.zip, hai ZIP NetPolGuard-Intent-retry-{single,split}-50509485882-1.zip, hai ZIP NetPolGuard-RQ2-retry-{single,split}-50493697089-1.zip và NetPolGuard-rq3-50320021994.zip bằng lệnh `python -m scripts.study_demo ./archives demo.html` với PYTHONPATH gồm src và thư mục dự án. Chương trình kiểm tra lại dữ liệu gốc trước khi xuất. Tên đầu ra phải mới.

Nếu cần trình bày bằng dòng lệnh, giải nén gói NetPolGuard-Demo-RQ1-RQ2-RQ3-1812.zip. Chạy Demo-RQ1.cmd để xem phân loại, Demo-RQ2.cmd để xem ca TeaStore và Demo-RQ3.cmd để xem kết quả trước và sau sửa. Đây là phát lại dữ liệu đã lưu.

Ưu tiên rà soát nhãn và đo thêm 72 cặp để hoàn thành lịch năm vòng S2 quy mô vừa. Thiết kế nghiên cứu đặt mục tiêu mười lần lặp cho mỗi cấu hình. Cần kiểm tra đủ 216 quan hệ Train Ticket và chín ca sửa lỗi còn lại trên cụm.

## Nguồn kiểm tra

- [Nhãn và 180 cặp RQ1](rq1-replay.md) · [S1 theo từng ứng dụng](ec2-case-statistics.md)
- [Ca minh họa ở dòng đầu](s2-matched-r1.csv) · [Thời gian kiểm tra chung](s2-medium-r1.md) · [Danh tính mạng](s2-endpoint-identity.csv)
- [20 ca độc lập ứng dụng](rq2-synthetic.md) · [Kết quả sửa lỗi](rq3-history.md) · [Kiểm chứng bản vá TeaStore](rq3-sandbox.md)

Chạy `python -m scripts.s2_app_medians` từ gốc kho mã để tính lại bảng. Mỗi cặp có mức giảm bằng 100 × (thời gian toàn ma trận − thời gian S2) / thời gian toàn ma trận. Mỗi dòng đầu ra ghi quy mô, vòng, ứng dụng, hai trung vị thời gian tính bằng giây và trung vị của chín tỷ lệ. Khoảng ở quy mô nhỏ là giá trị thấp nhất và cao nhất trong năm trung vị.


### Khi cần kết luận đạt, S2 còn tiết kiệm thời gian không?

S2 phát hiện đủ 96 lượt sai lệch so với toàn ma trận. Ở 12 lượt đối chứng, S2 chỉ kiểm tra một phần và trả mã 3. Nếu gặp sai lệch thì dừng, còn khi chưa đủ bằng chứng thì kiểm tra lại toàn ma trận, mức giảm thời gian ước tính còn **29,59–31,83% ở quy mô nhỏ và 28,96% ở quy mô vừa**, kể cả bước kiểm tra cơ sở và khôi phục. Bộ thử cố ý gây lỗi ở 16/18 ca mỗi vòng. Nếu phần lớn thay đổi đều đúng, việc chạy hai lần có thể tốn thêm thời gian. [Cách tính và giới hạn](s2-coverage.md#ước-tính-chi-phí-khi-cần-kết-luận-đạt).

### S2 có chậm hơn ở ca nào không?

Trong 108 cặp đã đo, thời gian riêng của S2 đều ngắn hơn toàn ma trận. Bảng dưới tính trực tiếp trên từng cặp, chưa cộng thời gian kiểm tra cấu hình cơ sở và khôi phục dùng chung. Tên ứng dụng chỉ nơi thay đổi chính sách.

| Quy mô | Ứng dụng | Cặp | Mức giảm thấp nhất – cao nhất | Trung vị mức giảm | Trung vị số giây tiết kiệm |
|---|---|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 75,50–79,40% | 76,08% | 148,52 |
| Nhỏ | Online Boutique | 45 | 82,16–83,81% | 82,77% | 158,58 |
| Vừa | TeaStore | 9 | 79,83–84,54% | 80,22% | 722,33 |
| Vừa | Online Boutique | 9 | 93,83–94,70% | 93,87% | 822,68 |

Mỗi ứng dụng có chín ca. Khi ghép theo tên ca qua năm vòng quy mô nhỏ, chênh lệch lớn nhất giữa mức giảm cao nhất và thấp nhất của cùng một ca là 0,94 điểm phần trăm ở TeaStore (extra-peer) và 0,72 điểm ở Online Boutique (equivalent-peer). Quy mô vừa mới có một vòng nên chưa đánh giá được độ dao động giữa các lần chạy. Các lần lặp không đại diện cho các loại lỗi mới.

Tái lập bằng lệnh `python -m scripts.s2_app_medians --spread`. Cột notFaster đếm số cặp S2 mất thời gian bằng hoặc lâu hơn toàn ma trận.

### Minh họa xác nhận tự động

Khi S2 kiểm tra bốn trong chín quan hệ và chưa thấy sai lệch, tùy chọn `--confirm-partial` tự chạy toàn ma trận một lần trong hạn mức còn lại. Trên hai cụm kind, cả chín quan hệ đều khớp sau xác nhận. [Thời gian của một lệnh và cách đọc kết quả](rq2-synthetic.md#xác-nhận-tự-động-bằng-một-lệnh-cli) được ghi riêng với số liệu EC2.

Trong [ca hồ sơ thiếu thay đổi](rq2-synthetic.md#khi-hồ-sơ-thay-đổi-thiếu-một-chính-sách-đã-sửa), S2 cũng thấy 4/9 quan hệ khớp. Lần này toàn ma trận phát hiện client mất quyền tới beta ở cổng 8080 và thừa quyền ở cổng 8081. CLI trả mã 1 ở cả hai bố trí. Ví dụ này giải thích vì sao không thể coi bốn quan hệ khớp là đủ để cho phép triển khai.

Khi [giữ nguyên cụm và chỉ đổi hồ sơ đầu vào](rq2-synthetic.md#so-sánh-hai-hồ-sơ-trên-cùng-cấu-hình-thực-tế), S2 phát hiện cả hai lỗi ngay sau 8 lần thử nếu biết thay đổi ở beta. Nếu hồ sơ thiếu thay đổi này, hệ thống cần 4 lần thử ban đầu và 9 lần thử xác nhận. Cả hai đều từ chối thay đổi trong hai bố trí đã thử.

### RQ3 có thể xử lý những ca nào?

Trong 16 ca gây lỗi, hệ thống tạo được 12 yêu cầu. Hai yêu cầu liên quan đến bộ chọn Pod đích mà bản vá bị giới hạn không được sửa. Còn 10 ca có thể biểu diễn chính sách cơ sở theo định dạng cho phép. [Kết quả này đo phạm vi hỗ trợ](rq3-pilot.md#phạm-vi-sửa-được-của-định-dạng-bản-vá), chưa đo tỷ lệ mô hình sửa thành công.

### Kết quả đầu tiên trên một phần Train Ticket

Nhóm đã chạy hai dịch vụ Train Ticket và hai MongoDB trên cụm kind. Với sáu quan hệ được chọn từ TAM gốc, cả hai chiến lược đều phát hiện đúng lỗi chặn nhầm dịch vụ cấu hình và lỗi cho phép nhầm nguồn ngoài truy cập cơ sở dữ liệu nhà ga. S2 thử hai quan hệ mỗi ca, toàn ma trận thử sáu. [Hai ca này](train-ticket-pilot.md#kiểm-thử-sáu-quan-hệ-trên-cụm-kind) chưa đại diện cho toàn ứng dụng.

Trong [thử nghiệm mở rộng](train-ticket-pilot.md#kiểm-thử-đường-truy-cập-dịch-vụ-quản-trị), nhóm chạy sáu thành phần Train Ticket và kiểm tra 13/216 quan hệ, gồm cả sáu quan hệ trước đó. S2 thử hai quan hệ, phát hiện đúng lỗi chặn giao diện và lỗi cho phép nguồn ngoài truy cập dịch vụ quản trị. Ở ca đối chứng, chỉ toàn ma trận xác nhận đủ 13 quan hệ. Khi [đảo thứ tự chạy](train-ticket-pilot.md#kiểm-tra-khi-đảo-thứ-tự-thăm-dò), kết luận của từng chiến lược giữ nguyên ở cả ba ca. Sáu cặp đo chỉ đại diện cho ba ca trên 13 quan hệ.

Đối chiếu [năm ca Train Ticket](train-ticket-pilot.md#rq1-và-phạm-vi-kết-luận-từ-cấu-hình-rút-gọn) cho thấy OAM toàn ma trận khớp dự đoán NP-Guard trên các quan hệ đã đo. Ví dụ, khi thay sai bộ chọn nguồn, mô hình đầy đủ dự đoán 67 quyền bị mất nhưng TAM chỉ yêu cầu một quyền trong số đó. Các quyền ngoài TAM cần được người phát triển xem xét trước khi coi là lỗi.

[Trên Train Ticket](ticket-rule.md), cả bốn bản vá theo quy tắc đều khôi phục kết nối trong TAM con. Hoàn tác tái hiện lỗi cũ ở cả bốn ca. Hai bản vá vẫn thiếu quyền ngoài TAM theo phân tích tĩnh. Đây là kết quả của phương pháp đối chứng, chưa đánh giá mô hình trên các ca này.

### Đầu vào thử bản vá Train Ticket

Đã tách bốn đầu vào từ lần chạy 50491173750. Kiểm tra ngoại tuyến loại bốn đối chứng âm, gồm hai ca chưa sửa được lỗi và hai ca gây mất kết nối khác. Chưa có kết quả mô hình cho bốn ca này. Xem [bảng đối chứng](ticket-rule.md).

### RQ2 – Cảnh báo đúng nhưng có thể bỏ sót lỗi

Trong [thử nghiệm hai bố trí trên kind](rq2-synthetic.md#kiểm-chứng-trên-cụm-khi-hồ-sơ-thiếu-một-chiều-thay-đổi), S2 phát hiện 5/5 sai lệch khi nhận đủ thay đổi và 3/5 khi chỉ biết chiều vào hoặc chiều ra. Cả ba lượt đều trả mã 1. Vì vậy, khi cần xác định đủ quan hệ để khắc phục, cần lưu ý mức độ đầy đủ của hồ sơ đầu vào. Đây là một kịch bản tổng hợp, chưa thể suy rộng tỷ lệ bỏ sót sang ứng dụng khác.

### RQ1 và RQ2 – Một thay đổi làm mất hai kết nối hợp lệ

Khi xóa một quy tắc của teastore-recommender, [ca kiểm chứng trên kind](npguard-comparison.md#kiểm-chứng-r008-trên-cụm-kind) cho thấy cả S2 và toàn ma trận phát hiện đúng chiều hai quan hệ bị chặn nhầm, gồm cả kết nối giữa các Pod mang cùng nhãn thành phần. S2 thử 10 cặp Pod thay vì 56. Sau khôi phục, toàn bộ 21 quan hệ khớp. Đây là một ca bổ sung, tách khỏi chuỗi đo EC2.

### RQ3 – Bản vá khớp TAM nhưng chưa khôi phục mọi quyền ban đầu

[Thử nghiệm TeaStore trên kind](rq3-history.md#đối-chiếu-phạm-vi-bản-vá-trên-kubernetes) xác nhận bản vá theo quy tắc khôi phục 21/21 quan hệ đã khai báo. Năm kết nối ngoài TAM được phép ở trạng thái nền vẫn bị chặn sau sửa. Khi trả về chính sách nền, cả năm hoạt động trở lại. Đây là một ca kiểm tra phạm vi, chưa đánh giá mô hình sinh bản vá.

### Đối chứng khi đổi yêu cầu kết nối

[Chuyển cổng TCP 8080 sang 8081](intent-reference.md#khi-yêu-cầu-kết-nối-thay-đổi) trên hai cụm kind cho cùng kết quả. Khi chỉ đổi TAM hoặc chỉ đổi chính sách, hệ thống phát hiện một quan hệ thừa quyền và một quan hệ thiếu quyền. Khi cả hai cùng cập nhật, cả 9 quan hệ đều khớp. S2 kiểm tra đủ 9 quan hệ khi TAM thay đổi. Tách riêng 16 lượt này khỏi số liệu EC2.

### Một thay đổi làm hỏng ba kết nối

[Online Boutique trên kind](rq1-replay.md#đối-chứng-bổ-sung-trên-online-boutique-tại-đích-productcatalogservice) có ba dịch vụ mất quyền tới danh mục sản phẩm khi xóa một quy tắc. S2 thử 4 trong 27 quan hệ và phát hiện cả ba sai lệch giống toàn ma trận. Sau khôi phục, 27/27 quan hệ khớp. Đây là một đích bổ sung ngoài bộ EC2, chỉ đo một lần.

### Bản vá có khôi phục đủ quyền không?

[Thử trên Online Boutique](rq3-history.md#online-boutique--khôi-phục-ba-kết-nối-tới-danh-mục-sản-phẩm), bản vá theo quy tắc khôi phục ba kết nối tới danh mục sản phẩm, đạt 27/27 quan hệ trong TAM. Chín kết nối ngoài TAM đã mất khi tạo lỗi vẫn bị chặn sau sửa. Chỉ khi khôi phục nền thì cả chín mới hoạt động trở lại. Vì vậy cần duyệt phạm vi TAM trước khi kết luận đã khôi phục đầy đủ.

### Kiểm tra bản đóng gói ngày 20/12/2026

[CLI trong container](../install-cli.md) chạy trên cụm kind tạm đã phát hiện đúng một quan hệ thừa quyền và một quan hệ thiếu quyền trong hai ca riêng biệt. Cả ba quan hệ đều khớp trước và sau khôi phục. 72 lần thử kết nối thuộc kiểm tra đóng gói, được thống kê riêng với RQ1 và RQ2 trên EC2.
