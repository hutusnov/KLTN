# Kết luận và hướng phát triển

## Kết quả đạt được

Khóa luận xây dựng NetPolGuard để kiểm tra liệu các kết nối trong cụm Kubernetes có còn phù hợp với yêu cầu của ứng dụng sau khi chính sách mạng thay đổi. Người phát triển khai báo các kết nối cần cho phép hoặc từ chối trong ma trận truy cập mục tiêu (TAM). NetPolGuard tạo các Pod thăm dò, ghi nhận kết nối thực tế trong ma trận truy cập quan sát (OAM) và đối chiếu hai ma trận. Cách tách yêu cầu khỏi cấu hình đang triển khai giúp nhóm phát hiện cả trường hợp chính sách cho phép quá mức và trường hợp chính sách chặn kết nối cần thiết.

### RQ1. Độ chính xác khi phát hiện sai lệch

Trên TeaStore và Online Boutique, nhóm đánh giá 18 ca, gồm 16 ca gây sai lệch và hai ca giữ nguyên quyền truy cập. Mỗi ca được lặp năm lần ở mỗi quy mô nhỏ và vừa. Kết quả kiểm tra toàn ma trận ghi nhận đúng chiều cả 160 lượt có sai lệch và không phát cảnh báo trong 8.480 lượt dự kiến khớp. Độ chính xác của cảnh báo, độ bao phủ phát hiện và điểm F1 đều đạt 100%, tỷ lệ dương tính giả bằng 0% trên bộ ca này.

Các lần lặp giúp đánh giá tính ổn định của phép đo. Cả 160 lượt có sai lệch chỉ xuất phát từ 16 tổ hợp ca và quan hệ, tập trung ở bốn quan hệ kết nối. Nhóm sử dụng nhãn đã xác định trước phép đo, sau đó đối chiếu với chính sách và công cụ NP-Guard. Nhóm xác nhận thủ công quan hệ r008 của TeaStore do công cụ đối chiếu loại kết nối giữa các Pod cùng thành phần. Kết quả chưa cho thấy thăm dò phát hiện thêm lỗi so với phân tích tĩnh trên phần dữ liệu hai phương pháp cùng đánh giá.

### RQ2. Chi phí kiểm thử và khả năng bỏ sót

Hiệu quả phụ thuộc vào cách chọn quan hệ cần thăm dò. Khi mở rộng phạm vi theo quan hệ phụ thuộc trong không gian tên (S1), số lần thử trên TeaStore quy mô vừa giảm 24,74%, thấp hơn ngưỡng 30% đặt ra ban đầu. Khi xét trực tiếp các nguồn hoặc đích được chính sách lựa chọn trước và sau thay đổi (S2), nhóm thu được kết quả sau trên 180 cặp đo riêng.

| Quy mô | Số cặp | Lần thử kết nối chính, toàn ma trận → S2 | Lượt tạo Pod thăm dò, toàn ma trận → S2 | Sai lệch phát hiện đúng chiều so với toàn ma trận |
|---|---:|---:|---:|---:|
| Nhỏ | 90 | 7.470 → 360 | 1.710 → 315 | 80/80 |
| Vừa | 90 | 42.570 → 2.160 | 4.050 → 495 | 80/80 |

Ở quy mô nhỏ, trung vị mức giảm thời gian chạy lệnh theo từng cặp là 76,08% khi thay đổi TeaStore và 82,77% khi thay đổi Online Boutique. Ở quy mô vừa, trung vị của từng đợt đo nằm trong khoảng 80,20% đến 93,87%. Các tỷ lệ này mô tả bước kiểm thử sau thay đổi. Thời gian triển khai, kiểm tra điều kiện ban đầu và khôi phục cũng ảnh hưởng đến thời gian chờ của người sử dụng.

