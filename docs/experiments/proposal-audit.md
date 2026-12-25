# Đối chiếu đề cương với dữ liệu ngày 25/12/2026

Mốc đối chiếu là Decuong_KLTN_23521696_23521782.pdf, mục 2, 3, 7, 8 và 9. Báo cáo Word NT505-NetPolGuard-Doi-chieu.docx ghi phạm vi quy mô ở mục 1.3, kết quả Relay ở Phụ lục F và đối chứng Qwen2.5-Coder ở Phụ lục G.

| Mục tiêu | Bằng chứng hiện có | Ranh giới kết luận |
|---|---|---|
| 1. Biểu diễn ý định và quan sát kết nối | [Kiểm tra phạm vi](../check-scope.md), [Relay](relay.md) và [kịch bản trình diễn](../demo-thesis.md) | Cần người phát triển xác nhận TAM. Việc khớp các quan hệ đã khai báo chưa xác nhận đủ quyền cho nghiệp vụ. |
| 2. Hai chiến lược, phân loại và tích hợp CI | [Tính lại kết quả](recalculate-thesis.md), [số liệu từng ứng dụng](scale-by-application.json), [thử nghiệm Train Ticket](train-ticket-pilot.md) | Tách số lần thử, thời gian lệnh và toàn phiên. S2 có thể chọn toàn bộ quan hệ như trên Relay. |
| 3. Bộ đột biến và nhãn | [Phát lại RQ1](rq1-replay.md), [nhãn đã xác nhận](rq1-reference-confirmed.json), [thay đổi bộ chọn](rq1-selector-transfer.md) | 180 cặp EC2 lặp lại 18 ca, 160 lượt sai lệch tập trung ở bốn quan hệ. Không diễn giải thành 160 lỗi độc lập hay độ chính xác chung của Kubernetes. |
| 4. Giải thích, tạo và kiểm chứng bản vá | [Ledger](ledger-outcomes.md), [Relay](relay.md), [mô hình chuyên mã nguồn](coder-transfer.md) | Tách đề xuất bị loại trước triển khai, chính sách đã thử trên cụm và nhận xét về lời giải thích. Không suy ra mô hình nào tốt hơn trên mọi ứng dụng. |

## Phần cần xử lý trước khi chốt báo cáo

1. Trang 3 và mục 7 nêu ba mức 10–15, 25–35 và 50–80 Pod. TeaStore và Online Boutique đã có chuỗi nhỏ và vừa. [Kế hoạch 57 Pod mỗi ứng dụng](s2-large-plan.md) đã qua bước kiểm tra mở kết nối trên EC2 và một lượt nền. Chưa đủ 90 cặp. Nếu giữ thiết kế chạy đồng thời, cần kiểm tra chỗ cho 199 Pod ngoài thành phần hệ thống cùng yêu cầu CPU và RAM trước khi đo. Train Ticket có sáu cặp trên nhóm dịch vụ ở 10, 25 và 50 Pod với một lỗi r110. Không dùng sáu cặp này để lấp các ô trống của hai ứng dụng kia.
2. Trang 8 nêu mô hình chuyên mã nguồn cục bộ, mô hình đám mây và quy tắc. Đã kiểm chứng [Gemini 3.1 Flash-Lite](gemini-verified.md) trên bốn ca tổng hợp, đối chiếu với quy tắc và Qwen2.5-Coder. Cần cập nhật báo cáo Word với số liệu này và giới hạn của phép so sánh.
3. Phân biệt thiết kế hạ tầng dự kiến ở trang 4–5 với nơi đo thực tế. Giữ số liệu EC2, cụm kind của GitHub Actions và WSL2 thành các nhóm riêng. Phần kiểm chứng môi trường bổ sung ở trang 3 là tùy chọn.

## Tài liệu liên quan

Đã đối chiếu [11 nguồn trong Bảng 2.1](../../literature/notes/chapter2-sources.md) với các bản PDF và [ma trận công trình](../../literature/related-work-matrix.md). Phạm vi kiểm tra này chưa bao gồm các tài liệu còn lại trong thư mục tham khảo.

## Đã kiểm tra trên Windows

Đã cài từ bản mã sạch cbdbecd5, chạy pip check, diff và plan-probes theo [hướng dẫn cài đặt](../install-cli.md). Gói NetPolGuard-Demo-25.zip ở 890fef26 chạy ngoại tuyến với CPython 3.12 x64. Bốn chế độ blocked, open, both và plans trả mã 0. Đây là phát lại dữ liệu đã ghi. Đã bổ sung kết quả bốn ca chuyên mã nguồn vào bản báo cáo 80 trang.
