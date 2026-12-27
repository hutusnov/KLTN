# Từ bản vá đã đo đến gợi ý duyệt mã

Đầu vào là bốn thư mục đã kiểm chứng trong NetPolGuard-Gemini-25.zip. Phép thử cục bộ dùng một kho Git tạm cho từng ca. Đây là kiểm tra đường dẫn đến tệp, phiên bản Git và nội dung gợi ý trước khi người duyệt đăng. Không có bình luận GitHub mới, không tự áp dụng hay hợp nhất.

1. Kiểm tra lại phản hồi, mã băm chính sách, 6 mã lượt chạy, dữ liệu quan sát, kết quả Kubernetes và phạm vi TAM của từng ca.
2. Đối chiếu báo cáo trước và sau sửa. Đòi hỏi tái hiện đúng lỗi khi hoàn tác và khớp nền sau khôi phục.
3. Gắn đề xuất với đúng phiên bản Git chứa tệp chính sách ban đầu. Tạo khối suggestion, đọc lại YAML và so sánh với chính sách đã kiểm chứng.
4. Tạo một commit tiếp theo, thử lại bằng mã commit cũ và yêu cầu công cụ từ chối.

| Ca | Khớp chính sách kiểm chứng | Từ chối khi HEAD đổi | Đã đăng |
|---|---|---|---|
| port-union | Có | Có | Chưa |
| peer-intersection | Có | Có | Chưa |
| extra-peer | Có | Có | Chưa |
| lost-port | Có | Có | Chưa |

## Phát lại cục bộ

Giải nén gói Gemini. Từ thư mục gốc của kho mã, chạy với Python 3.11 trở lên, các phụ thuộc của dự án và Git có cấu hình danh tính. Chọn thư mục đầu ra mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_gemini_review "$data/gemini25-check-20261225-024433" review-local
~~~

Mỗi thư mục chứa before.yaml, suggestion.md, evidence.json, review.json và checks.json. Mã commit của kho tạm chỉ dùng để kiểm tra. Khi duyệt PR thật, người duyệt cần kiểm tra đúng tệp YAML độc lập và mã HEAD hiện tại, đối chiếu phạm vi nghiệp vụ ngoài TAM, rồi tạo lại gợi ý trên chính bản sao của nhánh đó. Không dùng mã commit tạm để đăng lên GitHub. Phiên CI của PR số 9 trong khóa luận là bằng chứng riêng về kiểm tra kết nối, không chứng minh bước đăng gợi ý của Gemini.
Xem [đối chiếu lời giải thích với các quan hệ đã đo](rq3-explanations.md) trước khi sử dụng gợi ý.