Trong mỗi cặp, S2 chỉ kiểm tra hai trong 48 quan hệ. Khi phát hiện sai lệch, nhóm có thể sử dụng kết quả này để cảnh báo sớm. Khi không có cảnh báo, 46 quan hệ chưa đo vẫn chưa có bằng chứng về kết nối thực tế. Vì vậy, nếu yêu cầu nghiệm thu là xác nhận toàn bộ TAM, hệ thống cần kiểm tra bổ sung trước khi kết luận đạt. Chưa đủ bằng chứng để bảo đảm mức suy giảm khả năng phát hiện luôn nằm trong giới hạn năm điểm phần trăm đối với các thay đổi khác.

### Phạm vi áp dụng ngoài hai ứng dụng chính

Trong [20 lần chạy trên hai cách bố trí](../docs/experiments/rq2-synthetic.md), mỗi kịch bản cho cùng tập quan hệ được chọn và cùng phân loại ở hai bố trí. Ở 14 lượt chỉ thay đổi chính sách, S2 dùng 80 thay cho 126 phép thử và nhận ra đúng chiều cả 42 lượt sai lệch. Các lần lặp theo bố trí không phải 20 dạng lỗi khác nhau.

[Relay](../docs/experiments/relay.md) dùng tên, nhãn và cổng khác bộ mẫu. Cả hai cách nhận ra kết nối mở nhầm của viewer tới TCP 7312 và kết nối bị chặn nhầm của indexer tới TCP 7313 trong hai ca riêng. Cả chín quan hệ đều đi tới một đích nên S2 vẫn thử đủ chín lần mỗi ca. Khi chỉ một phần nhỏ quan hệ liên quan đến thay đổi, S2 có thể tiết kiệm nhiều lần thử hơn. Số Pod riêng lẻ chưa đủ để dự đoán mức tiết kiệm.

[Ledger](../docs/experiments/ledger-partial.md) cho thấy kết quả đạt hoặc không đạt của một lượt chưa phản ánh đầy đủ số lỗi được tìm thấy. Khi có hai lỗi đồng thời, cả hai chiến lược đều tìm được hai lỗi nếu khai báo đủ thay đổi. Nếu chỉ khai báo một trong hai, S2 vẫn báo không đạt nhưng bỏ sót lỗi còn lại. Nên dùng toàn ma trận khi không xác định được đầy đủ thay đổi hoặc cần xác nhận mọi quan hệ.

### RQ3. Hỗ trợ khắc phục sai lệch

Trên hai ca thiếu quyền đã dùng trong quá trình phát triển, cả phương pháp dựa trên quy tắc và mô hình Qwen3 đều tạo được bản vá được Kubernetes chấp nhận. Sau khi áp dụng từng bản vá trong môi trường cô lập, toàn bộ 21 quan hệ của TeaStore và 27 quan hệ của Online Boutique đều khớp với yêu cầu tương ứng. Hai phương pháp cùng đạt 2/2 ca, nên chưa có bằng chứng cho thấy mô hình tạo bản vá thành công thường xuyên hơn.

Kiểm tra bổ sung cho thấy năm kết nối ngoài TAM của TeaStore và chín kết nối ngoài TAM của Online Boutique vẫn bị chặn. Các kết nối này đã bị chặn từ khi đưa lỗi vào chính sách. Người phụ trách ứng dụng cần xác định kết nối nào phải được duy trì trước khi chấp thuận bản vá.

Trên Train Ticket, phạm vi khai báo ảnh hưởng trực tiếp đến kết luận về bản vá. Trong ca price-peer, nhóm dịch vụ thử nghiệm chỉ khai báo một trong hai nguồn cần truy cập dịch vụ tính giá qua TCP 16579. Khi đối chiếu bản vá theo quy tắc với ma trận đầy đủ gồm 216 quan hệ, NP-Guard dự đoán nguồn thứ nhất được khôi phục nhưng nguồn thứ hai vẫn bị chặn. Sai lệch thứ hai đã có từ trước khi sửa. Kết quả phân tích tĩnh này cho thấy cần kiểm tra cả các nguồn dùng chung dịch vụ đích trước khi chấp thuận bản vá.

