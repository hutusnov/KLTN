# 9.2 · Độ chính xác và khả năng khắc phục

## Phân biệt hai phép đánh giá

Phát hiện kiểm tra xem TAM và OAM khác nhau ở đâu. Khắc phục kiểm tra một chính sách đề xuất có giải quyết sai lệch mà vẫn giữ quyền hợp lệ hay không. Phát hiện đúng không bảo đảm sửa đúng. Mô hình không quyết định trạng thái CI.

## Phân tích độ chính xác

[180 cặp](../experiments/ec2-180/pairs.csv) có 18 cấu hình lỗi hoặc đối chứng riêng biệt. Trên nhãn sơ bộ, toàn ma trận ghi nhận 160 TP, 8.480 TN, 0 FP, 0 FN và không có cảnh báo ngược chiều. Precision = TP/(TP+FP), recall = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN), FPR = FP/(FP+TN). Ba chỉ số đầu bằng 1 và FPR bằng 0 trong phạm vi này.

| Dạng thay đổi | Số dạng | Lượt mỗi dạng | Thừa quyền mỗi dạng | Thiếu quyền mỗi dạng | TN mỗi dạng |
|---|---:|---:|---:|---:|---:|
| extra-open-rule, extra-peer | 2 | 960 | 20 | 0 | 940 |
| missing-app-policy, missing-rule, peer-mismatch | 3 | 960 | 0 | 20 | 940 |
| port-mismatch, protocol-mismatch, target-mismatch | 3 | 960 | 0 | 20 | 940 |
| equivalent-peer | 1 | 960 | 0 | 0 | 960 |

Ở equivalent-peer, không có mẫu dương và không có cảnh báo. Precision, recall và F1 không xác định. FPR bằng 0/960. Mỗi dạng còn lại chỉ có hai ca riêng biệt. Không có FP hoặc FN để phân tích nguyên nhân trên tập này. Các dạng lỗi tập trung vào bốn quan hệ nên khó ước lượng hiệu quả trên đích mới. Xem [từng ứng dụng và phạm vi bỏ qua](detection.md).

## Bản vá và nguyên nhân thất bại

Khi xét lại [14 phản hồi lịch sử](../experiments/rq3-pilot.md), năm phản hồi không đáp ứng điều kiện đầu vào, bốn phản hồi làm mất quyền cần giữ, năm phản hồi qua sàng lọc. Trong nhóm đầu, bốn giải thích vượt 600 ký tự và một quy tắc nằm ngoài phạm vi hỗ trợ. Chỉ hai lượt có bằng chứng kiểm chứng trực tiếp đi kèm. Tỷ lệ 5/14 phản ánh sàng lọc tĩnh, không phải tỷ lệ sửa thành công trên Kubernetes.

Ở [thí nghiệm cục bộ](https://github.com/hutusnov/KLTN/blob/d094b85d/docs/sprint-8/local-lab/README.md), hai phương pháp cùng sửa được hai ca đơn giản. [Thí nghiệm nhiều nguồn](../sprint-8/grouped/README.md) thử tình huống một chính sách làm mất hai hoặc ba quyền. Giữ riêng ba tập bằng chứng do khác đầu vào và mức kiểm chứng.

## Tái lập và giới hạn

Chạy `python docs/sprint-9/analyze.py bang-moi.json` và `python docs/sprint-9/test_analysis.py`. Đối chiếu scores theo chiến lược, ứng dụng, loại thay đổi và tích chéo trong [bảng 20/12](metrics-01.json). Trường null biểu thị mẫu số bằng 0. Xem [quy trình chất lượng](../sprint-8/grouped/quality.md) trước khi diễn giải kết quả sửa. Chỉ tính lại kết quả chính thức sau khi khóa nhãn và tập đánh giá.
