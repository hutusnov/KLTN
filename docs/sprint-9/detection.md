# 6.2 · Phát hiện hồi quy trên hai ứng dụng

## Câu hỏi và thiết kế

Khi chỉ cấu hình của một ứng dụng thay đổi, phạm vi thăm dò hẹp hơn có giữ được cảnh báo của phép đo toàn ma trận hay không? Đơn vị chấm là một quan hệ trong một lượt. TAM v1alpha1 nêu kỳ vọng, OAM v1alpha1 ghi nhận kết nối. Cảnh báo phải đúng cả quan hệ và chiều sai lệch. Một kết nối được phép ngoài dự kiến là thừa quyền. Một kết nối cần thiết bị chặn là thiếu quyền.

Ngày 20/12/2026, đối chiếu lại [180 dòng dữ liệu EC2](../experiments/ec2-180/pairs.csv) với [kết quả phát lại OAM](../experiments/rq1-replay.json). Mỗi ứng dụng có chín ca, mỗi ca chạy năm lần ở từng quy mô nhỏ và vừa. Toàn ma trận gồm 21 quan hệ TeaStore và 27 quan hệ Online Boutique. S1 chọn ứng dụng có thay đổi. Cột ứng dụng chỉ nơi phát sinh thay đổi.

## Kết quả trên nhãn sơ bộ

| Phạm vi | Ứng dụng thay đổi | Cặp | TP | TN | FP | FN | Chưa đo |
|---|---|---:|---:|---:|---:|---:|---:|
| Toàn ma trận | TeaStore | 90 | 80 | 4.240 | 0 | 0 | 0 |
| Toàn ma trận | Online Boutique | 90 | 80 | 4.240 | 0 | 0 | 0 |
| S1 | TeaStore | 90 | 80 | 1.810 | 0 | 0 | 2.430 |
| S1 | Online Boutique | 90 | 80 | 2.350 | 0 | 0 | 1.890 |

Mỗi ứng dụng có 20 lượt thừa quyền và 60 lượt thiếu quyền. S1 giữ đủ 160 cảnh báo trong 4.320 lượt quan hệ đã đo. 4.320 lượt còn lại thuộc ứng dụng ngoài phạm vi S1. Các lượt này không đóng góp vào TN. Với một quan hệ ngoài TAM, không suy diễn quyền truy cập.

## Tái lập và giới hạn

Tại gốc kho mã, chạy `python docs/sprint-9/analyze.py ket-qua-moi.json` với Python 3.12 và đường dẫn chưa tồn tại. So sánh nhóm scores với [bảng đã lưu](metrics-01.json). [Mã phân tích](analyze.py) kiểm tra lịch, số lượt và đối chiếu theo dạng thay đổi. Đây là phép tính lại từ bảng đã công bố, không có OAM mới.

Chỉ bốn quan hệ có sai lệch. Các lần lặp phản ánh độ ổn định trên cùng ca. Chưa đủ cơ sở suy rộng sang ứng dụng khác hoặc khẳng định S1 phát hiện mọi ảnh hưởng liên namespace. Xem [quy trình rà soát](../../research-design/rq1-review.md) và [phân tích theo dạng lỗi](accuracy.md).
