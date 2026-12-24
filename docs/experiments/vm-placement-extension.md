# Thực nghiệm bổ sung cho cụm đa nút

Đã chạy ngày 23/12/2026. [Sáu cặp đã đo](vm-placement.md) chỉ kiểm tra thiếu quyền. Câu hỏi bổ sung là khi nguồn và đích nằm trên hai nút khác nhau, hai chiến lược có còn nhận ra kết nối ngoài ý định và có cảnh báo nhầm khi chính sách tương đương hay không?

| Ứng dụng | Quan hệ theo TAM đa nút | Nguồn | Đích | Kỳ vọng nền |
|---|---|---|---|---|
| TeaStore | r015 | npg-outsider | teastore-auth TCP 8080 | Từ chối |
| Online Boutique | r017 | npg-outsider | adservice TCP 9555 | Từ chối |

Đã đối chiếu quan hệ trong tam.json của teafirst.tgz và obfirst.tgz. Các mã băm nằm trong [dữ liệu đa nút](vm-series.json). Kết quả đơn nút vòng 2 giúp chọn ca. Nhãn RQ1 vẫn cần rà soát độc lập.

## Tám cặp đã đo

Mỗi ứng dụng có hai thay đổi, mỗi thay đổi chạy ở hai bố trí cùng nút và khác nút. Ca extra-peer dự kiến mở thêm đúng quan hệ trong bảng. Ca equivalent-peer giữ nguyên tập kết nối, kỳ vọng không có sai lệch. Không tính ca đối chứng vào mẫu số đo khả năng phát hiện sai lệch. Không suy rộng cho Train Ticket.

1. Giữ phiên bản ứng dụng, Kubernetes, Cilium và tham số thăm dò như đợt trước. Xác minh vị trí thực của nguồn npg-outsider, Pod thăm dò và đích. Không dùng vị trí frontend hoặc webui để thay thế.
2. Kiểm tra kết nối mở rồi cấu hình nền. Đối chiếu toàn bộ TAM. Lưu trạng thái trước và sau thay đổi, kiểm tra Cilium sẵn sàng.
3. Chạy toàn ma trận rồi S2 trên cùng trạng thái. Ghi riêng quan hệ đã thử và bỏ qua. Lưu OAM, hướng sai lệch, số lần thử và thời gian. Cảnh báo khác dự kiến là kết quả cần phân tích, không loại khỏi mẫu.
4. Khôi phục chính sách và kiểm tra toàn ma trận. Dừng nếu chưa khôi phục được. Xác nhận thu hồi Pod thăm dò và lưu mã băm từng gói.
5. Báo cáo riêng theo bố trí. Mỗi cấu hình chỉ có một lần đo, thứ tự cố định nên chưa đủ để kết luận tác động nhân quả lên thời gian.

## Kết quả

Cụm EC2 độc lập tại Sydney có một nút điều khiển c7i-flex.large và ba nút thực thi m7i-flex.large. Kubernetes v1.33.0, Cilium v1.18.3. Mỗi máy dùng 32 GiB gp3. Các ứng dụng chạy lần lượt. Bốn máy đã được thu hồi.

| Ứng dụng | Cặp đo | Thừa quyền cùng chiều | Đối chứng không cảnh báo | Lần thử toàn ma trận / S2 |
|---|---:|---:|---:|---:|
| TeaStore | 4 | 2/2 | 2 | 84 / 8 |
| Online Boutique | 4 | 2/2 | 2 | 108 / 8 |

Hai lỗi riêng biệt được đo ở hai bố trí. S2 giảm 91,67% số lần thử. Với thay đổi tương đương, toàn ma trận trả mã 0, S2 trả mã 3 vì còn quan hệ chưa kiểm tra. Không xem mã 3 là đạt toàn ma trận. Bốn cặp có lỗi đều trả mã 1 cho cả hai chiến lược. Không gộp nhóm này với các vòng đo đơn nút.

[Dữ liệu từng cặp](vm-extra-results.json) lưu vị trí, danh tính, thời gian và mã băm. Trường commit trong run.json chỉ phiên bản nền 7a982227. Gói payload.tgz chứa phần bổ sung cho hai loại thay đổi. Tệp runner.sh trên máy chạy đã chuyển CRLF sang LF sau lỗi cú pháp trước lần đo đầu. Bộ kiểm tra tách quan hệ theo dõi khỏi nhãn và xác minh mã thoát theo phạm vi cùng kết quả quan sát.

Gói NetPolGuard-VM-extra-20261223.zip có SHA-256 `f7af61d8019d2b5cb56906f865b53e5360fef149ea8fad0263ceb0d4a258c0a8`. Giải nén vào thư mục riêng, đặt PYTHONPATH trỏ đến src và thư mục gốc của repo, chạy `python check.py` tại thư mục đã giải nén. Đối chiếu tám tệp checked.json với dữ liệu từng cặp.
