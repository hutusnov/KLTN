# Tổng hợp tạm bốn cặp đo TeaStore

Đã hậu kiểm riêng cặp 1–4 theo cùng định nghĩa thực nghiệm khóa phiên bản. Đây là kết quả tạm, chưa đủ sáu cặp theo kế hoạch; lượt làm nóng và các lượt cũ khác môi trường không tính vào bảng.

| Cặp | Full-matrix (giây) | Change-aware (giây) | Giảm thời gian trong cặp | Probe mỗi chiến lược |
|---:|---:|---:|---:|---:|
| 1 | 96,826562 | 96,611629 | 0,222% | 21 |
| 2 | 99,599205 | 99,805475 | −0,207% | 21 |
| 3 | 102,865027 | 102,589850 | 0,268% | 21 |
| 4 | 95,431471 | 93,691344 | 1,823% | 21 |

Mỗi cửa sổ lỗi có 20 quan hệ khớp và một thiếu quyền. Các baseline và cửa sổ khôi phục đều khớp 21/21. Không giảm probe ở cả bốn cặp; chênh lệch thời gian nhỏ và có cặp âm, chưa kết luận tăng tốc hoặc tính ý nghĩa thống kê.

Hậu kiểm bộ ghép đã hoàn tất với mã thoát 0. `results/teastore-locked-pairs-1-4-summary-20261208-01.json` chấp nhận cặp 1–4, ghi thiếu cặp 5–6 và giữ `mainEvaluationEligible=false`. Trung vị mức giảm thời gian tính theo từng cặp là **0,245%**; trung vị giảm probe và số lần thử đều **0%**. Đây là thống kê mô tả tạm của bốn cặp, không phải kết quả cuối của sáu cặp hay tỷ lệ giảm từ hai trung vị thời gian.

Kế hoạch của cặp 4 ghi `selectionRule=namespace-endpoints-v1`, `fallbackReason=null`, chọn toàn bộ 21 quan hệ với lý do thay đổi NetworkPolicy trong namespace. Đây là phạm vi heuristic đã chọn, không phải lỗi buộc quay về full-matrix. `executionStatus=not-run` trong tệp kế hoạch mô tả thời điểm lập kế hoạch; bằng chứng đã thực thi nằm ở OAM và báo cáo runtime, không lấy tệp kế hoạch làm kết quả chạy.

Nhãn của ca `peer-mismatch` trong `cases.json` vẫn có `review.decision=pending`, `evaluationEligible=false`, chưa có người duyệt độc lập. Không dùng bốn lần lặp của cùng ca để tuyên bố độ chính xác trên nhiều loại lỗi, hoặc chất lượng khắc phục bằng mô hình.

Thông số cụm, Pod, replica và cổng: [phụ lục TeaStore](../thong-so-day-du-teastore.md). Các báo cáo [cặp 1](ket-qua-cap-1-moi-truong-khoa.md), [cặp 2](ket-qua-cap-2-moi-truong-khoa.md), [cặp 3](ket-qua-cap-3-moi-truong-khoa.md), [cặp 4](ket-qua-cap-4-moi-truong-khoa.md) dẫn tới dữ liệu gốc và biên nhận thu hồi.

Bộ ghép cục bộ mới: `results/teastore-locked-pairs-1-4-merged-20261208-01/`; `merge.json` lưu nguồn, hash manifest và kiểm tra môi trường của từng lượt. Việc ghép không chạy Kubernetes và không sửa dữ liệu nguồn. Mười bản ghi Python/thư viện khớp; không suy từ đó rằng mức tranh chấp tài nguyên máy chủ hoàn toàn giống nhau.

Cần hoàn tất cặp 5–6 với cấu hình đã khóa, rà soát nhãn độc lập và tổng hợp cuối. Kết nối AWS hiện trả lỗi `Unknown tool`; chưa khởi chạy lab mới trong lúc chưa kiểm kê được tài nguyên.
