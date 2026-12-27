# Kết quả đơn nút theo từng vòng

Đã xác minh 180 cặp. Một cặp gồm hai chiến lược trên cùng thay đổi, sau đó khôi phục và kiểm tra toàn ma trận. Các lần lặp không phải lỗi mới. Nhãn dự kiến chưa được duyệt độc lập.

## RQ1 – Phát hiện sai lệch của toàn ma trận

| Quy mô | Vòng | Ca đã đo | Phát hiện đúng | Báo sai | Bỏ sót | Sai hướng | Âm đúng |
|---|---:|---:|---:|---:|---:|---:|---:|
| Vừa | 1 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Vừa | 2 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Vừa | 3 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Vừa | 4 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Vừa | 5 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Nhỏ | 1 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Nhỏ | 2 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Nhỏ | 3 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Nhỏ | 4 | 18/18 | 16 | 0 | 0 | 0 | 848 |
| Nhỏ | 5 | 18/18 | 16 | 0 | 0 | 0 | 848 |

Phát hiện đúng tính theo việc có sai lệch. Sai hướng được kiểm tra riêng. Mỗi quan hệ chỉ đóng góp một kết quả dù có nhiều bản sao.

### Theo nhóm thay đổi chính sách

Mỗi hàng gộp các lượt cùng nhóm trên hai ứng dụng trong một quy mô. Cột dự kiến đếm lượt quan hệ có sai lệch theo nhãn, gồm cả lần lặp. Nhóm equivalent-peer là đối chứng giữ nguyên quyền. Không tính tỷ lệ phát hiện trên nhóm không có sai lệch dự kiến.

| Quy mô | Nhóm thay đổi | Lượt đo | Dự kiến | Phát hiện | Báo sai | Bỏ sót | Sai hướng | Âm đúng |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Vừa | equivalent-peer | 10 | 0 | 0 | 0 | 0 | 0 | 480 |
| Vừa | extra-open-rule | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | extra-peer | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | missing-app-policy | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | missing-rule | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | peer-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | port-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | protocol-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Vừa | target-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | equivalent-peer | 10 | 0 | 0 | 0 | 0 | 0 | 480 |
| Nhỏ | extra-open-rule | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | extra-peer | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | missing-app-policy | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | missing-rule | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | peer-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | port-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | protocol-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |
| Nhỏ | target-mismatch | 10 | 10 | 10 | 0 | 0 | 0 | 470 |

## RQ2 – Chi phí và khả năng phát hiện

| Quy mô | Vòng | Ứng dụng thay đổi | Cặp | Thử toàn bộ | Thử chọn lọc | Trung vị giảm thời gian | Bỏ sót khi chọn lọc | Chưa thử |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| Vừa | 1 | TeaStore | 9 | 4257 | 3204 | 1,46% | 0 | 243 |
| Vừa | 1 | Online Boutique | 9 | 4257 | 1053 | 61,84% | 0 | 189 |
| Vừa | 2 | TeaStore | 9 | 4257 | 3204 | 0,91% | 0 | 243 |
| Vừa | 2 | Online Boutique | 9 | 4257 | 1053 | 61,66% | 0 | 189 |
| Vừa | 3 | TeaStore | 9 | 4257 | 3204 | 1,14% | 0 | 243 |
| Vừa | 3 | Online Boutique | 9 | 4257 | 1053 | 61,75% | 0 | 189 |
| Vừa | 4 | TeaStore | 9 | 4257 | 3204 | 1,23% | 0 | 243 |
| Vừa | 4 | Online Boutique | 9 | 4257 | 1053 | 61,71% | 0 | 189 |
| Vừa | 5 | TeaStore | 9 | 4257 | 3204 | 1,01% | 0 | 243 |
| Vừa | 5 | Online Boutique | 9 | 4257 | 1053 | 61,84% | 0 | 189 |
| Nhỏ | 1 | TeaStore | 9 | 747 | 504 | 4,00% | 0 | 243 |
| Nhỏ | 1 | Online Boutique | 9 | 747 | 243 | 43,25% | 0 | 189 |
| Nhỏ | 2 | TeaStore | 9 | 747 | 504 | 3,47% | 0 | 243 |
| Nhỏ | 2 | Online Boutique | 9 | 747 | 243 | 42,98% | 0 | 189 |
| Nhỏ | 3 | TeaStore | 9 | 747 | 504 | 4,43% | 0 | 243 |
| Nhỏ | 3 | Online Boutique | 9 | 747 | 243 | 43,29% | 0 | 189 |
| Nhỏ | 4 | TeaStore | 9 | 747 | 504 | 4,28% | 0 | 243 |
| Nhỏ | 4 | Online Boutique | 9 | 747 | 243 | 43,00% | 0 | 189 |
| Nhỏ | 5 | TeaStore | 9 | 747 | 504 | 3,87% | 0 | 243 |
| Nhỏ | 5 | Online Boutique | 9 | 747 | 243 | 43,16% | 0 | 189 |

Số lần thử chính tính theo cặp Pod. Cột chưa thử tính theo quan hệ TAM. Mức giảm tính theo từng cặp chiến lược trước khi lấy trung vị. Không dùng vòng chưa đủ 18 ca để đại diện cả tập.

## Thời gian thực hiện theo ứng dụng có thay đổi

| Quy mô | Ứng dụng | Cặp đo | Toàn ma trận (giây) | Chọn lọc (giây) | Tiết kiệm (giây) | Chọn lọc chậm hơn (cặp) |
|---|---|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 191,86 | 183,68 | 7,54 | 0 |
| Nhỏ | Online Boutique | 45 | 188,20 | 107,29 | 81,00 | 0 |
| Vừa | TeaStore | 45 | 915,54 | 904,08 | 10,47 | 0 |
| Vừa | Online Boutique | 45 | 878,74 | 335,60 | 543,27 | 0 |

Các cột thời gian là trung vị trên các lượt đã đo. Thời gian tiết kiệm được tính bằng hiệu của hai lần chạy trong từng cặp trước khi lấy trung vị. Số âm cho biết kiểm tra chọn lọc mất nhiều thời gian hơn. Các vòng còn thiếu có thể làm thay đổi kết quả.

## So sánh cùng ca và cùng vòng giữa hai quy mô

| Ứng dụng | Số ca khác nhau | Cặp chung | Trung vị giảm ở mức nhỏ | Trung vị giảm ở mức vừa |
|---|---:|---:|---:|---:|
| TeaStore | 9 | 45 | 3,96% | 1,15% |
| Online Boutique | 9 | 45 | 43,16% | 61,71% |

Mỗi ca có trọng số như nhau. Lấy trung vị các vòng chung của từng ca rồi lấy trung vị giữa các ca. Hai máy khác cấu hình phần cứng. Kết quả chỉ mô tả các cặp đã kiểm tra, chưa tách được tác động riêng của số bản sao.

[Dữ liệu theo cặp](pairs.csv) · [Thống kê theo ứng dụng và ca](summary.json)
