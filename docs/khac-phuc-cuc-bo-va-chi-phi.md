# Khắc phục cục bộ và cách đánh giá chi phí

## Yêu cầu

NetPolGuard phải hoạt động khi không có mô hình. Bộ quy tắc xử lý trước; mô hình là lựa chọn bổ sung cho trường hợp quy tắc không hỗ trợ. Mô hình chỉ đề xuất, không quyết định CI, tự áp dụng bản vá hoặc tự nhập nhánh.

## Nội dung triển khai

- `python -m netpolguard.remediation auto`: thử bộ quy tắc trước; chỉ gọi mô hình cục bộ khi quy tắc từ chối và người dùng đã khai báo `--model`.
- `local`: gọi trực tiếp mô hình để so sánh công bằng với bộ quy tắc, kể cả khi quy tắc xử lý được.
- Kết nối chỉ chấp nhận HTTP trên `127.0.0.1` với cổng rõ ràng, không dùng proxy môi trường, không theo chuyển hướng. Mô hình phải có sẵn trong danh sách cục bộ; không tự tải hoặc tự chọn mô hình đám mây.
- Một lần gọi, không thử lại tự động; nhiệt độ 0, seed 42, ngữ cảnh 8.192 token, tối đa mặc định 2.048 token đầu ra. Các tham số được lưu, không bảo đảm tái lập từng byte trên phần cứng khác.
- Lưu yêu cầu, phản hồi gốc, phiên bản máy chủ, dấu băm mô hình, thời gian, token và lỗi từ chối. `prepared-unverified` chỉ là đề xuất qua kiểm tra cấu trúc/phạm vi, chưa qua Kubernetes API hoặc thăm dò.
- `keep_alive=0` yêu cầu giải phóng mô hình sau lượt gọi. Nếu kết nối hết thời gian trong lúc máy chủ còn xử lý, cần kiểm tra tiến trình và dừng máy chủ thử nghiệm; không suy rằng timeout đã hủy công việc.

## Cách tái lập

Chạy Ollama bằng tiến trình cục bộ riêng với `OLLAMA_HOST=127.0.0.1:11439`, `OLLAMA_NO_CLOUD=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`. Không bật dịch vụ tự khởi động. Dữ liệu mô hình đặt ngoài kho Git. Sau khi tải mô hình, không cần gửi dữ liệu TAM/OAM ra dịch vụ mô hình bên ngoài.

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m netpolguard.remediation local --tam <tam.json> --oam <oam.json> --policy <policy.json> --relation <id> --model qwen2.5-coder:1.5b --output <thu-muc-moi>
python scripts/run_local_remediation_pilot.py --inputs <thu-muc-co-manifest> --model qwen2.5-coder:1.5b --output <thu-muc-ket-qua-moi>
```

Bộ chạy thử kiểm tra dấu băm đầu vào trước mỗi ca. Chỉ `request.json` được chuyển thành yêu cầu mô hình; không đưa bản vá hoặc kết quả sau sửa tham chiếu vào lời nhắc. Hai ca từ AWS ngày 17/11 là dữ liệu tích hợp đã biết, không phải tập đánh giá độc lập hoặc tập huấn luyện.

## Bằng chứng và giới hạn

Kiểm thử nằm tại `tests/test_local_remediation.py`: ưu tiên quy tắc, từ chối TAM lỗi trước khi gọi mô hình, chặn địa chỉ ngoài máy/chuyển hướng, từ chối mô hình từ xa, lưu phản hồi lỗi/bị cắt và giữ trạng thái chưa xác minh. Kết quả thực nghiệm phải lấy từ `generation.json`, `raw-response.json`, `resource-samples.json`, không lấy từ kiểm thử mô phỏng.

Mẫu tài nguyên lấy khoảng hai giây một lần. `size_vram` trong `/api/ps` là mức cấp phát mà Ollama báo ở thời điểm lấy mẫu; không phải phép đo đỉnh chính xác. Chỉ số `nvidia-smi` là toàn GPU, có thể gồm ứng dụng khác. Không suy ra chi phí điện từ mức dùng VRAM.

Không tính tổng chi phí bằng 0 chỉ vì không có phí API. Báo cáo giữ chi phí điện, phần cứng và tổng chi phí là chưa đo. Khi đánh giá doanh nghiệp, cần bổ sung thời gian người duyệt, bảo trì, khấu hao phần cứng và chi phí xác minh trên cụm.

Chi phí một bản vá đạt = (chi phí đề xuất, kể cả lần thất bại + xác minh + công duyệt + vận hành phân bổ) / số bản vá được xác minh và chấp nhận. Nếu chưa có bản vá đạt, chỉ báo tổng chi phí và số lượt; không chia cho 0 hoặc báo chi phí trên một bản vá bằng 0.

So sánh tối thiểu: quy tắc; mô hình cục bộ gọi trực tiếp; quy tắc trước rồi mới mô hình. Không suy chất lượng mô hình từ kích thước hoặc kết quả hai ca. Cần mở rộng tập lỗi, có nhãn độc lập, và giữ cùng giới hạn số lần đề xuất giữa các phương án trước khi kết luận hiệu quả kinh tế.

## Tài liệu tham khảo

- Ollama, Chat API: https://docs.ollama.com/api/chat — định dạng JSON, số token, thời gian xử lý và keep_alive.
- Ollama, Windows: https://docs.ollama.com/windows — bản CLI độc lập và cấu hình nơi lưu mô hình.
- Qwen2.5-Coder 1.5B trên Ollama: https://ollama.com/library/qwen2.5-coder:1.5b — mô hình lượng tử hóa Q4_K_M, giấy phép Apache 2.0. Đây là lựa chọn thử trên phần cứng sẵn có, không phải khuyến nghị chất lượng đã kiểm chứng.
