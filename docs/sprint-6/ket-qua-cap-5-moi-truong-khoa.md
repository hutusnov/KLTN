# Kết quả cặp 5 trong môi trường khóa phiên bản

Ngày 08/12/2026, đã hậu kiểm lượt [48036023099](https://github.com/hutusnov/KLTN/actions/runs/48036023099), nguồn `2a84dd8cec1e1d6a59d9b5cf39b88e142969182b`. Phép đo từ 10:14:42 đến 10:37:51 UTC; thứ tự full-matrix rồi change-aware. Cấu hình cụm, replica, cổng và giới hạn tài nguyên: [phụ lục TeaStore](../thong-so-day-du-teastore.md).

Ca peer-mismatch tác động quan hệ r010 webui → auth TCP/8080. Nhãn độc lập còn pending; chỉ công bố kết quả chẩn đoán, không suy tỷ lệ chính xác tổng quát.

| Chỉ số cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Khớp / thiếu quyền | 20 / 1 | 20 / 1 |
| Thừa quyền / chưa quan sát / chưa kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 96,764253 | 95,768391 |
| CPU user / system điều phối (giây) | 0,46 / 0,11 | 0,49 / 0,11 |
| RSS đầu / cuối (byte) | 34697216 / 34713600 | 35201024 / 34996224 |

Ba baseline đầu, cửa sổ trước lỗi và sau khôi phục đều khớp 21/21 ở mỗi chiến lược, được bộ tổng hợp kiểm tra lại từ raw. Giảm thời gian trong cặp này khoảng 1,029%, không giảm probe. CPU/RSS chỉ thuộc tiến trình điều phối, không gồm kubectl hoặc Pod; RSS không phải đỉnh. Chưa đủ kết luận tăng tốc đáng kể.

Dữ liệu tại `results/teastore-locked-pair-5-48036023099/`: `paired-summary.json` chấp nhận cặp 5, `environment-review.json` có 12 bản ghi Python/thư viện khớp của làm nóng và cặp 1–5. Định nghĩa `984aabf326902373eb9efaab4de915c4c6c7e1f4648509896720a084f02bcba3` giữ nguyên; không suy toàn bộ máy chủ tương đương từ việc thư viện khớp. Các cặp khác bị ghi thiếu trong summary riêng vì không nằm trong artifact này.

Artifact lab `16160650552`, cleanup `16159907154`; SHA-256 gói xuất khớp biên nhận: `0990870cd89d9051475cb29bc99fc78612112fa2bb5ddc1684180af762fc5541`. Cleanup ghi exported=true, máy `i-0d8d02677c3bb5f90` terminated, ổ `vol-062db53a14acce478`. Kiểm kê độc lập lúc 15:42:03 UTC không còn máy theo tag lượt chạy hoặc ổ này; lưu tại `cleanup-independent.json`. Quyền nhánh tạm `70016063` đã gỡ. Không suy toàn project không còn chi phí.

Đã hậu kiểm 5/6 cặp mới. Còn cặp 6 và tổng hợp toàn bộ; đánh giá khắc phục TeaStore bằng runner mới là lượt thử riêng, chưa có kết quả runtime.
