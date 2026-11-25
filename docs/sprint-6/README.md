# Sprint tuần 11–12 — Detection accuracy trên hai ứng dụng

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Phạm vi thực hiện: [mục 6.2](../detection-accuracy-two-apps.md). Mục 6.1 performance và 6.3 tổng hợp giữa kỳ không được tự đánh dấu hoàn tất từ kết quả mục 6.2.

Cập nhật 14/11: đã đồng bộ `main` tại `17e254f8` và tích hợp preflight hạ tầng dùng chung vào runner. [Hồ sơ tích hợp](cap-nhat-main-20261114.md) ghi nhận 194 test và 62 kiểm tra đạt. Sau khởi động Docker, hồi quy TeaStore thu gọn có bốn cửa sổ đo hợp lệ, phát hiện đúng r010 và khôi phục/cleanup thành công. Toàn lượt vẫn `incomplete` vì chỉ có một baseline đầu; không nhập vào cohort benchmark hoặc thay các kết quả dưới đây.

## Kế hoạch và trạng thái

Ngày 18/11 đã bổ sung [rà soát 18 ca mở rộng và gói review nhãn](chuan-bi-mutation-mo-rong-20261118.md), đối chiếu với `main` mới `222d8218`. Kết quả chỉ là chuẩn bị tĩnh; chưa chạy cloud. Planner vẫn chọn toàn TAM, nhãn chưa được duyệt và mục 6.2 tiếp tục `In progress`.

Cập nhật 16/11: đã bổ sung [kế hoạch chuẩn bị cloud cho mục 6.2](ke-hoach-cloud-6-2.md). Chưa xác nhận testbed cloud dành cho đợt này; không tạo tài nguyên hoặc phát sinh phép đo mới. Mục 6.2 giữ **In progress**, với pilot local đã có và đợt cloud chờ môi trường/gói thực thi/review nhãn. Các bảng bên dưới là hồ sơ local lịch sử. File gắn vào sheet: [detection-accuracy-two-apps.md](../detection-accuracy-two-apps.md).

Kế hoạch cố định — `benchmarks/preliminary/s6-plan.json` (local) đối chiếu full-matrix S5 với các lượt change-aware mới, cùng frozen case và cấu hình probe. Nhãn vẫn pending; không đủ điều kiện báo cáo accuracy chính thức.

| Thành phần | Bằng chứng | Trạng thái |
|---|---|---|
| Tích hợp Planner/runtime và experiment runner | Verification — `results/s6-verification-20261111-01/verification.json` (local) | 62 kiểm tra tĩnh và 165 test đạt |
| Bổ sung quản lý lượt bị ngắt | Verification ngày 12/11 — `results/s6-verification-20261112-01/verification.json` (local) | 62 kiểm tra tĩnh và 166 test đạt; kiểm tra hash raw của lượt không có summary |
| Kiểm chứng mã cuối | Verification lần 02 — `results/s6-verification-20261112-02/verification.json` (local) | 62 kiểm tra tĩnh, 166 test đạt; ghép chiến lược có kiểm tra input, control và nhãn |
| Full-matrix tham chiếu | S5 metrics — `results/s5-preliminary-metrics-20261111-01/summary.json` (local) | Hai app, sáu ca đã hoàn tất; dữ liệu tham chiếu có trước lần tích hợp |
| TeaStore lần đầu | Summary — `results/s6-teastore-change-aware-20261111-01/summary/summary.json` (local) | Baseline bị gián đoạn qua đêm, 21 inconclusive; không chạy mutation, cleanup đạt |
| TeaStore lần hai | Hồ sơ khôi phục — `results/s6-interrupted-recovery-20261112-01/recovery.json` (local) | Tiến trình mất trước report baseline; giữ nguyên raw, cleanup namespace đúng UID/run ID |
| TeaStore change-aware chạy lại | Summary — `results/s6-teastore-change-aware-20261112-02/summary/summary.json` (local) | Ba ca đạt, baseline/restore và cleanup thành công |
| Online Boutique change-aware | Summary — `results/s6-online-boutique-change-aware-20261112-01/summary/summary.json` (local) | Ba ca đạt, baseline/restore và cleanup thành công |
| Tổng hợp toàn bộ inventory | Summary — `results/s6-strategy-metrics-20261112-01/summary.json` (local), metric CSV — `results/s6-strategy-metrics-20261112-01/metrics.csv` (local), attrition — `results/s6-strategy-metrics-20261112-01/attrition.csv` (local) | Bốn lượt hợp lệ và hai lượt gián đoạn; hash/replay đã kiểm tra |
| Đối chiếu chiến lược | Báo cáo — `results/s6-strategy-comparison-20261112-01/report.md` (local), ghép ca — `results/s6-strategy-comparison-20261112-01/paired-cases.csv` (local), biểu đồ — `results/s6-strategy-comparison-20261112-01/strategy-confusion.svg` (local) | Sáu cặp ca khớp input/cấu hình/nhãn; số probe giảm 0% |

