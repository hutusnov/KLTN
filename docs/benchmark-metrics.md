# Job 5.4 — Precision, Recall, F1 và FPR

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

## Yêu cầu

### Đối chiếu mục 5.4 ngày 16/11/2026

Đã hiện thực phép tính Precision, Recall, F1, FPR, coverage và confusion matrix; có phân nhóm theo ứng dụng, mutation category, strategy và tổ hợp ba chiều. Đã xuất bảng, biểu đồ và danh sách lỗi/loại trừ. **Mục 5.4 hoàn thành ở mức số liệu sơ bộ**; toàn bộ kết quả vẫn mang `mainEvaluationEligible=false` do nhãn chưa được duyệt độc lập. Cohort tuần 9–10 chỉ có `full-matrix`; không tạo hàng change-aware không có dữ liệu.

Rà soát ngày 16/11 tái kiểm tra hash và replay OAM từ runtime ngày 11/11. Micro và các nhóm metric khớp bản tổng hợp gốc; 9 unit test chuyên biệt của bộ tổng hợp đạt, gồm nhãn bất đồng vẫn được chấm, missed positive, sai hướng, dữ liệu thiếu, hash sai và attrition. Đây là kiểm tra phần mềm/phân tích lại, không phải lượt runtime mới hoặc review độc lập nhãn. Log runtime không bị thay đổi.

Các sản phẩm có thể đọc trực tiếp trên GitHub:

- [Bảng metric theo ứng dụng, mutation và strategy](sprint-5/evidence-20261116/metrics.csv).
- [Bản trích confusion matrix, run ID, thời gian và SHA-256](sprint-5/evidence-20261116/audit-summary.json).
- [Danh sách FP/FN/sai hướng](sprint-5/evidence-20261116/errors.csv) và [ca bị loại](sprint-5/evidence-20261116/attrition.csv): chỉ có header trong cohort này, không phải file bị thiếu.
- [Confusion matrix theo nhóm mutation](sprint-5/evidence-20261116/confusion-by-mutation.svg) và [biểu đồ metric theo ứng dụng](sprint-5/evidence-20261116/metrics-by-application.svg).

Các bảng và hình là bản sao byte-identical của sản phẩm đã đóng băng ngày 11/11; bản audit 16/11 ghi nguồn và hash để truy vết. Raw và mã analyzer bổ sung chưa xuất bản theo phạm vi chỉ cập nhật docs. Các file trong `docs` không đủ để tự chạy lại toàn bộ kiểm chứng hash/OAM nếu thiếu raw local.

![Metric sơ bộ theo ứng dụng; nhãn chưa được duyệt độc lập](sprint-5/evidence-20261116/metrics-by-application.svg)

### Kết quả cohort ngày 11/11 đã kiểm tra lại

| Nhóm mutation | Ca | Cặp ca–relation | TP | FP | FN | TN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M08 — peer mismatch | 2 | 48 | 2 | 0 | 0 | 46 | 1 | 1 | 1 | 0 |
| M05 — thêm peer | 2 | 48 | 2 | 0 | 0 | 46 | 1 | 1 | 1 | 0 |
| C04-style — tương đương | 2 | 48 | 0 | 0 | 0 | 48 | N/A | N/A | N/A | 0 |
| Micro | 6 | 144 | 4 | 0 | 0 | 140 | 1 | 1 | 1 | 0 |

Coverage bằng 1; không có relation untested/inconclusive hoặc sai hướng trong sáu ca được chấm. Chỉ có bốn relation dương; không diễn giải Precision/Recall/F1 bằng 1 thành độ chính xác 100% cho mọi loại lỗi. Không cộng các lần đọc lại dữ liệu vào cỡ mẫu thực nghiệm.

Kết quả này bổ sung phần accuracy sơ bộ cho [báo cáo CI](ci-report-artifacts.md), không thay thế mã thoát hay điều kiện nghiệm thu CI. Thời gian điều phối, số probe, số attempt và cỡ mẫu ca–relation là các đại lượng khác nhau, không dùng thay thế lẫn nhau.

Tổng hợp số liệu theo ứng dụng, nhóm mutation và chiến lược probe; lưu bảng, biểu đồ và các trường hợp false positive/false negative để phân tích. Kết quả sơ bộ phải truy ngược được tới ca, relation, OAM và report. Nhãn chưa duyệt không được trình bày như ground truth chính thức.

