# RQ2 – Hai thay đổi đồng thời trên Ledger

Một lần thử có kiểm soát từ 23 giờ 55 ngày 25/12 đến 00 giờ 10 ngày 26/12/2026 (UTC+7). Cùng lúc mở nhầm kết nối reader → journal và chặn nhầm publisher → vault trên TCP/8112. Giữ nguyên chính sách thực tế và các điểm cuối suốt bốn lượt sau thay đổi. Chỉ thay thông tin cung cấp cho bộ chọn S2.

| Đầu vào | Phép thử | Kết quả |
|---|---:|---|
| Mạng mở rồi chính sách nền | 12 mỗi lượt | Đúng kỳ vọng cả hai lượt |
| Toàn ma trận sau thay đổi | 12 | Một thừa quyền và một thiếu quyền |
| S2 biết cả hai thay đổi | 12 | Phát hiện cả hai, không giảm số phép thử |
| S2 chỉ biết thay đổi journal | 6 | Chỉ phát hiện thừa quyền |
| S2 chỉ biết thay đổi vault | 6 | Chỉ phát hiện thiếu quyền |
| Khôi phục | 12 | Khớp toàn bộ |

Cả bốn lượt sau thay đổi đều trả mã 1. Nếu chỉ xem đạt hay không đạt, người đọc sẽ không thấy sự khác biệt về số lỗi được phát hiện. Khi chưa chắc dữ liệu thay đổi đầy đủ, nên kiểm tra toàn ma trận. Hai lượt thiếu đầu vào dùng chung trạng thái lỗi. Không tính chúng là hai mẫu độc lập hay gộp với 180 cặp đo chính.

## Tái lập và kiểm tra

- Mã nguồn bbb63f12018c2f79033b893675e481082f15e80b. WSL2, 16 CPU logic, RAM 7.752 MiB, Docker 29.1.3, kind 0.28.0, Kubernetes 1.33.0 một nút, Cilium 1.18.3 và Hubble Relay. Mỗi kết nối thử một lần, giới hạn một giây, chờ sẵn sàng tối đa 240 giây. Tổng 72 lần thử qua bảy lượt.
- Gói NetPolGuard-Ledger-P0.zip có SHA-256 `14c29e6199ab772e5ac5c53b69df9d52ce2dbcfd88cdcb4eff3b90f6f20aa69c`. Xem trial/before.json, after.json, tam.json, hai tệp *-only.json, cluster.json và commands.jsonl. Mỗi lượt có lệnh, OAM và báo cáo. Ảnh Cilium được nạp lại theo mã băm do kết nối tải bị ngắt trước khi đo.
- Tại thư mục mã nguồn với PYTHONPATH gồm src và thư mục hiện hành, chạy `python -m scripts.ledger_partial audit <thư-mục-giải-nén>/trial`. Đối chiếu trial/verified.json với [kết quả](ledger-partial.json). Đã kiểm tra trên WSL2 và Windows.
