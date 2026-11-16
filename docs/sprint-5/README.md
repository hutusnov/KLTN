# Sprint tuần 9–10 — Mutation benchmark và metric sơ bộ

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

## Phạm vi theo sheet

Cập nhật 16/11/2026: hai mục 5.3 và 5.4 đã có sản phẩm đáp ứng phạm vi benchmark và số liệu **sơ bộ** trên hai ứng dụng. Đã kiểm tra lại hash/replay của hai lượt 11/11; kết quả không đổi. [Bộ bảng, hình và bản trích audit đã xuất bản](evidence-20261116/README.md) cho phép đọc trực tiếp trên GitHub. Các đoạn nói “local” bên dưới chỉ vị trí hồ sơ đầy đủ; raw và mã bổ sung vẫn chưa xuất bản. Không phát sinh phép đo runtime mới ngày 16/11.

| Mục | File gắn vào sheet | Trạng thái trong phạm vi sơ bộ |
|---|---|---|
| 5.3 — Chạy mutation benchmark sơ bộ | [preliminary-mutation-benchmark.md](../preliminary-mutation-benchmark.md) | Hoàn thành sáu ca full-matrix trên hai baseline đã xác nhận |
| 5.4 — Tính Precision, Recall, F1 và FPR | [benchmark-metrics.md](../benchmark-metrics.md) | Hoàn thành bảng, confusion matrix, biểu đồ và phân tích giới hạn |

Nhãn chưa được review độc lập nên cả hai mục chưa cung cấp kết quả accuracy chính thức. Không thay đổi trạng thái công việc CI gate hoặc báo cáo CI của mục 5.1/5.2.

- [5.3 — Chạy mutation benchmark sơ bộ](../preliminary-mutation-benchmark.md).
- [5.4 — Tính Precision, Recall, F1 và FPR](../benchmark-metrics.md).

Giữ TAM/OAM `netpolguard/v1alpha1`, raw runtime và artifact replay riêng. Phần báo cáo tạo ra dữ liệu có thể tích hợp CI; không coi đó là hoàn thành workflow GitHub Actions thuộc mục 5.1/5.2.

## Tình trạng thực nghiệm ngày 11/11/2026

Kế hoạch: s5-plan.json — `benchmarks/preliminary/s5-plan.json` (local). TeaStore và Online Boutique đã hoàn tất tuần tự, ba ca mỗi ứng dụng; cả hai cleanup thành công. Kết quả thuộc phạm vi benchmark sơ bộ full-matrix với nhãn pending, không phải đánh giá chính thức.

| Loại bằng chứng | Liên kết | Ý nghĩa |
|---|---|---|
| Phân tích lại lịch sử | Metric — `results/s5-historical-metrics-20261111-01/summary.json` (local) | Sáu ca từ hai lượt hoàn chỉnh tháng 10, 144 cặp ca–relation, TP=4/TN=140, FP=FN=0; không phải đo mới |
| Biểu đồ từ dữ liệu lịch sử | Confusion matrix — `results/s5-historical-charts-20261111-01/confusion-by-mutation.svg` (local), metric theo app — `results/s5-historical-charts-20261111-01/metrics-by-application.svg` (local) | Tạo từ summary đã kiểm tra hash; không phát sinh phép đo |
| Kiểm chứng phần mềm | Verification — `results/s5-verification-20261111-01/verification.json` (local), log test — `results/s5-verification-20261111-01/tests.txt` (local) | 62 kiểm tra tĩnh và 157 unit/regression test đạt; không thay baseline runtime |
| Tương thích Planner/runtime | Verification — `results/s5-compatibility-20261111-01/verification.json` (local) | Overlay độc lập với `f03ac42`: 157 test hồi quy và 6 test Planner đạt; không merge nhánh |
| Lượt TeaStore mới | Runtime — `results/s5-teastore-20261111-01/summary/summary.json` (local), metric đã replay — `results/s5-teastore-metrics-20261111-01/summary.json` (local) | Ba ca đạt; TP=2, TN=61, FP=FN=0; cleanup thành công |
| Lượt Online Boutique mới | Runtime — `results/s5-online-boutique-20261111-01/summary/summary.json` (local) | Ba ca đạt; TP=2, TN=79, FP=FN=0; cleanup thành công |
| Tổng hợp hai lượt mới | Summary — `results/s5-preliminary-metrics-20261111-01/summary.json` (local), CSV — `results/s5-preliminary-metrics-20261111-01/metrics.csv` (local), phân tích lỗi — `results/s5-preliminary-metrics-20261111-01/errors.csv` (local) | Hash và OAM replay đạt; sáu ca được chấm, không có ca bị loại trong cohort mới |
| Biểu đồ số liệu mới | Confusion matrix — `results/s5-preliminary-charts-20261111-01/confusion-by-mutation.svg` (local), metric theo app — `results/s5-preliminary-charts-20261111-01/metrics-by-application.svg` (local) | PNG/SVG có provenance riêng; chỉ số sơ bộ, không phải đánh giá chính thức |

