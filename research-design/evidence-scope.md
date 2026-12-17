# Đối chiếu thiết kế và bằng chứng thực nghiệm

Ngày 17/12/2026. Dùng [thiết kế chi tiết](research-design-details-2026-09-28.md), đặc biệt các giả thuyết H1–H3 và kế hoạch ở mục 8. Các ngưỡng và cỡ mẫu ban đầu được giữ nguyên để người đọc thấy mức độ đáp ứng. Các kết quả dưới đây thuộc giai đoạn khảo sát.

## Vì sao cần cả phân tích cấu hình và đo trên cụm?

Khi nhận hai phiên bản cấu hình, NetPolGuard chọn các quan hệ cần thử trước khi có kết quả kết nối. Bước này có thể chạy ngoại tuyến. Sau khi triển khai, Pod thăm dò mới tạo dữ liệu quan sát để so với TAM. Nếu chỉ có kế hoạch, nhóm có thể tính số cặp Pod dự kiến nhưng chưa biết chính sách đã có hiệu lực hay một kết nối có thực sự bị chặn. [Ma trận công trình liên quan](../literature/related-work-matrix.md) trình bày phạm vi đối chiếu với nghiên cứu trước.

## Mức đáp ứng từng thí nghiệm

| Mục | Bằng chứng hiện có | Giới hạn khi kết luận |
|---|---|---|
| E1, H1 | [18 ca trên hai ứng dụng](../docs/experiments/rq1-replay.md). Mỗi ca chạy năm lần ở từng quy mô. Cả 16 tổ hợp có sai lệch đều được nhận diện đúng chiều qua các lượt. | Chỉ bốn quan hệ có sai lệch. Hai lượt đọc nhãn độc lập còn thiếu. Chưa dùng điểm số sơ bộ để xác nhận ngưỡng độ chính xác và độ bao phủ 0,95 hoặc tỷ lệ dương tính giả 0,05. |
| E2, H2 | [S1](../docs/experiments/ec2-case-statistics.md) có 180 cặp. [S2](../docs/experiments/s2-small-r1/README.md) có 90 cặp ở quy mô nhỏ, gồm 18 ca lặp lại qua [năm vòng](../docs/experiments/s2-small-r45/README.md). Mỗi cặp có một lần đo toàn ma trận làm mốc. | Kế hoạch nghiên cứu đặt mục tiêu 10 lần lặp cặp cho từng cấu hình. Lịch triển khai chỉ có 5. Hai quy mô là hai cấu hình khác nhau. Hoàn tất lịch 5 vòng vẫn chưa đủ 10 lần lặp. |
| E3 | [Hai phiên GitHub Actions](../docs/experiments/ci-history.md) được khởi chạy thủ công, trong đó một phiên kiểm tra mã của yêu cầu hợp nhất. | Chưa đủ ba lần cho từng tình huống. Không dùng thời gian chạy nhánh thăm dò để đại diện cho toàn quy trình CI. |
| E4, H3 | [Hai ca phát triển](../docs/experiments/rq3-history.md) có kết quả của cả hai phương pháp. Hai ca ứng dụng lớn hơn chỉ có kết quả theo quy tắc. | Chưa chứng minh mô hình có tỷ lệ sửa thành công cao hơn. [30 ca ứng viên](e4-protocol.md) có trùng lặp về đích và tác động dự kiến với S2, chưa dùng làm tập đánh giá độc lập. |

## Đọc kết quả H2

Trong [mã lập kế hoạch](../src/netpolguard/probe_planner/planning.py), S1 mở rộng theo quan hệ phụ thuộc trong không gian tên. Đây là một phần của B1 dự kiến. S2 gần với B2 ở việc xét trực tiếp nguồn hoặc đích được chọn trước và sau thay đổi. Hai đợt đo riêng chưa cô lập được tác động của việc mở rộng phụ thuộc. Muốn so sánh trực tiếp, cần cùng cấu hình, cùng thay đổi và quy trình đo có kiểm soát cho cả ba chiến lược.

H2 yêu cầu trung vị giảm ít nhất 30% số lần thử, trung vị giảm thời gian lớn hơn 0 và độ bao phủ phát hiện giảm tối đa 5 điểm phần trăm. S1 trên TeaStore quy mô vừa giảm 24,74% số lần thử, dưới ngưỡng đầu tiên. Với S2, tính 100 × (1 − S2 / toàn ma trận) cho từng cặp rồi lấy trung vị theo ứng dụng và vòng đo. Mỗi dòng dưới đây gồm chín ca. Các cột thời gian tính trên toàn bộ nhánh kiểm thử.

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

[Đối chiếu với NP-Guard](../docs/experiments/npguard-comparison.md) trên vòng 1 cho cùng tập sai lệch và cùng chiều trong 18 ca trên 47 quan hệ so sánh được. Phép đối chiếu loại quan hệ tự kết nối r008 của TeaStore. Kết quả này chưa cho thấy thăm dò phát hiện thêm lỗi so với phân tích tĩnh và chưa thay thế việc xác nhận nhãn độc lập cho RQ1. RQ2 đo chi phí khi vẫn cần bằng chứng kết nối thực tế.

[240 tổ hợp sửa hai chính sách](../docs/experiments/rq2-paired.md) và [thử nghiệm đổi tên, tách không gian tên](../docs/experiments/rq2-synthetic.md) kiểm tra cách chọn quan hệ ngoài hai đích đã đo. Cần tiếp tục đo trên các đích khác để đánh giá khả năng áp dụng. Không cộng các phép tính ngoại tuyến vào số ca đo thực tế.

## Đối chiếu phiếu RQ1

Mỗi người đọc nhận một [gói phiếu riêng](rq1-review.md). Dùng thư mục phản hồi riêng cho mỗi người. Giữ bản gốc và mã băm của phản hồi, không sửa trực tiếp phiếu để hai bên khớp nhau. Sau khi nhận đủ hai bộ, từ gốc kho mã chạy với các đường dẫn tương ứng.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.compare_scale_reviews ../../NetPolGuard-RQ1-review phan-hoi-1 phan-hoi-2 doi-chieu.json
~~~

Mỗi ứng dụng có số ô đồng thuận (agreed), danh sách cần xử lý (unresolved), cờ rà soát (flags) và mã băm phản hồi (responseHashes). Tổng số ô đồng thuận và chưa giải quyết phải bằng 189 cho TeaStore và 243 cho Online Boutique. Mỗi ô chỉ tính một lần dù cả hai phiếu cùng sai chiều.

Nếu TAM yêu cầu cho phép, sai lệch chỉ có thể là thiếu quyền. Nếu TAM yêu cầu từ chối, sai lệch chỉ có thể là thừa quyền. Khi gặp nhãn trái với hướng này, công cụ ghi cờ direction, giữ cả hai câu trả lời và chỉ ra phiếu cần kiểm tra trong incompatible. Chiều hợp lệ chưa chứng minh chính sách thực sự gây sai lệch. Hai người cần đối chiếu lập luận về chính sách và ghi nhận cách giải quyết bất đồng. Nếu đã xem kết quả trước khi điền, phải khai báo mức tiếp xúc. Trạng thái vẫn là pending và evaluationEligible vẫn là false cho đến khi người phụ trách xem xét độc lập.
