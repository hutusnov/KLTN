# Tổng hợp sáu cặp đo TeaStore

Đã hậu kiểm đủ sáu cặp thực nghiệm trong môi trường khóa phiên bản, không loại cặp nào. Một cặp làm nóng được loại khỏi thống kê theo kế hoạch. Hai cặp chẩn đoán cũ khác môi trường không được gộp. Mỗi cặp so sánh full-matrix và change-aware trên cùng ca `peer-mismatch`; thứ tự thực hiện được cân bằng theo lịch đã lưu.

## Kết quả

| Chỉ số | Full-matrix | Change-aware |
|---|---:|---:|
| Số lượt đo được chấp nhận | 6 | 6 |
| Trung vị thời gian cửa sổ lỗi (giây) | 97,371 | 96,190 |
| Q1–Q3 thời gian (giây) | 96,780–99,178 | 94,979–99,007 |
| Khoảng tứ phân vị (giây) | 2,398 | 4,028 |
| Trung vị số probe / lần thử chính | 21 / 21 | 21 / 21 |

Trung vị mức giảm thời gian **tính riêng trong từng cặp** là **0,648%**, Q1–Q3 là 0,233–1,625 điểm phần trăm. Giá trị này không phải tỷ lệ tính từ hai trung vị thời gian. Tứ phân vị dùng nội suy inclusive của Python; đây chỉ là thống kê mô tả, chưa kiểm định ý nghĩa thống kê.

Cả hai chiến lược đều quan sát 20 quan hệ khớp và 1 quan hệ thiếu quyền trong cửa sổ lỗi; các cửa sổ nền, trước lỗi và sau phục hồi đều khớp 21/21. Chưa giảm số probe ở ca này, do đó chưa có bằng chứng về lợi ích giảm số phép thăm dò. Chênh lệch thời gian nhỏ không đủ để khẳng định tăng tốc đáng kể.

## Nền thực nghiệm và giới hạn

Lab AWS dùng EC2 m7i-flex.large (2 vCPU, RAM danh nghĩa 8 GiB), gp3 30 GiB, kind một control-plane đồng thời chạy ứng dụng, không có worker riêng; Kubernetes v1.33.0 và Cilium 1.18.3. TeaStore gồm 7 Deployment ứng dụng và 3 đối chứng, mỗi Deployment 1 replica; thêm tối đa 7 Pod thăm dò trong cửa sổ được xét. Cổng ứng dụng TCP/3306 và TCP/8080; đối chứng TCP/8090 và TCP/8091. [Phụ lục đầy đủ](../thong-so-day-du-teastore.md) ghi phiên bản, ảnh container, từng thành phần, tài nguyên, cấu hình timeout/retry và nguồn đối chiếu.

Có 14 bản ghi Python/thư viện khớp của lượt làm nóng và sáu cặp; không suy mọi điều kiện máy chủ tương đương. Chỉ đo một ca phát triển với 21 quan hệ TAM, nhãn độc lập còn pending. `mainEvaluationEligible=false`; không dùng để khẳng định độ chính xác tổng quát hoặc hiệu quả ở quy mô lớn. CPU/RSS ghi trong từng lượt chỉ thuộc tiến trình điều phối, không phải toàn cụm hoặc đỉnh RAM.

## Bằng chứng và tái lập

- Bộ ghép: `results/teastore-locked-pairs-1-6-merged-20261209-01/`; `merge.json` giữ nguồn và mã băm, kiểm tra 14 bản ghi môi trường.
- Kết quả: `results/teastore-locked-pairs-1-6-summary-20261209-01.json`; `excluded=[]`, `warmupExcluded=true`.
- Lệnh đã chạy: `python scripts/summarize_paired_experiment.py --input results/teastore-locked-pairs-1-6-merged-20261209-01 --output results/teastore-locked-pairs-1-6-summary-20261209-01.json`, với `PYTHONPATH=src`; mã thoát 0. Khi tái lập phải chọn tên đầu ra mới.
- Các lượt có biên nhận xuất bằng chứng và thu hồi. Cặp 6 đã được kiểm kê EC2/EBS độc lập, kết quả không còn máy/ổ; xem `results/teastore-locked-pair-6-48097466022/cleanup-independent.json`. Không suy toàn project không còn chi phí.

Bước tiếp theo là xác minh bản vá TeaStore theo quy tắc trên cụm tạm, dùng quan sát mới trong namespace cô lập, kiểm tra sửa đúng lỗi và không phát sinh sai lệch khác. [Lượt đầu](khac-phuc-teastore-luot-dau.md) hết thời hạn trước khi hoàn tất xác minh; [lượt hai](khac-phuc-teastore-luot-hai.md) ghi tiến độ mới. Chưa báo khắc phục thành công khi thiếu bằng chứng trước/sau.
