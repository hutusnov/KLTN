# Kết quả cặp 6 trong môi trường khóa phiên bản

Đã hậu kiểm lượt [48097466022](https://github.com/hutusnov/KLTN/actions/runs/48097466022), nguồn `b7174887f2fb6d8188db04a79710b3748de8caa6`. Phép đo từ 15:50:01 đến 16:12:44 UTC ngày 08/12/2026; thứ tự change-aware rồi full-matrix. Cấu hình cụm, replica, cổng và giới hạn tài nguyên: [phụ lục TeaStore](../thong-so-day-du-teastore.md).

Ca peer-mismatch tác động r010 webui → auth TCP/8080. Nhãn độc lập còn pending; đây là kết quả chẩn đoán, không suy độ chính xác tổng quát.

| Chỉ số cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Khớp / thiếu quyền | 20 / 1 | 20 / 1 |
| Thừa quyền / chưa quan sát / chưa kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 97,915088 | 94,716115 |
| CPU user / system điều phối (giây) | 0,47 / 0,10 | 0,45 / 0,10 |
| RSS đầu / cuối (byte) | 35532800 / 35520512 | 34816000 / 35475456 |

Ba baseline đầu, cửa sổ trước lỗi và sau phục hồi đều khớp 21/21 ở mỗi chiến lược, được bộ tổng hợp kiểm tra lại từ dữ liệu thô. Thời gian giảm khoảng 3,267% trong cặp này, số probe không giảm. Không kết luận tăng tốc có ý nghĩa thống kê. CPU/RSS chỉ thuộc tiến trình điều phối, không gồm kubectl hoặc Pod; RSS không phải đỉnh.

Dữ liệu tại `results/teastore-locked-pair-6-48097466022/`; `paired-summary.json` chấp nhận cặp 6. Gói lab `16188350593`, cleanup `16187971429`; SHA-256 khớp biên nhận: `1ab24bb516a9bbfb65a526db6a8f128cd08d303f18efde66a0135e5dcf1160cd` (6.189.639 byte, 516 phần truyền).

Biên nhận cleanup ghi exported=true và EC2 `i-0f0c8713532ad49b6` terminated, kèm ổ `vol-0d609ee682e2f2172`. Quyền nhánh tạm `70060746` đã gỡ sau khi xác minh tên nhánh. Chưa kiểm kê EC2/EBS độc lập sau cleanup vì AWS MCP trả lỗi công cụ không tồn tại; không suy toàn project không còn chi phí.

Đã hậu kiểm riêng đủ 6/6 cặp. Bộ gộp mới `results/teastore-locked-pairs-1-6-merged-20261209-01/merge.json` giữ nguyên định nghĩa `984aabf326902373eb9efaab4de915c4c6c7e1f4648509896720a084f02bcba3`, có 14 bản ghi Python/thư viện khớp, không thiếu. Điều này không chứng minh mọi điều kiện máy chủ tương đương. Đã hoàn tất [thống kê sáu cặp](tong-hop-sau-cap-teastore.md); lượt xác minh khắc phục TeaStore vẫn chưa chạy.
