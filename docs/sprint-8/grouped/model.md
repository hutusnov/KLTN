# 7.3 · Sinh đề xuất khắc phục cho nhiều nguồn

## Đầu vào và giới hạn nhiệm vụ

Một thay đổi có thể chặn đồng thời nhiều nguồn đến cùng đích. Nếu chỉ truyền một cảnh báo, mô hình có thể bỏ sót các quyền còn lại. Phiên bản ingress-group-v1 chuyển toàn bộ danh sách sai lệch đã quan sát cùng kỳ vọng TAM, chính sách đang xét, nhãn và cổng. Không cung cấp chính sách nền làm đáp án. Đầu vào là ảnh chụp cấu hình, không có toàn bộ lịch sử Git diff. Chưa đánh giá khả năng suy luận từ một thay đổi nhiều tệp.

## Thực nghiệm cục bộ ngày 20/12/2026

Khóa [cấu hình](trial/plan.json) trước khi sinh. Mỗi ca gọi Qwen3 4B đúng một lần bằng Ollama 0.40.16 trên CPU, ngữ cảnh 8.192 token, tối đa 2.048 token đầu ra, nhiệt độ 0, seed 42. Đối chiếu request.json và thông điệp gửi thực tế với [bảng kê](../../experiments/rq3-paired-v1.json). Không chuyển dữ liệu sang API đám mây.

| Ca | Token vào | Token ra | Giây | Chính sách đề xuất |
|---|---:|---:|---:|---|
| [TeaStore](trial/tea/generation.json) | 3.936 | 348 | 130,891 | [Hai nguồn TCP 8080](trial/tea/candidate.yaml) |
| [Online Boutique](trial/catalog/generation.json) | 4.266 | 312 | 147,985 | [Ba nguồn TCP 3550](trial/catalog/candidate.yaml) |

Mỗi chính sách chứa một quy tắc Ingress. Nguồn thuộc cùng namespace với đích và được chọn bằng nhãn. Việc gộp nguồn chỉ giữ nguyên quyền trong hai trường hợp này vì các nguồn dùng cùng cổng và giao thức. Gộp cả nguồn và nhiều cổng khác nhau có thể tạo thêm tổ hợp truy cập.

## Sai sót trong giải thích

[Phản hồi TeaStore](trial/tea/response.json) và [phản hồi danh mục](trial/catalog/response.json) đều dừng giữa câu ở đúng 600 ký tự. Cả hai bản JSON hoàn chỉnh nhưng phần giải thích cần biên tập. Mô hình mô tả quá rộng tác động của ingress rỗng. Danh sách ingress rỗng không cấp quyền qua chính sách này. Một chính sách khác cùng chọn Pod vẫn có thể cấp quyền. Một quy tắc rỗng trong danh sách lại có nghĩa khác. Cần kiểm tra mọi chính sách liên quan.

## Tái lập và phạm vi sử dụng

Dùng [quy trình ghép cặp](README.md) và [mã gọi mô hình](../../../src/netpolguard/remediation/local.py). So khớp YAML với phản hồi gốc bằng `python docs/sprint-8/grouped/test_paired.py`. Không tự áp dụng YAML. Hai lượt tính thời gian có cả chi phí nạp mô hình, không đủ để ước lượng độ trễ ổn định. Phí API bằng 0, không ước lượng điện năng hoặc khấu hao.
