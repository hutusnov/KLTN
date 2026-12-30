# Kiểm tra đề xuất bản vá bằng Ollama cục bộ

## Mục tiêu

Kiểm tra đường đi từ nút đề xuất của Web UI đến mô hình cục bộ, sàng lọc phản hồi và tải tệp. Kết quả không bổ sung vào số liệu thực nghiệm RQ3. Không áp dụng bản vá lên Kubernetes.

## Thiết lập và cách tái lập

Ngày 30/12/2026, Windows x64, Chrome, Ollama 0.40.16 trên loopback, tắt dịch vụ đám mây. Dùng [Shop Demo](../../src/netpolguard/ui/demo.py) với OAM toàn ma trận, cùng một chính sách payments-ingress cho từng ca. Đặt temperature bằng 0, seed bằng 42, kích thước ngữ cảnh 4096 token, giới hạn phản hồi 2048 token. Mỗi yêu cầu dùng một mô hình và một quan hệ. Không dùng kết quả ca trước làm đầu vào cho ca sau.

1. Khởi động Ollama với mô hình đã cài. Mở `netpolguard ui --local-model qwen3:4b --local-endpoint http://127.0.0.1:11439` hoặc thay thẻ bằng `qwen2.5-coder:1.5b` nếu dịch vụ đang lắng nghe trên cổng này.
2. Mở Shop Demo và phát lại toàn ma trận. Trong Khắc phục, giữ nguyên chính sách mẫu. Lần lượt chọn r02 và r03, đề xuất bằng mô hình. Kiểm tra tệp generation.json và phản hồi của giao diện. Nếu được chuyển sang bước duyệt, tải YAML và JSON để kiểm tra.
3. Với r02, frontend phải bị từ chối truy cập payments qua TCP 8081. Với r03, checkout phải được phép truy cập cùng đích và cổng. Hai sai lệch tồn tại đồng thời trong dữ liệu mẫu.

## Kết quả kiểm tra lại sau khi sửa

| Mô hình | Quan hệ | Thời gian sinh (giây) | Quyết định của Web UI |
|---|---|---:|---|
| qwen3:4b | r02 | 36,531 | Từ chối vì vẫn cấp quyền cho frontend |
| qwen3:4b | r03 | 31,235 | Cho duyệt bản thay frontend bằng checkout |
| qwen2.5-coder:1.5b | r02 | 8,796 | Cho duyệt kèm cảnh báo Ingress rỗng. r03 vẫn cần xử lý |
| qwen2.5-coder:1.5b | r03 | 8,563 | Từ chối vì chưa cấp quyền cho checkout |

Mỗi ô là một lượt kiểm tra lại, có tính thời gian nạp mô hình. Không dùng các thời gian này để so sánh hiệu năng hai mô hình. Mã băm mô hình theo Ollama là `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7` và `d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668` theo thứ tự trong bảng.

## Phát hiện và giới hạn

Trong lượt đầu, bộ kiểm tra bảo toàn quyền cho qua chính sách có danh sách Ingress rỗng đối với r03. Chính sách đó không thu hồi thêm quyền hợp lệ nào đang có, nhưng cũng không bổ sung quyền bị thiếu. [Web UI](../../src/netpolguard/ui/__init__.py) nay kiểm tra riêng phần quyền được thêm bằng [declared_grants](../../src/netpolguard/remediation/screen.py). Do đó trạng thái tạo ứng viên trong generation.json có thể là prepared-unverified trong khi Web UI từ chối chuyển ứng viên cho người duyệt.

Đây là kiểm tra tĩnh trong phạm vi một chính sách. Chỉ kết luận khắc phục thành công sau khi thử trên cụm cô lập, kiểm tra lại toàn bộ TAM và xác nhận không phát sinh sai lệch mới. [Kiểm thử hồi quy](../../tests/test_web_ui_live.py) dùng phản hồi mô phỏng để kiểm tra quy tắc này mà không yêu cầu mô hình trong CI.
