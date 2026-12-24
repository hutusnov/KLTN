# Đối chiếu thiết kế và bằng chứng thực nghiệm

Cập nhật ngày 24/12/2026. Dùng [thiết kế chi tiết](research-design-details-2026-09-28.md), đặc biệt các giả thuyết H1–H3 và kế hoạch ở mục 8. Các ngưỡng và cỡ mẫu ban đầu được giữ nguyên để người đọc thấy mức độ đáp ứng. Các kết quả dưới đây thuộc giai đoạn khảo sát.

[Bản thảo kết luận theo ba câu hỏi nghiên cứu](ket-luan.md) tách kết quả quan sát khỏi phạm vi có thể suy rộng.

## Bốn mục tiêu và ba câu hỏi nghiên cứu

Đối chiếu với Decuong_KLTN_23521696_23521782.pdf, trang 2–3 và 9. Các câu hỏi đánh giá những thành phần có liên hệ với nhau.

| Mục tiêu | Bằng chứng và phạm vi kết luận |
|---|---|
| 1. Biểu diễn ý định và quan sát kết nối | [Đối chiếu lại OAM](../docs/experiments/rq1-replay.md) phục vụ RQ1. TAM là kỳ vọng do người phát triển khai báo. Kiểm tra cấu trúc không xác nhận đúng sai của yêu cầu nghiệp vụ. |
| 2. Phát hiện hồi quy và tích hợp CI/CD | RQ1 đánh giá sai lệch, RQ2 đo chi phí và khả năng bỏ sót. [Kiểm tra CI](../docs/experiments/ci-history.md) là bằng chứng riêng. Thời gian thăm dò không đại diện cho thời gian từ lúc gửi yêu cầu hợp nhất đến khi có kết quả. |
| 3. Bộ đột biến và nhãn | [Đã xác nhận 18 ca EC2](rq1-reference.md) bằng nhãn lập trước phép đo, phân tích tĩnh và xác nhận thủ công ngoại lệ TeaStore r008. Không dùng mức đồng thuận giữa hai phiếu để chứng minh tính độc lập. |
| 4. Giải thích và đề xuất bản vá | [Kiểm chứng cô lập](../docs/experiments/rq3-isolated.md) phục vụ RQ3. Bốn bản vá cho hai ca đã dùng trong phát triển chưa đủ để xếp hạng phương pháp hay đánh giá riêng chất lượng giải thích. |

## Vì sao cần cả phân tích cấu hình và đo trên cụm?

Khi nhận hai phiên bản cấu hình, NetPolGuard chọn các quan hệ cần thử trước khi có kết quả kết nối. Bước này có thể chạy ngoại tuyến. Sau khi triển khai, Pod thăm dò mới tạo dữ liệu quan sát để so với TAM. Nếu chỉ có kế hoạch, nhóm có thể tính số cặp Pod dự kiến nhưng chưa biết chính sách đã có hiệu lực hay một kết nối có thực sự bị chặn. [Ma trận công trình liên quan](../literature/related-work-matrix.md) trình bày phạm vi đối chiếu với nghiên cứu trước.

## Mức đáp ứng từng thí nghiệm