TeaStore chạy từ 14:22:01 đến 14:44:49 UTC ngày 11/11 (21:22:01–21:44:49 giờ Việt Nam). Ba baseline đầu đều 21/21 match. Ca `peer-mismatch` phát hiện under-permission tại r010, `extra-peer` phát hiện over-permission tại r015, `equivalent-peer` giữ 21 match. Mỗi baseline trước và sau mutation đều khớp toàn bộ TAM. Có 12 cửa sổ đo, 252 main attempts và 1.260 control; metric mutant chỉ dùng 63 cặp ca–relation, không cộng baseline thành mẫu âm.

Online Boutique chạy từ 14:51:57 đến 15:20:05 UTC ngày 11/11 (21:51:57–22:20:05 giờ Việt Nam). Ba baseline đầu đều 27/27 match. Ca `peer-mismatch` phát hiện under-permission tại r008, `extra-peer` phát hiện over-permission tại r017, `equivalent-peer` giữ 27 match. Tất cả baseline trước/sau mutation đều 27/27 match. Có 12 cửa sổ đo, 324 main attempts và 1.620 control; metric mutant dùng 81 cặp ca–relation.

Tổng hai lượt mới có 24 cửa sổ đo, 576 main attempts và 2.880 control. Sáu mutant tạo 144 cặp ca–relation để chấm: TP=4, FP=0, FN=0, TN=140. Chỉ có bốn relation dương trên bốn ca; không diễn giải 144 relation là 144 mutation độc lập. Kết quả mới trùng số đếm lịch sử nhưng là hai lượt runtime riêng, không cộng hai đợt để nhân đôi kích thước mẫu.

## Phần còn thiếu

Nhãn chưa được review độc lập; Train Ticket chưa có testbed đủ tài nguyên; cohort này chưa đo change-aware và chưa bao phủ taxonomy đầy đủ. Các thiếu sót này giới hạn kết luận sơ bộ, không được diễn giải thành độ chính xác tổng quát hoặc hoàn thành đánh giá chính thức.

## Đối chiếu phiên bản và hợp đồng

Ghi chú 14/11: đoạn dưới mô tả thời điểm 11/11. Hiện `main` đã cập nhật đến `17e254f8`, có preflight và tích hợp Planner/runtime; xem [hồ sơ đồng bộ mới](../sprint-6/cap-nhat-main-20261114.md). Bằng chứng benchmark cũ vẫn gắn với mã nguồn đã đóng băng của từng lượt.

Đã fetch GitHub và kiểm tra main tại `78702aae4402a9511f404717250258aef153b329`; không có commit mới để fast-forward ở thời điểm bắt đầu. Nhánh `feature/runtime-orchestration` tại `f03ac42461ebec6973b4e9c559357fed417ed0c2` có API chọn relation và strategy. Kiểm chứng tương thích dùng bản sao nguồn hiện tại, thay đúng `runtime/runner.py` và `cli.py` từ commit này, chạy test hồi quy và sáu test `test_runtime_planning.py` trong thư mục riêng. Không thay runtime đang đo.

Mười một tài liệu trong `Desktop/DOCS FROM HUU TU/docs` đã được đối chiếu; SHA-256 lưu trong verification tương thích. Những yêu cầu giữ nguyên gồm TAM đầy đủ, relation không đo là untested, empty plan không được pass, phân biệt kết quả kết nối với trạng thái lifecycle, và không dùng báo cáo thiếu bằng chứng như baseline đạt. Các file preflight/lab acceptance được mô tả trong docs ngày 05/11 chưa hiện diện ở source GitHub đã fetch; không tuyên bố đã tích hợp những file đó.

Benchmark dùng API full-matrix hiện có, còn bộ tổng hợp đọc trực tiếp strategy trong OAM và giữ nhóm metric riêng. Điều này giữ tương thích dữ liệu với Planner/runtime mà không gán dữ liệu full-matrix thành phép đo change-aware.
