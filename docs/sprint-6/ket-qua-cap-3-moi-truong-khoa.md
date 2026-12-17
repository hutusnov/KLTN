# Kết quả cặp 3 trong môi trường khóa phiên bản

Hậu kiểm ngày 07/12/2026. Lượt `47651770782`, nguồn `553e57ede86001c07044388e3ad790e468887080`, hoàn tất thành công. Cùng định nghĩa thực nghiệm với cặp 1–2; thứ tự change-aware rồi full-matrix. Cấu hình cụm, replica, cổng, tài nguyên và tham số: [phụ lục TeaStore](../thong-so-day-du-teastore.md).

Ca peer-mismatch thay bộ chọn nguồn ingress auth; nhãn dự kiến r010 webui → auth TCP/8080 thiếu quyền. Mỗi chiến lược có ba baseline đầu, cửa sổ trước lỗi, lỗi và sau khôi phục. Nhãn độc lập vẫn pending; chỉ chấp nhận kết quả chẩn đoán.

| Chỉ số cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Khớp / thiếu quyền | 20 / 1 | 20 / 1 |
| Thừa quyền / chưa quan sát / chưa thể kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 102,865027 | 102,589850 |
| CPU user / system điều phối (giây) | 0,52 / 0,12 | 0,51 / 0,11 |
| RSS đầu / cuối (byte) | 35385344 / 35385344 | 35008512 / 35016704 |

Không giảm probe; chênh lệch thời gian khoảng 0,268% trong cặp này, chưa đủ kết luận tăng tốc. CPU/RSS chỉ thuộc tiến trình điều phối; không gồm kubectl, Pod và toàn cụm; RSS không phải đỉnh.

Bằng chứng tại `results/teastore-locked-pair-3-47651770782/`. `paired-summary.json` chấp nhận cặp 3 sau kiểm tra hash, baseline, TAM/OAM và môi trường khóa. `environment-review.json` xác nhận tám bản ghi Python/thư viện của làm nóng và cặp 1–3 khớp, không thiếu bản ghi; không chứng minh toàn bộ host tương đương. SHA-256 gói `lab/evidence.tar.gz` khớp biên nhận: `41087e344c4e61108744818e2b7d576f94d1f6a51400dd453d0611cd6eb007d7`.

Cleanup ghi exported=true, EC2 `i-009a7d2020c397ede` terminated; ổ liên quan `vol-0c0926f650d67ec97`. Workflow cleanup thành công; đã gỡ quyền nhánh tạm `69744996`. Phiên CLI hết hạn khi hậu kiểm, chưa có kiểm kê độc lập mới.

Hiện có 3/6 cặp đo mới đã hậu kiểm, còn ba cặp theo kế hoạch. Không cộng lượt làm nóng hoặc các cặp cũ khác định nghĩa. Đây chưa phải đánh giá bản vá mô hình trên TeaStore hoặc kết luận hiệu quả chi phí doanh nghiệp.
