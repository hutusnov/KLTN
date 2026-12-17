# Thử nghiệm khắc phục chính sách có hai cổng

## Yêu cầu

Kiểm chứng bản vá thu hẹp quyền truy cập TCP 8080 nhưng giữ nguyên quyền hợp lệ trên TCP 9090. Đây là ca phát triển bổ sung; không phải bộ đánh giá độc lập hoặc kết quả của ứng dụng nghiệp vụ.

## Cấu hình và nội dung đã làm

`scripts/prepare_multiport_fixture.py` tạo cấu hình gồm ba nguồn frontend, control, outsider và đích api có hai bản sao. api lắng nghe TCP 8080 và 9090. TAM có sáu quan hệ; outsider bị cấm ở 8080 nhưng được phép ở 9090. Thành phần sentinel cung cấp phép đo đối chứng, không thuộc sáu quan hệ TAM.

`scripts/run_multiport_lab.py` triển khai trong namespace tạm, xác nhận cấu hình ban đầu khớp TAM, áp dụng chính sách lỗi mở cả hai cổng, kiểm tra đúng một sai lệch thừa quyền, tạo bản vá bằng quy tắc và chạy bộ kiểm chứng bản vá. Cuối lượt chạy, chương trình kiểm tra UID trước khi xóa namespace do mình tạo. Thời gian từng lệnh được lưu trong `verification.json`.

## Cách tái lập

Trong workflow **AWS runtime lab**, chọn bộ thử nghiệm `remediation-multiport` tại commit đã chứa các thay đổi này. Quy trình AWS hiện có xuất bằng chứng trước khi dọn máy ảo. Kết quả ca mới nằm trong `runtime/remediation-multiport` của gói bằng chứng. Chưa được coi là hết tài nguyên tính phí chỉ vì namespace đã xóa: cần kiểm tra biên nhận dọn EC2 và EBS.

Chạy kiểm thử cục bộ bằng `python -m unittest discover -s tests -q` trong môi trường đã cài phụ thuộc dự án và đặt `PYTHONPATH=src`.

## Kết quả và giới hạn

Kiểm tra cục bộ hiện tại: 237 kiểm thử đạt, bao gồm kiểm tra cấu hình sáu quan hệ, từ chối kết quả thiếu quan sát hoặc sai lệch ngoài dự kiến và lựa chọn đúng trình chạy AWS. Chưa chạy ca hai cổng trên cụm thực; chưa có số đo hiệu năng hoặc tỷ lệ khắc phục cho ca này.

Tên context `kind-netpolguard-aws` là chốt chống thao tác nhầm cơ bản, không phải bằng chứng định danh hoặc ranh giới phân quyền. Nếu lỗi xảy ra trước khi nhận UID namespace, việc dọn cụm tạm ở tầng AWS vẫn cần thiết. Trường hợp xuất bằng chứng thất bại, cơ chế hiện tại dừng máy và giữ EBS để phục hồi; EBS còn phát sinh phí và phải được xử lý tiếp.

## Nguồn đối chiếu

- `experiments/configs/remediation-multiport-development/`: TAM và chính sách lỗi của ca phát triển.
- `tests/test_multiport_fixture.py`, `tests/test_multiport_runner.py`: kiểm tra cấu hình và điều kiện chấp nhận.
- `tests/test_aws_ci_lab.py`: kiểm tra điều phối và dọn tài nguyên bằng mô phỏng lời gọi, không thay thế bằng chứng AWS.
- `docs/cau-hinh-nen-thu-nghiem.md`: cấu hình nền và phân biệt bằng chứng lịch sử với ca mới.
