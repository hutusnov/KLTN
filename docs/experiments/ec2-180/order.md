# RQ2 – Kiểm tra ảnh hưởng của thứ tự chạy

Chỉ dùng vòng đủ 18 ca. Với mỗi kịch bản đã chạy theo cả hai thứ tự, lấy trung vị mức giảm thời gian của từng thứ tự, sau đó lấy trung vị giữa các kịch bản. Mỗi kịch bản có trọng số bằng nhau.

| Quy mô | Ứng dụng | Vòng | Ca có hai thứ tự | Toàn ma trận trước | Chọn lọc trước | Chênh lệch theo ca (điểm phần trăm) |
|---|---|---|---:|---:|---:|---:|
| Nhỏ | TeaStore | 1, 2, 3, 4, 5 | 9/9 | 4,04% | 3,85% | -0,07 |
| Nhỏ | Online Boutique | 1, 2, 3, 4, 5 | 9/9 | 42,94% | 43,28% | -0,02 |
| Vừa | TeaStore | 1, 2, 3, 4, 5 | 9/9 | 1,40% | 1,09% | 0,27 |
| Vừa | Online Boutique | 1, 2, 3, 4, 5 | 9/9 | 61,66% | 61,75% | -0,03 |

Chênh lệch là trung vị của hiệu theo từng ca (toàn ma trận chạy trước trừ chọn lọc chạy trước). Giá trị dương cho biết mức tiết kiệm thường lớn hơn khi chạy toàn ma trận trước. Hai thứ tự diễn ra ở các vòng khác nhau nên chưa thể tách ảnh hưởng của thứ tự khỏi tải máy hoặc thời điểm chạy.

[Dữ liệu từng cặp](pairs.csv)
