# RQ2 – 57 Pod mỗi ứng dụng

Đã kiểm tra 12/12 cặp rút gọn. Lịch ban đầu gồm 90 cặp. Đây là khảo sát bổ sung sau khi xem hai cặp đầu. Xem [thiết kế, các lần bị loại và giới hạn](p0-plan-29.md).

TeaStore có 21 quan hệ, Online Boutique có 27. Mỗi lần đo toàn ma trận thử 1.448 kết nối TCP giữa các bản sao. Mức giảm bằng chênh lệch thời gian hai chiến lược chia cho thời gian toàn ma trận của cùng cặp. Thời gian không bao gồm khôi phục.

## Giới hạn 768 MiB mỗi bản sao teastore-image

| Vòng / vị trí | Ứng dụng và ca | Chạy trước | Toàn bộ (giây) | S2 (giây) | Số lần thử S2 | Giảm thời gian | Toàn bộ / S2 |
|---|---|---|---:|---:|---:|---:|---|
| 1 / 0 | teastore/missing-rule | Toàn bộ | 2571,61 | 489,83 | 132 | 80,95% | r010 thiếu / r010 thiếu |
| 1 / 1 | online-boutique/target-mismatch | S2 | 2434,02 | 84,82 | 12 | 96,52% | r008 thiếu / r008 thiếu |

Trung vị mức giảm thời gian của 2 cặp là 88,73%. S2 phát hiện đúng chiều 2/2 lượt sai lệch. Có 0 cặp đối chứng không ghi nhận sai lệch ở toàn ma trận.

## Giới hạn 1536 MiB mỗi bản sao teastore-image

| Vòng / vị trí | Ứng dụng và ca | Chạy trước | Toàn bộ (giây) | S2 (giây) | Số lần thử S2 | Giảm thời gian | Toàn bộ / S2 |
|---|---|---|---:|---:|---:|---:|---|
| 2 / 15 | online-boutique/missing-app-policy | Toàn bộ | 2328,41 | 80,40 | 12 | 96,55% | r008 thiếu / r008 thiếu |
| 2 / 7 | online-boutique/equivalent-peer | S2 | 2382,10 | 75,21 | 12 | 96,84% | không cảnh báo / không cảnh báo |
| 2 / 8 | teastore/equivalent-peer | Toàn bộ | 2391,88 | 339,98 | 132 | 85,79% | không cảnh báo / không cảnh báo |
| 2 / 9 | online-boutique/target-mismatch | Toàn bộ | 2421,79 | 84,34 | 12 | 96,52% | r008 thiếu / r008 thiếu |
| 2 / 10 | teastore/missing-rule | S2 | 2552,53 | 485,45 | 132 | 80,98% | r010 thiếu / r010 thiếu |
| 3 / 4 | teastore/equivalent-peer | S2 | 2316,94 | 332,88 | 132 | 85,63% | không cảnh báo / không cảnh báo |
| 3 / 5 | online-boutique/missing-app-policy | S2 | 2313,01 | 79,15 | 12 | 96,58% | r008 thiếu / r008 thiếu |
| 5 / 10 | teastore/missing-app-policy | S2 | 2451,67 | 471,63 | 132 | 80,76% | r010 thiếu / r010 thiếu |
| 5 / 11 | online-boutique/equivalent-peer | Toàn bộ | 2310,68 | 72,34 | 12 | 96,87% | không cảnh báo / không cảnh báo |
| 2 / 16 | teastore/missing-app-policy | Toàn bộ | 2498,52 | 478,71 | 132 | 80,84% | r010 thiếu / r010 thiếu |

Trung vị mức giảm thời gian của 10 cặp là 91,15%. S2 phát hiện đúng chiều 6/6 lượt sai lệch. Có 4 cặp đối chứng không ghi nhận sai lệch ở toàn ma trận.

Không cảnh báo trong phạm vi S2 chỉ phản ánh các quan hệ đã chọn. Các ca lỗi trong lịch rút gọn chỉ đánh giá thiếu quyền. Không dùng bảng này để kết luận cho thừa quyền hoặc tách riêng ảnh hưởng của RAM, thứ tự và quy mô.

## So sánh cùng ca, vòng và thứ tự chạy

Với mười cặp ở cấu hình 1.536 MiB, S2 thực hiện 720 thay vì 14.480 phép thử chính, giảm 95,03%. Bảng dưới ghi trung vị phần trăm giảm thời gian của năm cặp mỗi ứng dụng ở từng quy mô. Hai cặp đầu ở 768 MiB được trình bày riêng phía trên.

| Ứng dụng | Nhỏ | Vừa | Lớn |
|---|---:|---:|---:|
| TeaStore | 76,04% | 80,29% | 80,98% |
| Online Boutique | 82,94% | 93,90% | 96,58% |

Xem [dữ liệu ghép cặp](large-progress.json) và [hướng dẫn tính lại từ bảy ZIP](p0-plan-29.md).
