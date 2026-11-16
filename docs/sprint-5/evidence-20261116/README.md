# Bản trích bằng chứng benchmark sơ bộ tuần 9–10

## Phạm vi

Bộ tài liệu xuất bản ngày 16/11/2026 phục vụ [mục 5.3](../../preliminary-mutation-benchmark.md) và [mục 5.4](../../benchmark-metrics.md). Dữ liệu runtime được đo ngày 11/11 trên TeaStore và Online Boutique. Ngày 16/11 chỉ kiểm tra lại hash, replay comparator và đối chiếu kết quả; không triển khai ứng dụng hay tạo phép đo kết nối mới.

## Nội dung và khả năng tái lập

`audit-summary.json` ghi run ID, thời gian, hash manifest artifact, micro metric, confusion matrix, các nhóm metric và nguồn từng file được sao chép. `metrics.csv`, `errors.csv`, `attrition.csv` cùng hai hình SVG giữ nguyên byte từ bản tổng hợp/biểu đồ ngày 11/11. Các SHA-256 tương ứng nằm trong trường `files` của bản audit. Bảng errors và attrition chỉ có header do cohort này không ghi nhận lỗi phân loại hoặc ca bị loại.

Để tái lập phép phân tích đầy đủ cần hai thư mục raw runtime `results/s5-teastore-20261111-01`, `results/s5-online-boutique-20261111-01` và mã analyzer local tương ứng; lệnh ở mục 5.4. Hồ sơ phân tích lại mới được lưu riêng tại `results/s5-review-metrics-20261116-01`. Không ghi đè hồ sơ gốc. Đợt xuất bản này chỉ đưa sản phẩm tài liệu vào `docs`, chưa đưa raw hay mã bổ sung lên GitHub.

## Kết luận và giới hạn

Hai lượt hoàn chỉnh, sáu ca ứng dụng, 144 cặp ca–relation: TP=4, TN=140, FP=FN=0, coverage=1. Các nhóm C04-style không có mẫu dương nên Precision/Recall/F1 là N/A. Nhãn vẫn pending; số liệu mang tính diagnostic, chưa đủ điều kiện đánh giá chính thức. Bộ trích không thay thế raw evidence, không mở rộng kết luận sang Train Ticket, toàn taxonomy hoặc chiến lược change-aware.

## Tham chiếu

- [Ground-truth cases](../../ground-truth-cases.md).
- [Báo cáo CI và phân biệt historical replay](../../ci-report-artifacts.md).
