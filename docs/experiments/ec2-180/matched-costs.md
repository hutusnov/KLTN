# RQ2 – Các vòng chung đã hoàn tất

Các vòng chung gồm 1, 2, 3, 4, 5. Mỗi vòng có 9 ca TeaStore và 9 ca Online Boutique ở mỗi quy mô. Còn 0 cặp ngoài các vòng chung trong [báo cáo từng vòng](report.md).

Hai cột chiến lược là trung vị. Mức giảm theo cặp được tính trước khi lấy trung vị. Mức giảm theo tổng lấy một trừ tỷ số giữa hai tổng chi phí trên cùng tập ca. Số âm biểu thị chi phí tăng.

## Thời gian chạy chiến lược (giây)

| Quy mô | Ứng dụng thay đổi | Cặp | Toàn ma trận | Nhận biết thay đổi | Giảm theo cặp | Giảm theo tổng | Cặp tăng chi phí |
|---|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 191,86 | 183,68 | 3,96% | 4,01% | 0 |
| Nhỏ | Online Boutique | 45 | 188,20 | 107,29 | 43,17% | 43,22% | 0 |
| Nhỏ | Cả hai nhóm | 90 | 189,05 | 142,94 | 23,71% | 23,50% | 0 |
| Vừa | TeaStore | 45 | 915,54 | 904,08 | 1,14% | 1,20% | 0 |
| Vừa | Online Boutique | 45 | 878,74 | 335,60 | 61,75% | 61,86% | 0 |
| Vừa | Cả hai nhóm | 90 | 885,58 | 599,74 | 31,73% | 31,09% | 0 |

## Thời gian thăm dò dài nhất trong hai ứng dụng (giây)

| Quy mô | Ứng dụng thay đổi | Cặp | Toàn ma trận | Nhận biết thay đổi | Giảm theo cặp | Giảm theo tổng | Cặp tăng chi phí |
|---|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 137,50 | 133,13 | 3,49% | 3,56% | 0 |
| Nhỏ | Online Boutique | 45 | 134,47 | 72,11 | 46,41% | 46,62% | 0 |
| Nhỏ | Cả hai nhóm | 90 | 135,12 | 99,71 | 25,41% | 24,93% | 0 |
| Vừa | TeaStore | 45 | 791,48 | 781,95 | 1,08% | 1,11% | 0 |
| Vừa | Online Boutique | 45 | 753,86 | 274,93 | 63,52% | 63,66% | 0 |
| Vừa | Cả hai nhóm | 90 | 760,47 | 507,98 | 32,58% | 31,86% | 0 |

## Số lần thăm dò chính

| Quy mô | Ứng dụng thay đổi | Cặp | Toàn ma trận | Nhận biết thay đổi | Giảm theo cặp | Giảm theo tổng | Cặp tăng chi phí |
|---|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 83,00 | 56,00 | 32,53% | 32,53% | 0 |
| Nhỏ | Online Boutique | 45 | 83,00 | 27,00 | 67,47% | 67,47% | 0 |
| Nhỏ | Cả hai nhóm | 90 | 83,00 | 41,50 | 50,00% | 50,00% | 0 |
| Vừa | TeaStore | 45 | 473,00 | 356,00 | 24,74% | 24,74% | 0 |
| Vừa | Online Boutique | 45 | 473,00 | 117,00 | 75,26% | 75,26% | 0 |
| Vừa | Cả hai nhóm | 90 | 473,00 | 236,50 | 50,00% | 50,00% | 0 |

Hai ứng dụng được xử lý song song. Thời gian chạy chiến lược lấy từ wallSeconds, không gồm dựng cụm, đo nền hoặc khôi phục. Chỉ số thăm dò lấy giá trị durationSeconds lớn nhất trong các ứng dụng có thăm dò. Số lần thăm dò chính không gồm năm lần đối chứng mỗi lần thử.

Khi hai nhóm có mức giảm cách xa nhau, trung vị gộp có thể nằm giữa hai nhóm. Cấu hình máy khác nhau giữa hai quy mô nên chưa thể tách riêng ảnh hưởng của số bản sao.
