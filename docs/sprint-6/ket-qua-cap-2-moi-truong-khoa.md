# Kết quả cặp 2 trong môi trường khóa phiên bản

Lượt `47551567089`, nguồn `a8eeae98ed9251c7a702c7f523e5dce29a559769`, hoàn tất thành công và qua bộ hậu kiểm. Cùng định nghĩa với cặp 1; thứ tự cặp 2 là full-matrix rồi change-aware. Cấu hình TeaStore, replica, cổng, cụm và thông số đo: [phụ lục](../thong-so-day-du-teastore.md). Nhãn dự kiến của ca peer-mismatch vẫn chờ duyệt độc lập.

| Chỉ số tại cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Khớp / thiếu quyền | 20 / 1 | 20 / 1 |
| Thừa quyền / chưa quan sát / chưa thể kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 99,599205 | 99,805475 |
| CPU user / system điều phối (giây) | 0,52 / 0,10 | 0,53 / 0,12 |
| RSS đầu / cuối (byte) | 34656256 / 34672640 | 35053568 / 35102720 |

Change-aware chậm hơn khoảng 0,207% trong cặp này và không giảm số probe. Cặp 1 có chênh lệch nhỏ theo chiều ngược lại; chưa đủ kết luận ưu thế thời gian. CPU/RSS chỉ thuộc tiến trình điều phối, không phải toàn cụm; RSS không phải đỉnh.

Bằng chứng tại `results/teastore-locked-pair-2-47551567089/`. `paired-summary.json` chấp nhận cặp 2 ở mức chẩn đoán sau kiểm tra hash, môi trường, baseline và TAM/OAM. Các cặp khác không có trong gói riêng này không được tính là lượt thất bại. `environment-review.json` đối chiếu sáu bản ghi của lượt làm nóng và cặp 1–2: matching-records, không thiếu bản ghi, đã kiểm tra hash; phạm vi Python/thư viện, không chứng minh tương đương toàn bộ host.

SHA-256 `lab/evidence.tar.gz`: `d6b281ada79ac62e630dae3bbbe36bf856619c1fc159eaa23efc6a74070a3392`, khớp biên nhận xuất. Cleanup ghi exported=true, EC2 `i-0744ac830ae5a559a` terminated, ổ liên quan `vol-0a64902b2e8096b54`; workflow cleanup thành công. Đã gỡ quyền nhánh tạm `69662789`. Phiên AWS CLI hết hạn lúc hậu kiểm, nên xác nhận thu hồi dựa trên workflow/biên nhận, chưa có truy vấn độc lập mới.

Đã có hai cặp đo mới hợp lệ ở mức chẩn đoán; còn bốn cặp theo kế hoạch. Không đưa lượt làm nóng hoặc cặp cũ khác định nghĩa vào số liệu này; chưa đánh giá chính thức accuracy hoặc hiệu quả bản vá mô hình trên TeaStore.