Theo [kết quả từng giai đoạn](../docs/experiments/rq3-stages.md), trên bốn ca [Ledger](../docs/experiments/ledger-outcomes.md) và [Relay](../docs/experiments/relay.md), phương pháp theo quy tắc và [Gemini](../docs/experiments/gemini-verified.md) đều đạt 4/4. Qwen2.5-Coder 1.5B có bốn đề xuất bị loại trước khi gửi tới Kubernetes. Qwen3 nguyên bản đạt 2/4, đều ở Relay. Khi nhắc lại đích và truy xuất hai ghi chú, Qwen3 đạt 1/2 trên mỗi cấu hình. Số ca đạt giữ nguyên nhưng thay đổi theo từng ca. Chưa đủ căn cứ kết luận truy xuất cải thiện tỷ lệ sửa thành công. Tính cả đề xuất bị loại trước khi triển khai trong mẫu số. Chỉ tính đạt nếu Kubernetes chấp nhận, lỗi đích biến mất và toàn bộ TAM khớp sau sửa.

Bốn lượt Gemini chỉ có ba chính sách sau sửa khác nhau. [Thử nghiệm duyệt mã](../docs/experiments/gemini-review.md) kiểm tra gợi ý trong kho Git cục bộ và từ chối khi phiên bản mã thay đổi. Chưa xác nhận thao tác đăng gợi ý trực tiếp lên GitHub trong thử nghiệm này.

## Hạn chế và hướng phát triển

Kết quả phụ thuộc vào tính đầy đủ của TAM và mức độ đại diện của Pod thăm dò. [Đối chứng trên ứng dụng tự dựng](../docs/experiments/source-price-51554546970.md) cho kết quả khớp ở 24/24 khoảng quan sát. Tuy nhiên, chỉ 16/72 lần thử của Pod thăm dò có thời gian giao với phép thử trực tiếp nằm trọn trong cùng khoảng. Cần kiểm chứng thêm trên ứng dụng thực tế.

Sau ba cặp đầu tiên, nhóm [đo thêm sáu cặp](../docs/experiments/ticket-job-times.md) theo cả hai thứ tự ở 10, 25 và 50 Pod. Ở mức 50 Pod, thời gian lệnh giảm 51,48–54,34%. Chỉ tăng số bản sao giao diện trên một phần Train Ticket và dùng một lỗi. Không suy rộng kết quả cho toàn ứng dụng.

[Cụm nhiều nút](../docs/experiments/vm-placement-extension.md) đã có tám cặp bổ sung, gồm bốn lượt thừa quyền được phát hiện đúng chiều và bốn đối chứng không cảnh báo. [Khảo sát 57 Pod mỗi ứng dụng](../docs/experiments/large-progress.md) trình bày riêng từng cấu hình bộ nhớ. Không gộp các đợt này vào 180 cặp S2 nhỏ và vừa. Cần tách thêm thời gian toàn quy trình CI cho từng chiến lược.

## Hồ sơ đối chiếu khi biên tập

- [Nhãn RQ1 và phạm vi xác nhận](rq1-reference.md), [kết quả theo nhóm lỗi](../docs/experiments/rq1-replay.md).
- [S1 theo ứng dụng](../docs/experiments/ec2-case-statistics.md), [thời gian S2 quy mô nhỏ](../docs/experiments/s2-coverage.md), [năm vòng quy mô vừa](../docs/experiments/s2-medium-final/README.md), [số lượt tạo Pod](../docs/experiments/s2-probe-cost.csv).
- [Phạm vi Train Ticket](../docs/experiments/train-ticket-pilot.md), [bốn lần kiểm chứng bản vá](../docs/experiments/rq3-isolated.md).
- [Phạm vi xác minh bản vá Train Ticket](../docs/experiments/rq3-ticket-scope.json), [bốn ca đã thử trên cụm](../docs/experiments/ticket-rule.md).