## Cơ sở và quy ước tính

Mẫu dương là relation có drift dự kiến (`over-permission` hoặc `under-permission`). Một cảnh báo drift được tính là phát hiện dương. Khi nhãn và kết quả đều không có drift, đó là TN. Phân loại sai hướng vẫn là TP trong bài toán phát hiện nhị phân nhưng là lỗi ở ma trận phân loại và ở metric theo hướng.

| Đại lượng | Công thức | Câu hỏi được trả lời |
|---|---|---|
| Precision | TP / (TP + FP) | Trong các cảnh báo, bao nhiêu cảnh báo đúng? |
| Recall | TP / (TP + FN) | Trong các drift dự kiến, bao nhiêu được phát hiện? |
| F1 | 2TP / (2TP + FP + FN) | Precision và recall cân bằng ở mức nào? |
| FPR | FP / (FP + TN) | Trong quan hệ không drift, bao nhiêu bị báo nhầm? |
| Coverage | Relation quan sát được / toàn bộ relation khai báo được chấm | Có bao nhiêu relation đủ dữ liệu phân loại? |

Mẫu số bằng 0 cho kết quả `null` trong JSON, ô trống trong CSV và `N/A` trong báo cáo. Ví dụ ca tương đương không có drift: recall không xác định, không phải 100%.

Metric `detection` tính trên toàn bộ relation TAM của các ca đo hợp lệ. Nếu relation dương bị bỏ qua hoặc inconclusive thì tính FN. Với relation âm chưa quan sát, TN chỉ mang nghĩa **không phát cảnh báo**, không mang nghĩa kết nối đã được xác nhận đúng. Vì vậy luôn báo kèm `observedOnlyDetection`, coverage, số `untested` và `inconclusive`. Cả cửa sổ đo không hợp lệ được đưa vào attrition; không chấm giả từ một phép đo thất bại.

Micro cộng TP/FP/FN/TN rồi tính tỷ lệ. Macro theo ứng dụng lấy trung bình metric xác định của các ứng dụng, đồng thời ghi số ứng dụng có giá trị; không gán N/A bằng 0. `caseHitRate` yêu cầu ít nhất một affected relation được phát hiện; `allAffectedHitRate` yêu cầu tất cả. Số ca duy nhất tách khỏi số ca-lượt để không coi thực nghiệm lặp là mutation độc lập.

## Nội dung thực hiện

- benchmark.py — `src/netpolguard/experiments/benchmark.py` (local): kiểm tra hash và replay; group theo app, operator, strategy và tổ hợp ba chiều; confusion matrix gồm ba nhãn kỳ vọng và năm nhãn kết quả.
- summarize_s5.py — `scripts/summarize_s5.py` (local): xuất `summary.json`, `measurements.json`, `relations.csv`, `metrics.csv`, `errors.csv`, `attrition.csv`, `report.md` và hash.
- plot_s5.py — `scripts/plot_s5.py` (local): tạo PNG/SVG từ summary đã kiểm tra hash, giữ provenance và phiên bản thư viện; không đo runtime và không sửa nhãn.
- test_benchmark.py — `tests/test_benchmark.py` (local): kiểm tra missed positive, sai hướng, N/A, case lặp, baseline lỗi, summary cũ thiếu dữ liệu, hash sai và replay không khớp. Fixture sửa để kiểm thử không phải bằng chứng runtime.

Các trường `strategy`, `tamSha256` và classification dùng hợp đồng OAM hiện có, không thêm một định dạng riêng thay cho CLI. Artifact tổng hợp có thể được thu vào CI sau này; bản thân việc tạo báo cáo chưa phải tích hợp GitHub Actions/CI gate.

## Cách tái lập

Sau khi các lượt runtime đã hoàn tất:

```powershell
.venv/Scripts/python.exe scripts/summarize_s5.py --run results/s5-teastore-20261111-01 --run results/s5-online-boutique-20261111-01 --output results/s5-preliminary-metrics-NEW --evidence-use new-cohort
```

Đối với dữ liệu cũ, truyền từng lượt đã lưu bằng `--run` và dùng `--evidence-use historical-reanalysis`. Không gộp dữ liệu cũ và mới để tăng kích thước mẫu độc lập. `--run` phải bao gồm các lần thực sự đã thử trong cohort, kể cả lần lỗi; chưa hoàn thành summary/hash thì chờ runner kết thúc thay vì lược bỏ.

