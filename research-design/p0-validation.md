# P0 — Đo lặp và đánh giá bản vá

## Train Ticket

[Phiên 51576627843](https://github.com/hutusnov/KLTN/actions/runs/51576627843) dùng cùng commit 1a6e3311, hai thứ tự ở mỗi mức 10, 25 và 50 Pod ứng dụng. Bộ rút gọn có 13 quan hệ và ba Pod hỗ trợ. Thay đổi số bản sao giao diện, giữ nguyên năm Pod ứng dụng khác. Mỗi thứ tự có một lần đo. Không coi hai thứ tự là hai lần lặp độc lập của cùng thứ tự. Tách riêng các lần đo cũ. Nếu thiếu một lượt hoặc tài nguyên cấp phát khác nhau trong cùng quy mô, không công bố là chuỗi cân bằng. Chạy python -m scripts.render_ticket_balanced local.yml để dựng cấu hình ngoại tuyến.

## Hai ca bổ sung RQ3

Khóa phương pháp ở a9d493fc trước khi tạo bộ tổng hợp. Không điều chỉnh bộ sinh, lời nhắc hay ngưỡng theo kết quả của hai ca này. Hai đích dùng chung hệ thống tổng hợp, không đại diện cho hai ứng dụng độc lập. Đây là phép thử chuyển sang cấu trúc chính sách khác, không thay thế 30 ca E4 hoặc kết quả trên ứng dụng gốc.

Chạy python -m scripts.ledger_holdout ledger-local và đối chiếu manifest.json với ledger-holdout.json. TAM có ba nguồn, hai đích, hai cổng, đủ 12 tổ hợp. Nguồn reader chỉ đọc journal qua 8111, publisher được dùng cả hai cổng. Ở vault, reader và archiver dùng 8111, publisher và archiver dùng 8112. Các kết nối còn lại phải bị chặn.

- port-union gộp hai quy tắc, vô tình cấp cho reader cổng 8112 của journal.
- peer-intersection thu hẹp nhóm có quyền trên 8112 của vault, loại nhầm publisher.

Hai ca lần lượt kiểm tra cấp thừa và thiếu quyền khi một nguồn giữ quyền khác trên cùng đích hoặc khi một cổng phục vụ nhiều nguồn. Không cung cấp chính sách nền, tên ca hay nhãn dự kiến cho bộ sinh. Cả hai phương pháp phải nhận cùng TAM, OAM và chính sách lỗi sau khi đo thật. Tính cả lần không tạo được bản vá. Kiểm tra cú pháp, API, đủ 12 quan hệ sau sửa và khả năng tái hiện lỗi khi hoàn tác. Chưa có quan sát trên cụm thì chưa chấm thành công.

## Đối chiếu tĩnh

Sau khi khóa bộ ca ở 46bceea8, chạy `python -m scripts.ledger_npguard ../npguard-compare/deps/bin/netpolicy.exe ../ledger-static-46bceea8` với thư mục đích mới. [Kết quả](ledger-npguard.json) ghi mã băm của tệp thực thi và bốn cấu hình. NP-Guard không phát hiện sai lệch ở hai cấu hình nền và dự đoán đúng quan hệ, chiều sai lệch đã định ở cả hai cấu hình lỗi. Phép đối chiếu dùng cùng dữ liệu đầu vào. Không dùng kết quả này thay OAM.