| Mục | Bằng chứng hiện có | Giới hạn khi kết luận |
|---|---|---|
| E0, tính ổn định của phép đo | [Danh tính điểm cuối S1](../docs/experiments/ec2-identities.md) và [180 cặp S2](../docs/experiments/s2-endpoint-identity-180.csv). Với S2, các điểm cuối ứng dụng và đối chứng giữ nguyên danh tính trong từng cặp và sau khôi phục. | [Đối chiếu EndpointSlice](../docs/experiments/ec2-identities.md#pod-thăm-dò-có-xuất-hiện-trong-endpointslice-của-service-không) cho thấy 5.310/6.570 Pod thăm dò xuất hiện ở cả hai lần kiểm tra, đều chưa sẵn sàng. Chưa đủ để xác nhận toàn bộ E0 ở mục 8 của thiết kế ban đầu hoặc suy ra mọi kết nối từ Pod thăm dò đều tương đương kết nối từ Pod ứng dụng. |
| E1, H1 | [Tính lại từ 360 OAM](../docs/experiments/rq1-reference-confirmed.json). Nhận diện đúng chiều 160/160 lượt, không báo nhầm trên 8.480 lượt dự kiến khớp. | Các chỉ số quan sát đạt ngưỡng H1 trên 18 ca EC2. Chỉ 16 tổ hợp có sai lệch ở bốn quan hệ. Không suy rộng ngưỡng này cho ứng dụng khác. |
| E2, H2 | [S1](../docs/experiments/ec2-case-statistics.md) và [S2](../docs/experiments/s2-medium-final/README.md) có 180 cặp mỗi phương án. Mỗi cặp so sánh một phương án nhận biết thay đổi với toàn ma trận. | Đề cương trang 9 yêu cầu lặp phép đo trên cùng cấu hình. Đã đo 5 lần cho mỗi ca ở từng quy mô, thấp hơn mục tiêu 10 lần trong thiết kế chi tiết. Hai quy mô không phải hai lần lặp. |
| E1 và E2, bổ sung đa nút | [Sáu cặp ban đầu](../docs/experiments/vm-placement.md) kiểm tra ba lỗi thiếu quyền. [Tám cặp bổ sung](../docs/experiments/vm-placement-extension.md) kiểm tra hai lỗi thừa quyền và hai ca đối chứng. Mỗi ca có bố trí cùng nút và khác nút. | Mỗi bố trí đo một lần, toàn ma trận chạy trước. Không gộp thời gian với thí nghiệm đơn nút. Train Ticket chỉ có mặt ở nhóm đầu, với một phần dịch vụ. |
| E3 | [PR số 9](../docs/experiments/ci-history.md#e3-trên-pr-số-9) kích hoạt ba cụm kind, mỗi cụm kiểm tra đủ năm tình huống và xác nhận khôi phục. | Ba lần lặp trên cùng một commit. Chưa kiểm tra ba PR độc lập, chưa chứng minh nhánh chính bắt buộc chặn hợp nhất. |
| E4, H3 | [Hai ca phát triển](../docs/experiments/rq3-history.md) có kết quả của cả hai phương pháp. [Bốn lượt kiểm chứng trên TeaStore và Online Boutique](../docs/experiments/rq3-isolated.md) cho kết quả 2/2 ca khớp TAM ở mỗi phương pháp. Năm và chín quan hệ ngoài TAM tương ứng vẫn bị chặn sau sửa. | Chưa chứng minh mô hình có tỷ lệ sửa thành công cao hơn. [30 ca ứng viên](e4-protocol.md) có trùng lặp về đích và tác động dự kiến với S2, chưa dùng làm tập đánh giá độc lập. |
| E4 bổ sung | [Hai ca Ledger](../docs/experiments/ledger-51613838538.md) tái hiện một lỗi thừa quyền và một lỗi thiếu quyền trên cụm. | [Cả hai bản vá theo quy tắc](../docs/experiments/ledger-rule-51629531285.md) đều khôi phục 12/12 quan hệ trên cụm. [Qwen3 4B](../docs/experiments/ledger-qwen.md) không có bản vá qua sàng lọc ở cả hai ca. Không gộp với ca phát triển hoặc suy rộng từ hai ca. |

## Ba ứng dụng và ba quy mô theo đề cương

Trang 7 của đề cương nêu ba mức Pod. Bảng tính theo số Pod ứng dụng, không cộng Pod hỗ trợ, thăm dò hay hệ thống. Mỗi ô có hai số cặp ghi theo thứ tự S1 rồi S2. Mỗi cặp gồm một lần chạy chiến lược chọn lọc và một lần toàn ma trận.

| Ứng dụng bị sửa | Nhỏ (10–15) | Vừa (25–35) | Lớn (50–80) |
|---|---|---|---|
| TeaStore | 12 Pod, 45 và 45 cặp | 32 Pod, 45 và 45 cặp | 57 Pod dự kiến, chưa đo |
| Online Boutique | 12 Pod, 45 và 45 cặp | 30 Pod, 45 và 45 cặp | 57 Pod dự kiến, chưa đo |
| Train Ticket rút gọn, riêng r110, đợt đảo thứ tự | 10 Pod, 2 cặp S2 | 25 Pod, 2 cặp S2 | 50 Pod, 2 cặp S2 |

[Tính theo ứng dụng](../docs/experiments/scale-by-application.json) từ [các đợt EC2](../docs/experiments/ec2-180/README.md) bằng `python -m scripts.scale_by_application local-scale.json` với PYTHONPATH gồm src và thư mục gốc. Mỗi ô EC2 gồm chín ca lặp năm lần cho từng phương án. Phân nhóm theo ứng dụng bị sửa, toàn ma trận vẫn đo cả hai ứng dụng. S1 và S2 dùng các đợt khác nhau.

| Ứng dụng | Quy mô | Lần thử toàn ma trận trong cặp S2 | Lần thử S2 | Giảm | Phát hiện cùng chiều |
|---|---|---:|---:|---:|---:|
| TeaStore | Nhỏ | 3.735 | 270 | 92,77% | 40/40 |
| TeaStore | Vừa | 21.285 | 1.890 | 91,12% | 40/40 |
| Online Boutique | Nhỏ | 3.735 | 90 | 97,59% | 40/40 |
| Online Boutique | Vừa | 21.285 | 270 | 98,73% | 40/40 |

Tỷ lệ giảm tính trên tổng số lần thử chính. Khi tăng số bản sao, tỷ lệ này giảm trên TeaStore và tăng trên Online Boutique. Cùng chọn hai quan hệ nhưng số cặp bản sao nguồn và đích khác nhau. Không dùng tỷ lệ này thay cho thời gian.

[Đợt đầu](../docs/experiments/ticket-scale.json) có một cặp mỗi mức. [Đợt bổ sung](../docs/experiments/ticket-job-times.md) có sáu cặp trên cùng cấu hình theo từng mức, một cặp cho mỗi thứ tự chạy. Chỉ tăng số bản sao giao diện, giữ năm Pod ứng dụng khác. Đã tách thời gian tạo cụm, triển khai, thăm dò, chạy lệnh và tác vụ ghép cặp theo tiêu chí trang 9 đề cương. Chưa đo riêng hai quy trình CI hoàn chỉnh. Chưa đo TeaStore và Online Boutique ở [quy mô lớn](../docs/experiments/s2-large-plan.md).

## Các bằng chứng bổ sung và giới hạn sử dụng

- **H1.** [Bốn cặp trên cùng các Pod](../docs/experiments/rq1-replay.md#so-sánh-ghép-cặp-trên-cùng-các-pod) kiểm tra ảnh hưởng của chính sách hỗ trợ. Các ca được chọn vì dự đoán có khác biệt. Không dùng chúng để thay nhãn 18 ca EC2 hoặc tăng cỡ mẫu độc lập.
- **H2.** Ước tính chi phí xác nhận sau đây chỉ áp dụng cho tập con ban đầu. [Phân tích 108 cặp](../docs/experiments/s2-coverage.md#chi-phí-xác-nhận-theo-từng-cặp) tách thời gian sàng lọc đã đo khỏi thời gian ước tính khi xác nhận. Trong mô hình, cả 12 ca đối chứng đều chậm hơn. Không dùng trung vị ước tính thay cho thời gian toàn quy trình trong giả thuyết ban đầu.
- **H3.** [NP-Guard đối chiếu bốn bản vá](../docs/experiments/rq3-sandbox.md#đối-chiếu-tĩnh-bốn-bản-vá-theo-nhóm-sai-lệch) trên hai đầu vào chung. Mỗi phương pháp có hai đề xuất. Phân tích tĩnh không xác nhận việc Kubernetes chấp nhận bản vá hoặc khả năng kết nối sau sửa.

## Đọc kết quả H2

[Phân bố và khoảng lấy mẫu lại theo ca](../docs/experiments/s2-coverage.md#phân-bố-mức-giảm-thời-gian-theo-ca) giữ nguyên năm vòng của từng ca nhỏ. Với S2, trung vị mức giảm thời gian chạy lệnh là 76,08% khi thay đổi TeaStore và 82,77% khi thay đổi Online Boutique. Ở quy mô vừa, [90 cặp qua năm vòng](../docs/experiments/s2-medium-final/README.md) được mô tả theo 12 đợt đo. Trung vị mức giảm thời gian từng đợt dao động từ 80,20% đến 93,87%.

Trong [mã lập kế hoạch](../src/netpolguard/probe_planner/planning.py), S1 mở rộng theo quan hệ phụ thuộc trong không gian tên. Đây là một phần của B1 dự kiến. S2 gần với B2 ở việc xét trực tiếp nguồn hoặc đích được chọn trước và sau thay đổi. Hai đợt đo riêng chưa cô lập được tác động của việc mở rộng phụ thuộc. Muốn so sánh trực tiếp, cần cùng cấu hình, cùng thay đổi và quy trình đo có kiểm soát cho cả ba chiến lược.

H2 yêu cầu trung vị giảm ít nhất 30% số lần thử, trung vị giảm thời gian lớn hơn 0 và độ bao phủ phát hiện giảm tối đa 5 điểm phần trăm. S1 trên TeaStore quy mô vừa giảm 24,74% số lần thử, dưới ngưỡng đầu tiên. Với S2, tính 100 × (1 − S2 / toàn ma trận) cho từng cặp rồi lấy trung vị theo ứng dụng và vòng đo. Mỗi dòng dưới đây gồm chín ca ở quy mô nhỏ. Các cột thời gian tính trên toàn bộ nhánh kiểm thử.

| Vòng | Ứng dụng bị sửa | Số cặp chạy toàn ma trận trước | Trung vị giảm số lần thử chính | Trung vị giảm thời gian | Khoảng giảm thời gian |
|---|---|---:|---:|---:|---:|
| [1](../docs/experiments/s2-small-r1/pairs.csv) | TeaStore | 5 | 92,77% | 76,19% | 75,67–78,97% |
| 1 | Online Boutique | 4 | 97,59% | 82,79% | 82,16–83,81% |
| [2](../docs/experiments/s2-small-r23/pairs-r2.csv) | TeaStore | 4 | 92,77% | 76,01% | 75,80–78,95% |
| 2 | Online Boutique | 5 | 97,59% | 82,85% | 82,45–83,66% |
| [3](../docs/experiments/s2-small-r23/pairs-r3.csv) | TeaStore | 5 | 92,77% | 76,20% | 75,72–79,40% |
| 3 | Online Boutique | 4 | 97,59% | 82,86% | 82,33–83,80% |
| [4](../docs/experiments/s2-small-r45/pairs-r4.csv) | TeaStore | 4 | 92,77% | 76,00% | 75,50–78,96% |
| 4 | Online Boutique | 5 | 97,59% | 82,70% | 82,23–83,63% |
| [5](../docs/experiments/s2-small-r45/pairs-r5.csv) | TeaStore | 5 | 92,77% | 76,20% | 75,68–78,46% |
| 5 | Online Boutique | 4 | 97,59% | 82,48% | 82,23–83,62% |

Trung vị của 18 cặp trong từng vòng lần lượt là 80,57%, 80,70%, 80,86%, 80,59% và 80,35%. Cả năm giá trị đều nằm giữa hai khoảng quan sát của hai ứng dụng. Khi dự kiến thời gian cho một ứng dụng, nên dùng dòng tương ứng trong bảng.

Để đánh giá độ lặp lại, với mỗi mã ca, lấy mức giảm thời gian lớn nhất trừ mức nhỏ nhất qua năm vòng. Trung vị của chín độ chênh ở TeaStore là 0,58 điểm phần trăm, lớn nhất 0,94. Ở Online Boutique, hai giá trị lần lượt là 0,54 và 0,72 điểm phần trăm. Đây là mức dao động quan sát được trên cùng bộ ca. Chưa thể tách riêng ảnh hưởng của thứ tự chạy và điều kiện máy.

Trong từng vòng, S2 ghi nhận đúng chiều cả 16 sai lệch của toàn ma trận và không báo sai lệch ở hai ca đối chứng. Mỗi lần S2 chỉ kiểm tra 2/48 quan hệ. 46 quan hệ còn lại chưa được S2 quan sát. Năm lần lặp giúp kiểm tra tính nhất quán nhưng chưa đủ để bảo đảm mức mất phát hiện không vượt 5 điểm phần trăm trên các thay đổi khác.

Ở quy mô vừa, S2 dùng [2.160/42.570 lần thử chính qua năm vòng](../docs/experiments/s2-medium-final/pairs.csv), giảm 94,93% tính trên tổng số lần thử. Không dùng tỷ lệ này thay cho trung vị của từng cặp. Trong [18 ca ghép theo thứ tự chạy](../docs/experiments/s2-matched-r1.csv), S2 tốn nhiều giây hơn ở quy mô vừa, đồng thời tiết kiệm tỷ lệ thời gian cao hơn so với toàn ma trận. Loại máy cũng thay đổi nên chưa thể tách riêng ảnh hưởng của số bản sao.

[Đối chiếu với NP-Guard](../docs/experiments/npguard-comparison.md) ở vòng 1 của từng quy mô cho cùng tập sai lệch và cùng chiều trong 18 ca trên 47 quan hệ so sánh được. Phép đối chiếu loại quan hệ tự kết nối r008 của TeaStore. Kết quả này chưa cho thấy thăm dò phát hiện thêm lỗi so với phân tích tĩnh. [Xác nhận ngoại lệ](rq1-reference.md) được ghi riêng. RQ2 đo chi phí khi vẫn cần bằng chứng kết nối thực tế.

### Phạm vi kiểm chứng trên Train Ticket

Trong [204 thay đổi cấu hình](../docs/experiments/npguard-ticket.csv), đếm số quan hệ mà NP-Guard dự đoán sai lệch so với từng TAM. Hai hàng dùng cùng 204 thay đổi. Mỗi quan hệ đã khai báo xuất hiện đúng một lần trong tập sai lệch dự đoán của TAM tương ứng.

| TAM | Ca không có sai lệch | Ca có một quan hệ sai lệch | Ca có từ hai đến 11 quan hệ sai lệch | Quan hệ thiếu quyền | Quan hệ thừa quyền |
|---|---:|---:|---:|---:|---:|
| Gốc, 216 quan hệ | 75 | 105 | 24 | 148 | 68 |
| Đề xuất, 225 quan hệ | 70 | 109 | 25 | 157 | 68 |

[Tái lập](../scripts/ticket_coverage.py) bằng `python -m scripts.ticket_coverage` với PYTHONPATH gồm src và thư mục gốc. Công cụ đối chiếu mã băm TAM, đích, loại thay đổi và mã băm cấu hình sau sửa với bộ ca đã lưu. Chiều dự đoán phải phù hợp với kỳ vọng cho phép hoặc từ chối.

Các dự đoán tĩnh trên 204 thay đổi chưa được đo toàn bộ. [Đợt đầu](../docs/experiments/replica-demand.md) dừng trước khi tạo ứng dụng đầy đủ. Các đợt sau dùng cấu hình rút gọn. Trong nhóm 1, cả toàn ma trận và S2 ghi nhận đủ 11 quan hệ thiếu quyền tại ts-station-service ở cả hai thứ tự đo. Kết quả này chỉ áp dụng cho ca đã chọn.

| Nhóm thử | Cặp đo | Phạm vi được kiểm chứng |
|---|---:|---|
| [Cấu hình rút gọn](../docs/experiments/ticket-archive-index.csv) | 34 | Toàn ma trận đã đo 216 mã qua nhiều cấu hình. S2 từng chọn 57 mã. Có 42 mã sai lệch, gồm 8 mã thừa quyền đều từ nguồn ngoài. |
| [Xác nhận tự động](../docs/experiments/ticket-confirmation-orders.json) | 6 | Ba ca, mỗi ca hai thứ tự. Tổng thời gian tăng 5,31% do hai ca đối chứng cần đo thêm toàn ma trận. |
| [Cách ly hai dịch vụ](../docs/experiments/ticket-isolation.json) | 2 | Hai chiều truy cập được khai báo riêng cho thử nghiệm. Không bổ sung vào TAM gốc. |
| [Vị trí Pod](../docs/experiments/ticket-placement.json) | 2 | Cùng ca r023 trên cùng nút và khác nút trong kind. Các nút dùng chung máy chủ. |
| [Tăng số bản sao, đợt đầu](../docs/experiments/ticket-scale-times.json) | 3 | Cùng ca r110 với 10, 25 và 50 Pod ứng dụng. Mỗi mức một cặp. Sáu cặp [đo bổ sung](../docs/experiments/ticket-job-times.md) lưu ở gói riêng, ngoài tổng 47 cặp dưới đây. |

Tổng 47 cặp là số lượt ghép, không phải 47 lỗi độc lập. Không gộp các nhóm để tính độ chính xác hoặc mức giảm thời gian chung. Gói lưu cục bộ có SHA-256 `37ec3bf9443ed5d4219617e553ae93b12639d91fe07059af0e955fcf190005ce`. Trong môi trường Python của dự án với src và thư mục gốc trên PYTHONPATH, có thể kiểm tra từ ZIP mà không cần truy cập cụm. Giữ tệp đầu ra ở đường dẫn mới.

~~~powershell
python -m scripts.replay_ticket_series ../../NetPolGuard-TrainTicket-47pairs-a47ae028.zip replay47.json
~~~

[240 tổ hợp sửa hai chính sách](../docs/experiments/rq2-paired.md) và [thử nghiệm đổi tên, tách không gian tên](../docs/experiments/rq2-synthetic.md) kiểm tra cách chọn quan hệ ngoài hai đích đã đo. Cần tiếp tục đo trên các đích khác để đánh giá khả năng áp dụng. Không cộng các phép tính ngoại tuyến vào số ca đo thực tế.

## Đối chiếu phiếu RQ1 theo quy trình ban đầu

Phần dưới chỉ dùng để tái lập phân tích hai phiếu. Trạng thái chờ là của quy trình cũ. Kết luận trên 18 ca EC2 dùng [quy trình điều chỉnh](rq1-reference.md).

Mỗi người đọc nhận một [gói phiếu riêng](rq1-review.md). Dùng thư mục phản hồi riêng cho mỗi người. Giữ bản gốc và mã băm của phản hồi, không sửa trực tiếp phiếu để hai bên khớp nhau. Sau khi nhận đủ hai bộ, từ gốc kho mã chạy với các đường dẫn tương ứng.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.compare_scale_reviews ../../NetPolGuard-RQ1-review phan-hoi-1 phan-hoi-2 doi-chieu.json
~~~

Mỗi ứng dụng có số ô đồng thuận (agreed), danh sách cần xử lý (unresolved), cờ rà soát (flags) và mã băm phản hồi (responseHashes). Tổng số ô đồng thuận và chưa giải quyết phải bằng 189 cho TeaStore và 243 cho Online Boutique. Mỗi ô chỉ tính một lần dù cả hai phiếu cùng sai chiều.

Nếu TAM yêu cầu cho phép, sai lệch chỉ có thể là thiếu quyền. Nếu TAM yêu cầu từ chối, sai lệch chỉ có thể là thừa quyền. Khi gặp nhãn trái với hướng này, công cụ ghi cờ direction, giữ cả hai câu trả lời và chỉ ra phiếu cần kiểm tra trong incompatible. Chiều hợp lệ chưa chứng minh chính sách thực sự gây sai lệch. Hai người cần đối chiếu lập luận về chính sách và ghi nhận cách giải quyết bất đồng. Nếu đã xem kết quả trước khi điền, phải khai báo mức tiếp xúc. Trạng thái vẫn là pending và evaluationEligible vẫn là false cho đến khi người phụ trách xem xét độc lập.

## Tính lại RQ1 khi nhận đủ hai bộ phiếu

Chỉ thực hiện sau khi hai người đã gửi riêng từng bộ phiếu. Mỗi thư mục phản hồi chứa teastore.json và online-boutique.json. Giữ nguyên các tệp gốc. Dùng thư mục bộ đề có cả forms và inputs. Tham số thứ tư là thư mục chứa các đợt EC2 đã giải nén.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.compare_scale_reviews ../../NetPolGuard-RQ1-Phieu-1712 phan-hoi-1 phan-hoi-2 doi-chieu-moi.json
python -m scripts.replay_rq1_reviews ../../NetPolGuard-RQ1-Phieu-1712 phan-hoi-1 phan-hoi-2 ../reconcile-main/results rq1-cho-duyet.json
~~~

Lệnh thứ hai kiểm tra lại hai bộ phiếu và dừng nếu có ô thiếu, bất đồng hoặc cờ cần xem xét. Nếu người đọc đã tiếp xúc với nhãn dự kiến, giữ nguyên khai báo và báo cáo giới hạn này. Không xóa cờ để chạy lệnh. Trường hợp cần phân xử phải lưu quyết định và lý do riêng. Khi không cung cấp phiếu phân xử, công cụ chỉ tính cho trường hợp đồng thuận hoàn toàn và không có cờ.

Mỗi cặp gồm mã ứng dụng và mã băm bộ chính sách sau thay đổi liên kết phiếu với dữ liệu đã lưu. Chương trình kiểm tra lại thống kê cũ bằng nhãn sơ bộ trước khi tổng hợp kết quả theo phiếu. 432 ô là 9 × 21 của TeaStore và 9 × 27 của Online Boutique. Các ô thuộc ứng dụng còn lại trong mỗi lượt vẫn dùng giả định không thay đổi quyền. Vì vậy không mô tả toàn bộ 8.640 lượt quan hệ là 8.640 nhãn do người đọc xác nhận.

Kết quả mới lưu mã băm từng phản hồi và luôn có decision=pending, evaluationEligible=false. Sự đồng thuận không chứng minh người đọc làm việc độc lập. Người phụ trách cần kiểm tra cách thu phiếu và lập luận trước khi công bố. Không đưa kết quả cho người đọc khi chưa kết thúc quá trình thu phiếu.

Kiểm tra kỹ thuật ngày 18/12/2026 dùng lại chính nhãn sơ bộ trong kho ở cả hai đường tính. Sau khi bỏ qua tên nguồn nhãn, kết quả của 360 OAM trùng với [bảng sơ bộ](../docs/experiments/rq1-replay.json). Kiểm thử xử lý phiếu dùng dữ liệu giả lập trong thư mục tạm. Chưa có phiếu thực tế được chấm qua bước này.

### Khi hai người đánh giá khác nhau về một quan hệ

Sau khi đã lưu hai bộ trả lời độc lập và bản đối chiếu, dùng lệnh sau để tạo phiếu chỉ chứa các ô bất đồng. Lệnh này không đọc OAM hay nhãn sơ bộ.

~~~powershell
python -m scripts.compare_scale_reviews ../../NetPolGuard-RQ1-Phieu-1712 phan-hoi-1 phan-hoi-2 phan-xu-trong.json --worksheet
Copy-Item phan-xu-trong.json phan-xu-da-ghi.json
~~~

Người phụ trách ghi tên người tham gia phân xử vào resolvedBy và thời điểm vào resolvedAt. Với từng ô, đọc lại chính sách sau thay đổi, nhãn nguồn và đích, cổng và quyền mong muốn. Ghi nhãn đã thống nhất vào resolvedLabel và lý do vào reasoning. Giữ nguyên thứ tự các dòng, thông tin gốc và mã băm. Nếu chưa thống nhất thì để trống và chưa tính lại. Không dùng kết quả thăm dò để chọn đáp án.

Chỉ áp dụng khi hai câu trả lời đều đủ và phù hợp với chiều quyền trong TAM. Nếu có cờ về tiếp xúc trước với nhãn, bất đồng về loại lỗi, thiếu căn cứ hay chính sách không hợp lệ, giữ hồ sơ riêng để xem xét. Không ép chọn nhãn nhằm hoàn thành bảng.

~~~powershell
python -m scripts.replay_rq1_reviews ../../NetPolGuard-RQ1-Phieu-1712 phan-hoi-1 phan-hoi-2 ../reconcile-main/results rq1-sau-phan-xu.json --resolution phan-xu-da-ghi.json
~~~

Bảng kết quả giữ riêng số ô đồng thuận ban đầu (agreed) và số ô đã phân xử (resolved). Lưu phiếu phân xử cùng hai bộ phản hồi và kết quả. Trường resolutionDigest là mã băm nội dung JSON đã chuẩn hóa. Mọi thay đổi ở tệp phản hồi gốc làm mất liên kết với phiếu phân xử cũ. Công cụ không xác nhận chất lượng lập luận hoặc tự duyệt nhãn. Hồ sơ cá nhân lưu ngoài Git.
