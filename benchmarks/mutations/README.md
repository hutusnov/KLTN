# Bộ mutation micro-fixture

Bản sử dụng hiện tại: [v2](v2/corpus.json). Hướng dẫn phương pháp và kết quả nằm tại [Job 3.3](../../docs/mutation-operators.md) và [Job 3.4](../../docs/ground-truth-cases.md).

`v1` là bản phát triển được giữ để truy vết các lượt chuẩn bị 01–03. Bản `v2` sửa mã đối chứng S3-020 thành C04 và S3-021 thành C05-reverse để khớp catalog khảo sát. Hai bản giữ nguyên baseline, TAM, phép biến đổi và nhãn dự kiến; thay đổi chỉ ở định danh catalog và tên bản dữ liệu. Việc sửa được thực hiện trước lần chạy mutant đầu tiên. Các thư mục kết quả giữ nguyên bản corpus đóng băng của từng lượt.

Bộ dữ liệu được xây dựng từ đặc tả, chưa qua rà soát độc lập hai người. Trường `review.decision=pending` và `evaluationEligible=false` không được đổi chỉ vì các kiểm tra tự động thành công. Không dùng dữ liệu này để tuyên bố độ chính xác tổng quát hoặc tần suất lỗi thực tế.
