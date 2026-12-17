# Đối chiếu thiết kế và bằng chứng thực nghiệm

Ngày 17/12/2026. Dùng [thiết kế chi tiết](research-design-details-2026-09-28.md), đặc biệt các giả thuyết H1–H3 và kế hoạch ở mục 8. Các ngưỡng và cỡ mẫu ban đầu được giữ nguyên để người đọc thấy mức độ đáp ứng. Các kết quả dưới đây thuộc giai đoạn khảo sát.

## Vì sao cần cả phân tích cấu hình và đo trên cụm?

Khi nhận hai phiên bản cấu hình, NetPolGuard chọn các quan hệ cần thử trước khi có kết quả kết nối. Bước này có thể chạy ngoại tuyến. Sau khi triển khai, Pod thăm dò mới tạo dữ liệu quan sát để so với TAM. Nếu chỉ có kế hoạch, nhóm có thể tính số cặp Pod dự kiến nhưng chưa biết chính sách đã có hiệu lực hay một kết nối có thực sự bị chặn. [Ma trận công trình liên quan](../literature/related-work-matrix.md) trình bày phạm vi đối chiếu với nghiên cứu trước.

## Mức đáp ứng từng thí nghiệm

| Mục | Bằng chứng hiện có | Giới hạn khi kết luận |
|---|---|---|
| E1, H1 | [18 ca trên hai ứng dụng](../docs/experiments/rq1-replay.md). Mỗi ca chạy năm lần ở từng quy mô. Cả 16 tổ hợp có sai lệch đều được nhận diện đúng chiều qua các lượt. | Chỉ bốn quan hệ có sai lệch. Hai lượt đọc nhãn độc lập còn thiếu. Chưa dùng điểm số sơ bộ để xác nhận ngưỡng độ chính xác và độ bao phủ 0,95 hoặc tỷ lệ dương tính giả 0,05. |
| E2, H2 | [S1](../docs/experiments/ec2-case-statistics.md) có 180 cặp. [S2](../docs/experiments/s2-small-r1/README.md) có 18 cặp riêng ở quy mô nhỏ. Mỗi cặp có một lần đo toàn ma trận làm mốc. | Kế hoạch nghiên cứu đặt mục tiêu 10 lần lặp cặp cho từng cấu hình. Lịch triển khai chỉ có 5. Hai quy mô là hai cấu hình khác nhau. Hoàn tất lịch 5 vòng vẫn chưa đủ 10 lần lặp. |
| E3 | [Hai phiên GitHub Actions](../docs/experiments/ci-history.md) được khởi chạy thủ công, trong đó một phiên kiểm tra mã của yêu cầu hợp nhất. | Chưa đủ ba lần cho từng tình huống. Không dùng thời gian chạy nhánh thăm dò để đại diện cho toàn quy trình CI. |
| E4, H3 | [Hai ca phát triển](../docs/experiments/rq3-history.md) có kết quả của cả hai phương pháp. Hai ca ứng dụng lớn hơn chỉ có kết quả theo quy tắc. | Chưa chứng minh mô hình có tỷ lệ sửa thành công cao hơn. [30 ca ứng viên](e4-protocol.md) có trùng lặp về đích và tác động dự kiến với S2, chưa dùng làm tập đánh giá độc lập. |

## Đọc kết quả H2

Trong [mã lập kế hoạch](../src/netpolguard/probe_planner/planning.py), S1 mở rộng theo quan hệ phụ thuộc trong không gian tên. Đây là một phần của B1 dự kiến. S2 gần với B2 ở việc xét trực tiếp nguồn hoặc đích được chọn trước và sau thay đổi. Hai đợt đo riêng chưa cô lập được tác động của việc mở rộng phụ thuộc. Muốn so sánh trực tiếp, cần cùng cấu hình, cùng thay đổi và quy trình đo có kiểm soát cho cả ba chiến lược.

H2 yêu cầu trung vị giảm ít nhất 30% số lần thử, trung vị giảm thời gian lớn hơn 0 và độ bao phủ phát hiện giảm tối đa 5 điểm phần trăm. S1 trên TeaStore quy mô vừa giảm 24,74% số lần thử, dưới ngưỡng đầu tiên. Với S2, tính từ [18 cặp vòng đầu](../docs/experiments/s2-small-r1/pairs.csv), lấy 100 × (1 − S2 / toàn ma trận) cho từng cặp rồi tính riêng theo ứng dụng.

| Ứng dụng bị sửa | Số cặp | Trung vị giảm số lần thử chính | Trung vị giảm thời gian toàn nhánh | Mức giảm thời gian nhỏ nhất đến lớn nhất |
|---|---:|---:|---:|---:|
| TeaStore | 9 | 92,77% | 76,19% | 75,67–78,97% |
| Online Boutique | 9 | 97,59% | 82,79% | 82,16–83,81% |

Trung vị gộp 80,57% nằm giữa hai khoảng quan sát do mỗi ứng dụng có chín cặp. Nên trình bày cả hai dòng khi ước lượng lợi ích cho từng ứng dụng. S2 phát hiện cùng chiều 16/16 sai lệch mà toàn ma trận ghi nhận. Số quan sát này chưa đủ để bảo đảm mức mất phát hiện không vượt 5 điểm phần trăm trên các thay đổi khác.

[240 tổ hợp sửa hai chính sách](../docs/experiments/rq2-paired.md) và [thử nghiệm đổi tên, tách không gian tên](../docs/experiments/rq2-synthetic.md) kiểm tra cách chọn quan hệ ngoài hai đích đã đo. Cần tiếp tục đo trên các đích khác để đánh giá khả năng áp dụng. Không cộng các phép tính ngoại tuyến vào số ca đo thực tế.

## Đối chiếu phiếu RQ1

Mỗi người đọc nhận một [gói phiếu riêng](rq1-review.md). Dùng thư mục phản hồi riêng cho mỗi người. Giữ bản gốc và mã băm của phản hồi, không sửa trực tiếp phiếu để hai bên khớp nhau. Sau khi nhận đủ hai bộ, từ gốc kho mã chạy với các đường dẫn tương ứng.

~~~powershell
$env:PYTHONPATH = "src"
python -m scripts.compare_scale_reviews ../../NetPolGuard-RQ1-review phan-hoi-1 phan-hoi-2 doi-chieu.json
~~~

Mỗi ứng dụng có số ô đồng thuận (agreed), danh sách cần xử lý (unresolved), cờ rà soát (flags) và mã băm phản hồi (responseHashes). Tổng số ô đồng thuận và chưa giải quyết phải bằng 189 cho TeaStore và 243 cho Online Boutique. Mỗi ô chỉ tính một lần dù cả hai phiếu cùng sai chiều.

Nếu TAM yêu cầu cho phép, sai lệch chỉ có thể là thiếu quyền. Nếu TAM yêu cầu từ chối, sai lệch chỉ có thể là thừa quyền. Khi gặp nhãn trái với hướng này, công cụ ghi cờ direction, giữ cả hai câu trả lời và chỉ ra phiếu cần kiểm tra trong incompatible. Chiều hợp lệ chưa chứng minh chính sách thực sự gây sai lệch. Hai người cần đối chiếu lập luận về chính sách và ghi nhận cách giải quyết bất đồng. Nếu đã xem kết quả trước khi điền, phải khai báo mức tiếp xúc. Trạng thái vẫn là pending và evaluationEligible vẫn là false cho đến khi người phụ trách xem xét độc lập.
