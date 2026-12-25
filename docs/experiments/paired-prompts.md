# RQ3 – đối chứng trên bốn yêu cầu cố định

Đây là giao thức trước khi đo. Kết quả sau khi đo nằm trong [báo cáo Gemini](gemini-verified.md). Bốn ca gồm hai ca [Ledger](ledger-outcomes.md) và hai ca [Relay](relay.md), được dùng lại để so sánh theo cặp. Không tính là bốn ca mới.

## Tạo đầu vào ngoại tuyến

Giải nén NetPolGuard-Coder-755ccb23.zip. Tại gốc kho, đặt $data trỏ tới thư mục vừa giải nén. Các tệp đích phải chưa tồn tại.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.paired_prompts "$data/ledger-rule-source" "$data/relay-20261224-233806" inputs.zip
~~~

Bộ xuất đối chiếu dữ liệu gốc, mã băm yêu cầu và thứ tự trường với [lần chạy cục bộ](coder-transfer.json). Mỗi tệp JSON được đặt tên bằng SHA-256 của nội dung. Tệp gồm messages, format và options. Nội dung có nhãn, tên dịch vụ giả lập, cổng, TAM, chính sách lỗi và thông tin sai lệch. Không kèm phản hồi cũ, bản vá mẫu, nhật ký cụm hoặc cấu hình đăng nhập. Không gửi gói dữ liệu gốc cho dịch vụ bên ngoài.

## Quy tắc ghi nhận

Chọn nhà cung cấp, phiên bản mô hình và mức chi phí trước khi đo. Chỉ gửi khi được phép. Dùng một yêu cầu mỗi ca, giữ nguyên nội dung hai thông điệp và lược đồ. Ghi lại các tùy chọn mà dịch vụ không hỗ trợ, nhất là seed, giới hạn ngữ cảnh và định dạng đầu ra. Không ghép ghi chú truy xuất hoặc sửa lời nhắc sau khi thấy kết quả.

Lưu riêng mã phiên bản, thời điểm UTC, mã yêu cầu, tham số thực tế, thời gian, số token, chi phí và phản hồi nguyên gốc đã loại bỏ thông tin xác thực. Chỉ chép văn bản mô hình trả về vào tệp UTF-8 cùng tên đầu vào với đuôi .txt. Không bỏ dấu bao mã hay sửa JSON. Nếu bị từ chối, lỗi truyền hoặc ngắt sinh, lưu lý do trong nhật ký riêng và để tệp văn bản trống. Phân biệt lỗi dịch vụ với đề xuất sai. Không chọn lại câu trả lời.

## Chấm ngoại tuyến

~~~powershell
python -m scripts.paired_prompts "$data/ledger-rule-source" "$data/relay-20261224-233806" screen.json --responses responses
~~~

Thư mục responses phải có đúng bốn tệp. Lệnh kiểm tra định dạng và sàng lọc trên dữ liệu của từng ca. Tên tệp chỉ liên kết phản hồi với đầu vào theo quy ước, không chứng thực dịch vụ đã sinh phản hồi. Cần kiểm tra nhật ký nhà cung cấp trước khi công bố. Trạng thái passed chỉ phản ánh sàng lọc tĩnh. Cần kiểm chứng riêng trên Kubernetes cô lập, đo lại toàn bộ TAM, hoàn tác và khôi phục nền trước khi ghi nhận đạt. Không áp dụng trực tiếp vào hệ thống đang vận hành.

## Kiểm tra bộ chấm

Đã phát lại bốn phản hồi Qwen2.5-Coder cục bộ và thu được cùng bốn kết quả loại, kể cả các quan hệ phát sinh sai lệch. Hai phản hồi Qwen3 nguyên bản trên Relay qua sàng lọc với cùng mã băm chính sách đã kiểm chứng trên cụm. Đây là sáu lần đối chiếu bằng dữ liệu có sẵn, không cộng vào số lần sinh hoặc đo.

## Gemini 3.1 Flash-Lite

Chỉ dùng khóa thuộc dự án đã xác nhận Free tier trong Google AI Studio. Không bật thanh toán. [Bảng giá](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) phân biệt gói miễn phí và gói tính phí của cùng mô hình. Công cụ không tự xác minh gói của khóa. Chỉ gửi bốn đầu vào tổng hợp được kiểm tra mã băm.

~~~powershell
python -m scripts.gemini_paired "$data/ledger-rule-source" "$data/relay-20261224-233806" preview
~~~

Lệnh mặc định chỉ chuyển đổi ngoại tuyến. Muốn gửi, chọn thư mục đầu ra mới, đặt GEMINI_API_KEY trong môi trường và thêm cờ `--send-confirmed-free-tier` sau khi kiểm tra gói. Không ghi khóa vào kho mã. Mỗi ca chỉ yêu cầu một phản hồi, dừng cả đợt nếu API báo lỗi. Lưu yêu cầu, phản hồi gốc và kết quả sàng lọc riêng. Đối chiếu thông tin modelVersion và usageMetadata của từng phản hồi trước khi báo cáo.

Giữ nội dung hai thông điệp, nhiệt độ 0, seed 42 và giới hạn đầu ra 2.048 token. Chuyển các giá trị cố định thành danh sách một giá trị hoặc cấu trúc tương đương. Một số ràng buộc độ dài chỉ được kiểm tra khi chấm lại với lược đồ gốc. Không đặt cửa sổ ngữ cảnh 4.096 token của Ollama trên Gemini. Do đó mức ép định dạng và giới hạn ngữ cảnh giữa các dịch vụ có thể khác nhau. Không tính câu trả lời bị cắt giữa chừng là bản vá đã hoàn tất.
