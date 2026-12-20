# NetPolGuard · Hồ sơ kết quả ngày 20/12/2026

Cơ sở đối chiếu là phiên bản [b7a9fc76](https://github.com/hutusnov/KLTN/commit/b7a9fc76). Chỉ mục này liên kết tài liệu theo số mục trong bảng tiến độ. Các liên kết kết quả cũ giữ nguyên phạm vi của từng đợt.

| Mục | Tài liệu | Phạm vi |
|---|---|---|
| 1.2 | [Khảo sát lỗi](../networkpolicy-mutation-research.md) | Cơ sở phân loại |
| 2.3 | [Pod thăm dò](../Muc_2_3_Probe_Pod_Chuyen_Dung.md) | Đo độc lập với container ứng dụng |
| 2.4 | [Sẵn sàng và hội tụ](../Muc_2_4_Readiness_Policy_Hieu_Luc.md) | Điều kiện bắt đầu đo |
| 3.3 | [Toán tử](../mutation-operators.md) | Dạng thay đổi và hệ quả |
| 3.4 | [Nhãn kỳ vọng](../ground-truth-cases.md) | Cần đối chiếu phiếu cá nhân |
| 4.3 | [Ứng dụng](../benchmark-applications.md) | [Train Ticket](../experiments/train-ticket-pilot.md) mới đo từng phần |
| 4.4 | [Bộ chạy](../mutation-experiment-runner.md) | Áp thay đổi, lưu và khôi phục |
| 5.3 | [Thử nghiệm ban đầu](../preliminary-mutation-benchmark.md) | Giữ riêng đợt đầu |
| 5.4 | [Chỉ số](../benchmark-metrics.md) | Phương pháp chấm |
| 6.2 | [Hai ứng dụng](detection.md) | Tính lại 180 cặp |
| 7.2 | [Bộ quy tắc](../experiments/rq3-history.md) | Bằng chứng lịch sử |
| 7.3 | [Đề xuất cục bộ](../sprint-8/grouped/model.md) | Hai đầu vào nhiều nguồn |
| 7.4 | [Chất lượng bản vá](../sprint-8/grouped/quality.md) | Giới hạn của 30 ca E4 |
| 8.3 | [So sánh ghép cặp](../sprint-8/grouped/README.md) | Thí điểm, chưa khóa dữ liệu |
| 9.1 | [Hiệu năng](performance.md) | Thời gian và độ bao phủ |
| 9.2 | [Độ chính xác](accuracy.md) | Nhãn sơ bộ và lỗi khi sửa |
| 9.3 | [Demo](demo.md) | Tái lập ngoại tuyến |

## Điều kiện chốt kết quả

[Hồ sơ bàn giao](../ban-giao-viet.md) yêu cầu hai người nộp phiếu riêng. Không dùng bản gợi ý làm phiếu người đánh giá. Khi đã tiếp xúc kết quả, khai báo phạm vi đã thấy. Nếu tính độc lập không bảo đảm, giữ nhãn sơ bộ hoặc tổ chức rà soát mới. Không dùng tài liệu có kết quả này làm đề bài cho người cần đánh giá mù.

Sau khi nộp phiếu, thực hiện riêng bài tự cấu hình ứng dụng, kiểm tra [sáu cặp EKS](../eks/runs/e1-vs-ec2.csv) theo hồ sơ. Không tính sáu cặp vào 180 cặp EC2. Với đánh giá khắc phục, cần tập tách biệt, xác minh API, đo toàn bộ trước và sau, kiểm tra hoàn tác rồi mới khóa kết quả.
