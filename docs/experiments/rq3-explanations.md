# RQ3 – Đối chiếu phần giải thích với kết quả đo

Bốn phản hồi Gemini 3.1 Flash-Lite mô tả đúng nguồn, cổng và quyền cần đạt của quan hệ đích. Tuy nhiên, lời giải thích có thể bỏ qua nguyên nhân hoặc diễn giải rộng hơn bằng chứng. Đây là phân tích mô tả sau thực nghiệm, chưa đo mức hữu ích đối với người duyệt.

| Ca | Quan sát trước và sau khi sửa | Nhận xét về lời giải thích |
|---|---|---|
| port-union | reader → journal, TCP 8112, từ cho phép sang từ chối | Nêu đúng quyền cần bỏ và quyền của publisher cần giữ. Chưa chỉ ra cách ghép nguồn và cổng trong quy tắc cũ dẫn tới thừa quyền. |
| peer-intersection | publisher → vault, TCP 8112, từ từ chối sang cho phép | Liệt kê đúng bốn kết nối được phép tới vault. Nhận định mọi lưu lượng khác đều bị từ chối vượt phạm vi đo. Trong 12 quan hệ của Ledger chỉ sáu quan hệ có đích vault. |
| extra-peer | viewer → relay, TCP 7312, từ cho phép sang từ chối | Chỉ ra đúng link-08 và năm quan hệ được phép cần giữ. Khi duyệt cần tra TAM để biết đích relay. |
| lost-port | indexer → relay, TCP 7313, từ từ chối sang cho phép | Nêu đúng link-06 và cổng cần khôi phục. Không có bằng chứng về việc đồng thời loại bỏ quyền thừa trong TAM, vì trước sửa chỉ ghi nhận thiếu quyền ở link-06. |

**Cách trình bày với người duyệt.** Với peer-intersection, nên viết “Sau khi sửa, publisher kết nối được với vault qua TCP 8112. Cả 12 quan hệ của Ledger đều khớp với TAM. Chưa kiểm tra các kết nối ngoài ma trận.” Đây là lời diễn giải của nhóm.

## Tái lập

Từ thư mục gốc kho mã, đặt PYTHONPATH gồm src và thư mục hiện tại rồi chạy

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.review_explanations "D:/STUDY/KLTN/NetPolGuard-Gemini-25.zip"
~~~

Lệnh đối chiếu mã băm phản hồi và bản vá với gemini-pins.json, kiểm tra nhãn qua sáu giai đoạn, in lời giải thích gốc và các quyền cho phép tới cùng đích. Phần nhận xét trong bảng được lập khi đọc đối chiếu, không phải điểm tự động. Kết quả [kiểm chứng bản vá](rq3-stages.md) và [kiểm tra gợi ý duyệt mã](gemini-review.md) được báo cáo riêng.
