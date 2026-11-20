# Bản vá mô hình đã đóng băng cho kiểm tra tích hợp

Nguồn: lượt cục bộ `local-remediation-20261119-06`, Qwen3 4B Q4_K_M qua Ollama 0.40.16; code tạo đề xuất tại commit `7581146a`. Không chỉnh sửa phản hồi mô hình để làm bản vá đạt.

Mỗi ca lưu yêu cầu, phản hồi gốc, thông tin lần gọi và đề xuất qua kiểm tra cục bộ. `prepared-unverified` chưa phải kết quả runtime. Dữ liệu này là mẫu tích hợp đã dùng trong phát triển lời nhắc; không phải tập đánh giá độc lập.

Workflow `AWS runtime lab`, lựa chọn `remediation-model`, triển khai mẫu vào namespace riêng và xác minh các đề xuất này. Không gọi mô hình trên AWS. Bộ xác minh đo lại sai lệch trước sửa, kiểm tra API, đo toàn bộ TAM sau sửa và khôi phục chính sách. Không tự nhập nhánh hay sửa hệ thống vận hành.
