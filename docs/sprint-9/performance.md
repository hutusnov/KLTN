# 9.1 · Chi phí thăm dò và phạm vi kiểm tra

## Phương pháp

Đo mức giảm theo từng cặp bằng 100 × (1 − giá trị chọn lọc / giá trị toàn ma trận), sau đó lấy trung vị. Phân biệt số lần thử TCP chính với số quan hệ logic và thời gian toàn nhánh. Các lượt kiểm tra đối chứng tiêu tốn thời gian nhưng không nằm trong số lần thử chính. S1 chọn ứng dụng thay đổi. S2 chọn quan hệ liên quan đến đích thay đổi. Hai chiến lược dùng các đợt đo riêng.

## Kết quả tính lại ngày 20/12/2026

| Chiến lược | Quy mô | Đích thay đổi | Cặp | Lần thử chính toàn bộ → chọn lọc | Giảm lần thử | Giảm thời gian |
|---|---|---|---:|---:|---:|---:|
| S1 | Nhỏ | TeaStore | 45 | 3.735 → 2.520 | 32,53% | 3,96% |
| S1 | Nhỏ | Online Boutique | 45 | 3.735 → 1.215 | 67,47% | 43,17% |
| S1 | Vừa | TeaStore | 45 | 21.285 → 16.020 | 24,74% | 1,14% |
| S1 | Vừa | Online Boutique | 45 | 21.285 → 5.265 | 75,26% | 61,75% |
| S2 | Nhỏ | TeaStore | 45 | 3.735 → 270 | 92,77% | 76,08% |
| S2 | Nhỏ | Online Boutique | 45 | 3.735 → 90 | 97,59% | 82,77% |

![Mức giảm theo cặp](performance.svg)

S1 trên TeaStore quy mô vừa vẫn phải thực hiện 356 trong 473 lần thử chính mỗi cặp. Giảm gần một phần tư số lần thử chỉ đi kèm mức giảm thời gian trung vị 1,14%. Thời gian khởi tạo, đối chứng và dọn tài nguyên cần được xét riêng khi dự báo chi phí CI.

Ở [đợt S2 quy mô vừa](../experiments/s2-medium-r1.md), 18 cặp dùng 432 thay vì 8.514 lần thử. Trung vị giảm thời gian lần lượt là 80,20%, 93,85%, 89,19% và 89,15% trên bốn đợt có 6, 4, 4 và 4 cặp. Không gộp thời gian giữa các đợt. Ví dụ, ở [dòng đầu](../experiments/s2-medium-stages.csv), nhánh đầy đủ mất 897,94 giây, trong đó 610,69 giây dành cho đối chứng. S2 mất 177,58 giây với 71,26 giây đối chứng. Một ca riêng lẻ không đại diện cho toàn bộ phân bố.

## Đánh đổi và tái lập

Trong [108 cặp S2](../experiments/s2-decisions.json), 96 lượt sai lệch có ở nhánh đầy đủ đều được phát hiện. S2 chỉ đo 216/5.184 lượt quan hệ. Với 12 lượt đối chứng, nhánh chọn lọc thiếu dữ liệu để kết luận toàn ứng dụng đạt. Khi cần xác nhận toàn TAM, phải đo bổ sung phạm vi bỏ qua.

Chạy `python docs/sprint-9/analyze.py phan-tich-moi.json`, đối chiếu timing và S2 với [kết quả](metrics-01.json). Dùng `python docs/sprint-9/chart.py phan-tich-moi.json hinh-moi.svg` để dựng lại hình. [Mã tính](analyze.py) đối chiếu số lần thử toàn ma trận quy mô vừa theo cấu hình [EC2](../experiments/ec2-180/pairs.csv) vì bảng giai đoạn chỉ ghi số mẫu của ứng dụng đích. Giá trị toàn cụm được kiểm tra chéo với tổng công bố. Đây là phân tích hồi cứu, không xác lập quan hệ nhân quả giữa hai chiến lược.

## Phụ lục kiểm tra theo bản sao

[Độ nhạy của S2 với nhãn Pod](replicas/README.md) đối chiếu 30 kế hoạch ngoại tuyến với ba lượt kind. Khi chỉ một bản sao sai quyền, kiểm tra phạm vi rỗng phát hiện thiếu quan hệ và yêu cầu đo toàn ma trận.