Biểu đồ cần Matplotlib 3.10.7 cùng các phụ thuộc được khóa ở plot-requirements.txt — `benchmarks/preliminary/plot-requirements.txt` (local). Với `uv` đã cài, chuẩn bị thư viện vào `tmp/plot-tools`, rồi chạy:

```powershell
uv pip install --python .venv/Scripts/python.exe --target tmp/plot-tools -r benchmarks/preliminary/plot-requirements.txt
$env:PYTHONPATH = (Resolve-Path tmp/plot-tools).Path
.venv/Scripts/python.exe scripts/plot_s5.py --source results/s5-preliminary-metrics-NEW --output results/s5-preliminary-charts-NEW
Remove-Item Env:PYTHONPATH
```

Thư mục biểu đồ tách khỏi summary đã đóng băng. Lệnh tổng hợp thành công chỉ có nghĩa phân tích artifact hoàn tất; phải đọc `runs`, `attrition`, coverage và metric để biết mức độ thực nghiệm, không dùng exit 0 của lệnh này thay CI gate.

## Kết quả sơ bộ và phân tích lỗi

Dữ liệu lịch sử được replay — `results/s5-historical-metrics-20261111-01/summary.json` (local) có:

| Ứng dụng | Ca | Quan hệ được chấm | TP | FP | FN | TN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| TeaStore | 3 | 63 | 2 | 0 | 0 | 61 | 1 | 1 | 1 | 0 |
| Online Boutique | 3 | 81 | 2 | 0 | 0 | 79 | 1 | 1 | 1 | 0 |
| Micro | 6 | 144 | 4 | 0 | 0 | 140 | 1 | 1 | 1 | 0 |

Theo nhóm: M08 có TP=2/TN=46; M05 có TP=2/TN=46; C04-style có TN=48 và precision/recall/F1 không xác định. Chỉ có nhóm chiến lược `full-matrix`; không có metric change-aware. Không quan sát FP/FN hoặc sai hướng trong sáu ca này, nên `errors.csv` chỉ có header. Đây là số mẫu dương rất nhỏ; giá trị 1 không có nghĩa detector đạt 100% với taxonomy hay ứng dụng bất kỳ.

Khi có lỗi, tra `errors.csv` → `reportPath`/`oamPath` → evidence/control và policy trước/sau của ca. Phân biệt nhãn dự kiến sai, lỗi comparator, thiếu probe do selection và bất ổn hạ tầng. Không sửa nhãn chỉ để khớp quan sát; mọi hiệu chỉnh phải có review và một phiên bản dữ liệu mới.

**Cohort runtime mới ngày 11/11:** summary — `results/s5-preliminary-metrics-20261111-01/summary.json` (local) cho cùng số đếm với bảng lịch sử trên: TeaStore TP=2/TN=61, Online Boutique TP=2/TN=79, không có FP/FN/sai hướng hoặc thiếu quan sát trong các ca này. Hai lượt mới có sáu ca được chấm, không có ca bị loại; vẫn không có Train Ticket/change-aware. Confusion matrix theo mutation — `results/s5-preliminary-charts-20261111-01/confusion-by-mutation.svg` (local) và biểu đồ metric theo ứng dụng — `results/s5-preliminary-charts-20261111-01/metrics-by-application.svg` (local) được tạo từ summary mới đã kiểm tra hash. Dữ liệu cũ và mới giữ riêng; không cộng thành 12 ca độc lập. Thời gian và bằng chứng runtime tại [Sprint 5](sprint-5/README.md).

## Giới hạn và công việc còn lại

Chưa đánh giá đủ taxonomy, chưa có Train Ticket, chưa có so sánh nhiều chiến lược và chưa duyệt nhãn độc lập. Không tính confidence interval từ các relation phụ thuộc trong cùng mutation như thể các mẫu độc lập. Cần mở rộng corpus, chốt đơn vị resampling ở cấp ca, rồi mới thực hiện đánh giá chính thức và phân tích hiệu năng.

## Tài liệu tham khảo

- [Thiết kế nghiên cứu](../research-design/research-design.md).
- [Bộ chấm ca và quy ước thiếu dữ liệu](../src/netpolguard/mutations/scoring.py).
- [Ground-truth mutation cases](ground-truth-cases.md).
- [OAM v1alpha1](oam-v1alpha1.md), [Job 5.3](preliminary-mutation-benchmark.md).