TeaStore chạy lại từ 13:44:49 đến 14:07:39 UTC ngày 12/11 (20:44:49–21:07:39 giờ Việt Nam). Ba baseline đầu đều 21/21 match. Mutant change-aware cho một under-permission ở ca peer-mismatch, một over-permission ở ca extra-peer và không drift ở ca equivalent-peer; tất cả baseline sau khôi phục đều 21/21 match. Logical plan và OAM của mutant được lưu riêng; không sửa nhãn strategy của lượt full-matrix cũ.

Online Boutique chạy từ 14:08:32 đến 14:36:39 UTC ngày 12/11 (21:08:32–21:36:39 giờ Việt Nam). Ba baseline đầu và mọi baseline trước/sau mutation đều 27/27 match. Change-aware phát hiện under-permission tại r008, over-permission tại r017 và không drift với ca equivalent-peer; cleanup thành công.

Hai lượt change-aware hợp lệ gồm 24 cửa sổ đo: TeaStore có 252 main attempts/1.260 control, Online Boutique có 324 main attempts/1.620 control. Chỉ các cửa sổ mutant đi vào metric detection: 63 và 81 cặp ca–relation. Baseline/restore không được cộng thêm vào mẫu âm. Các lượt full-matrix tham chiếu chạy ngày 11/11; các lượt change-aware hợp lệ chạy ngày 12/11 sau hai lần gián đoạn, vì vậy không dùng thời gian tổng để kết luận hiệu năng giữa chiến lược.

## Kết quả detection theo chiến lược

| Ứng dụng | Chiến lược | Ca hợp lệ | Quan hệ được chấm | TP | FP | FN | TN | Coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| TeaStore | full-matrix | 3 | 63 | 2 | 0 | 0 | 61 | 1 |
| TeaStore | change-aware | 3 | 63 | 2 | 0 | 0 | 61 | 1 |
| Online Boutique | full-matrix | 3 | 81 | 2 | 0 | 0 | 79 | 1 |
| Online Boutique | change-aware | 3 | 81 | 2 | 0 | 0 | 79 | 1 |

Mỗi chiến lược có TP=4, TN=140, FP=FN=0; Precision/Recall/F1=1 và FPR=0 trong sáu ca này. Không có wrong-direction, untested hoặc inconclusive trong các mutant được chấm. `errors.csv` chỉ có header; không quan sát FP/FN trên mẫu nhỏ không chứng minh detector luôn đúng.

Sáu mutation duy nhất được chạy bằng hai chiến lược tạo 12 ca-lượt hợp lệ và 288 cặp ca–relation; không gọi đây là 12 mutation độc lập. Tính cả hai lần TeaStore gián đoạn có 18 ca-lượt được yêu cầu: 12 được chấm, 6 thuộc attrition. Hai lần lỗi không được đổi thành FN/TN do chưa có phép đo mutant hợp lệ; chúng vẫn hiển thị trong inventory và lý do loại trừ.

Mỗi ca TeaStore dùng 21 probe ở cả hai chiến lược; mỗi ca Online Boutique dùng 27 probe. Tổng probe mutant là 144 cho mỗi chiến lược, mức giảm 0%. Kết quả này xác nhận hành vi heuristic mở rộng toàn namespace trên tập ca đang xét; chưa kiểm chứng trường hợp giảm selection hoặc lợi ích hiệu năng.

**Trạng thái mục 6.2:** đã hoàn tất code tích hợp, các phép đo và bảng/biểu đồ đối chiếu trong phạm vi ba ca mỗi app. Chưa nghiệm thu đánh giá accuracy chính thức vì nhãn pending review và độ bao phủ taxonomy còn hẹp. Mục 6.1/6.3 không được đánh dấu hoàn tất từ dữ liệu này.

## Giới hạn diễn giải

Hai lần gián đoạn không được chấm TP/FP/FN/TN. Mỗi lần có ba mutation được yêu cầu nhưng chưa đo hợp lệ: giữ trong attrition, không âm thầm loại khỏi inventory. Lần đầu có cửa sổ baseline 75.458,406 giây, inventory không ổn định và thiếu barrier sau đo; bằng chứng không xác định độc lập nguyên nhân OS sleep. Lần hai không có summary cuối cùng; hồ sơ recovery giữ hash toàn bộ artifact gốc và xác nhận cleanup sau khi khởi động lại Docker. Lý do thử lại lần hai — `benchmarks/preliminary/s6-retry-20261112.json` (local) và lần ba — `benchmarks/preliminary/s6-retry-20261112-02.json` (local) được lưu trước phép đo tương ứng; không đổi nhãn hay cấu hình để đạt kết quả.

Planner hiện dùng phạm vi namespace và chọn toàn bộ relation cho ba ca tích hợp theo kiểm chứng tĩnh. Không thay heuristic để tạo số liệu giảm probe. Kết quả thực nghiệm phải ghi rõ selection thực tế; không khẳng định tiết kiệm hoặc recall tổng quát chỉ từ các ca này. Hai chiến lược chạy tuần tự, không dùng dữ liệu này để thay đánh giá performance có lặp và kiểm soát thứ tự.
