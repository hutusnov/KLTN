# Từ bản vá đã đo đến gợi ý duyệt mã

Đầu vào là bốn thư mục đã kiểm chứng trong NetPolGuard-Gemini-25.zip. Phép thử cục bộ dùng một kho Git tạm cho từng ca. Đây là kiểm tra đường dẫn đến tệp, phiên bản Git và nội dung gợi ý trước khi người duyệt đăng. Bước cục bộ chỉ tạo bản xem trước. Bước đăng trên GitHub được kiểm tra riêng ở PR số 10.

1. Kiểm tra lại phản hồi, mã băm chính sách, 6 mã lượt chạy, dữ liệu quan sát, kết quả Kubernetes và phạm vi TAM của từng ca.
2. Đối chiếu báo cáo trước và sau sửa. Đòi hỏi tái hiện đúng lỗi khi hoàn tác và khớp nền sau khôi phục.
3. Gắn đề xuất với đúng phiên bản Git chứa tệp chính sách ban đầu. Tạo khối suggestion, đọc lại YAML và so sánh với chính sách đã kiểm chứng.
4. Tạo một commit tiếp theo, thử lại bằng mã commit cũ và yêu cầu công cụ từ chối.

| Ca | Khớp chính sách kiểm chứng | Từ chối khi HEAD đổi | Đã đăng |
|---|---|---|---|
| port-union | Có | Có | [Dòng 7–24](https://github.com/hutusnov/KLTN/pull/10#discussion_r5065216640) |
| peer-intersection | Có | Có | [Dòng 7–29](https://github.com/hutusnov/KLTN/pull/10#discussion_r5065216647) |
| extra-peer | Có | Có | [Dòng 7–41](https://github.com/hutusnov/KLTN/pull/10#discussion_r5065216653) |
| lost-port | Có | Có | [Dòng 7–36](https://github.com/hutusnov/KLTN/pull/10#discussion_r5065216655) |

## Phát lại cục bộ

Giải nén gói Gemini. Từ thư mục gốc của kho mã, chạy với Python 3.11 trở lên, các phụ thuộc của dự án và Git có cấu hình danh tính. Chọn thư mục đầu ra mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_gemini_review "$data/gemini25-check-20261225-024433" review-local
~~~

Mỗi thư mục chứa before.yaml, suggestion.md, evidence.json, review.json và checks.json. Mã commit của kho tạm chỉ dùng để kiểm tra. Khi duyệt PR thật, người duyệt cần kiểm tra đúng tệp YAML độc lập và mã HEAD hiện tại, đối chiếu phạm vi nghiệp vụ ngoài TAM, rồi tạo lại gợi ý trên chính bản sao của nhánh đó. Không dùng mã commit tạm để đăng lên GitHub. Phiên CI của PR số 9 trong khóa luận là bằng chứng riêng về kiểm tra kết nối, không chứng minh bước đăng gợi ý của Gemini.
Xem [đối chiếu lời giải thích với các quan hệ đã đo](rq3-explanations.md) trước khi sử dụng gợi ý.

## Phạm vi gợi ý trong phần chênh lệch Git

Khi chuẩn bị gợi ý theo dòng, truyền thêm `--base` và mã commit đầy đủ của nhánh đích vào scripts.gemini_review. Công cụ lấy tổ tiên chung, đọc phần chênh lệch với ba dòng ngữ cảnh, bỏ đầu và cuối trùng nhau rồi chỉ xuất đoạn thay thế nếu nằm trong một khối phía phiên bản mới. Không có tham số này, kết quả vẫn là bản xem trước toàn tệp. Người duyệt phải kiểm tra lại phiên bản hai nhánh và phần chênh lệch GitHub trước khi đăng.

Thử lại ngày 27/12 với bốn ca đã đo. Mỗi ca dùng cùng một phiên bản có lỗi và hai mốc so sánh trong kho Git tạm. Mốc thứ nhất chứa chính sách nền từ before.json. Mốc thứ hai là cây rỗng, mô phỏng tệp mới. Cả hai chỉ là tình huống duyệt mã, không tính thêm lần kiểm chứng trên cụm.

| Ca | Sửa tệp có sẵn | Thêm tệp mới, dòng tính từ 1 |
|---|---|---|
| port-union | Duyệt thủ công | 7–24 |
| peer-intersection | Duyệt thủ công | 7–29 |
| extra-peer | Duyệt thủ công | 7–41 |
| lost-port | Duyệt thủ công | 7–36 |

Với tệp có sẵn, đoạn thay thế cả bốn ca đều vượt phạm vi một khối. Ví dụ ở extra-peer, thứ tự trường podSelector thay đổi và các quy tắc được nhóm lại theo cổng. Với tệp mới, ghép lại theo khoảng dòng cho đúng chính sách đã kiểm chứng ở cả bốn ca. GitHub đã chấp nhận các khoảng dòng trên bốn tệp mới ở PR số 10. Ba gói con của NetPolGuard-E3-PR9-51481506270.zip không có tệp gợi ý để kiểm chứng bước này.

Chạy lại từ thư mục chứa bốn ca đã giải nén, dùng thư mục đầu ra mới và môi trường Python có src cùng thư mục gốc kho mã trong PYTHONPATH.

~~~powershell
python -m scripts.replay_gemini_review D:/NPG-WSL/gemini25-check-20261225-024433 ../inline-review-new
~~~
## Thử nghiệm trên nhánh tách riêng

Nhánh cục bộ feature/rq3-review-fixtures có một commit a7b1b881133e5184aecea213e1f1ca880911db31 trên b975f092ea03a3487d68c79f11a6ba7c5011dd51. Bốn tệp mới gồm 130 dòng, mỗi tệp là một tình huống riêng. Không áp dụng chung vì hai ca Relay cùng sử dụng chính sách routes. Trước khi tái lập, kiểm tra nhánh đích chưa thay đổi.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.fixture_review ../rq3-review-fixtures D:/NPG-WSL/gemini25-check-20261225-024433 ../preview-new b975f092ea03a3487d68c79f11a6ba7c5011dd51 a7b1b881133e5184aecea213e1f1ca880911db31
~~~

Đã kiểm tra bốn khoảng dòng trong bảng trên bằng cách ghép YAML tại đúng commit và so sánh mã băm chính sách với kết quả kiểm chứng. Giải thích ngắn đi kèm được dựng từ TAM. Tệp review.json cấp ngoài cùng là bản xem trước theo [cấu trúc GitHub](https://docs.github.com/en/rest/pulls/reviews#create-a-review-for-a-pull-request). Chương trình không gửi yêu cầu mạng.

## Kiểm chứng trên [PR số 10](https://github.com/hutusnov/KLTN/pull/10)

GitHub ghi nhận [lượt nhận xét](https://github.com/hutusnov/KLTN/pull/10#pullrequestreview-6520062863) trên commit `a7b1b881133e5184aecea213e1f1ca880911db31`. Dữ liệu đọc lại từ API khớp nội dung, đường dẫn, phía sửa và hai đầu khoảng dòng của từng gợi ý. Nhóm dùng lại bản vá đã kiểm chứng, không sinh lại bản vá từ PR. Không áp dụng hoặc hợp nhất.
