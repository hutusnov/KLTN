# Job 6.2 — Detection accuracy trên TeaStore và Online Boutique

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

## Yêu cầu và phạm vi

### Chuẩn bị bổ sung ngày 18/11/2026

Đã đối chiếu tập mở rộng với `main` tại `222d8218`: 18 ca trên TeaStore/Online Boutique khớp reference model, affected relation nằm trong selection; mọi ca vẫn chọn toàn TAM. Đã tạo gói review với nguồn bất biến, nhãn ứng viên tách riêng và bốn biểu mẫu trống. [Hồ sơ chuẩn bị và giới hạn](sprint-6/chuan-bi-mutation-mo-rong-20261118.md) dẫn tới bản trích hash/kết quả. Đây là kiểm tra offline, không có runtime cloud hoặc reviewer hoàn tất; không thay đổi trạng thái nghiệm thu mục 6.2.

### Trạng thái chuẩn bị ngày 16/11/2026

Mục 6.2 đã có pilot local ngày 11–12/11 và kết quả đối chiếu bên dưới. Chưa có testbed cloud được xác nhận cho đợt mới; không tạo tài nguyên hoặc chạy lại ứng dụng trong lần cập nhật này. [Kế hoạch thực nghiệm cloud](sprint-6/ke-hoach-cloud-6-2.md) quy định cohort, điều kiện môi trường, cùng phiên bản mã cho hai chiến lược, thứ tự chạy, yêu cầu raw và tiêu chí nghiệm thu. Trạng thái hiện tại là **In progress: pilot local có bằng chứng; đợt cloud đang chuẩn bị, chờ testbed và review nhãn**.

Phần thực hiện và số liệu dưới đây mô tả hồ sơ local lịch sử, không phải kết quả cloud tuần 11–12. Phần mở rộng adapter/analyzer vẫn ở local; tích hợp CLI/Planner/runtime chính đã có trên `main` theo [hồ sơ tích hợp](runtime-planner-integration.md). Cần đóng băng gói thực thi đầy đủ trước khi chạy cloud, không suy rằng commit chỉ cập nhật tài liệu đã xuất bản toàn bộ mã benchmark.

Tuần 11–12 yêu cầu chạy mutation benchmark trên hai ứng dụng, phân tích detection accuracy theo lỗi và ứng dụng, tách full-matrix khỏi change-aware. Kết quả cần giữ nguyên hợp đồng TAM/OAM `netpolguard/v1alpha1`, có thể truy ngược tới raw evidence, và phân biệt kết quả chưa quan sát với match.

Phạm vi hiện tại là sáu ca tích hợp, ba ca trên mỗi ứng dụng: M08/peer-mismatch, M05/extra-peer và C04-style/equivalent-peer. Đây là phép kiểm chứng hai chiến lược trên các nhãn dự kiến đang pending; chưa đủ điều kiện công nhận đánh giá accuracy chính thức của toàn taxonomy. Không đưa Train Ticket vào mẫu của mục 6.2 vì sheet chỉ yêu cầu TeaStore và Online Boutique.

## Cơ sở phương pháp

TAM là ý định bất biến. Planner chỉ chọn relation cần đo; relation bị bỏ qua không được chuyển thành match và không được loại khỏi mẫu dương khi tính recall. OAM giữ hash TAM đầy đủ, strategy thực sự được dùng và danh sách phép đo. Plan rỗng không tạo socket giả, không được pass CI; nếu bỏ qua relation dương thì phải phản ánh false negative trong metric trên toàn TAM.

Heuristic `namespace-endpoints-v1` mở rộng phạm vi theo namespace của tài nguyên thay đổi. Các ứng dụng trong cohort hiện nằm trong một namespace; ba mutation hiện có đều dẫn đến chọn toàn bộ relation theo kiểm tra tĩnh. Do đó change-aware có thể bằng full-matrix về số probe. Đây là hạn chế độ chọn lọc của heuristic trên tập ca này, không phải bằng chứng sai thuật toán hoặc bảo đảm recall với mọi thay đổi.

Nhãn expected drift được đóng băng trước phép đo; không sử dụng output full-matrix để sinh nhãn cho change-aware. Metric nhị phân, metric theo hướng, coverage, N/A và attrition tuân theo [Job 5.4](benchmark-metrics.md). Đơn vị so sánh là cùng app/case/TAM/baseline/mutant, không phải các gói tin độc lập.

## Nội dung đã thực hiện

Tích hợp đúng ba file của commit `f03ac42461ebec6973b4e9c559357fed417ed0c2`: `src/netpolguard/runtime/runner.py`, `src/netpolguard/cli.py` và `tests/test_runtime_planning.py`. Các thay đổi thêm lựa chọn relation/strategy, giữ TAM gốc, lưu plan và xử lý empty plan. Không thay toàn bộ nhánh hoặc ghi đè các phần runner/profile hiện có.

[Experiment runner](../src/netpolguard/experiments/runner.py) nhận `strategy`; baseline ban đầu, trước mutation và sau khôi phục luôn full-matrix. Với mutant change-aware, runner đọc snapshot before/after đã lưu, ghép cùng workload/control không đổi, gọi Planner rồi truyền relation được chọn vào runtime. Mỗi cửa sổ lưu `logical-plan.json`, provenance Planner và selection runtime. Kiểm tra live policy trước/sau áp dụng và revision barrier vẫn được thực hiện bởi cơ chế cũ.

Bộ tổng hợp — `src/netpolguard/experiments/benchmark.py` (local) giữ valid empty plan như kết quả untested để đếm FN; lỗi lifecycle thực sự vẫn là attrition. Script so sánh — `scripts/compare_s6.py` (local) từ chối ghép ca khác hash TAM/baseline/mutant, tách số probe và metric theo chiến lược, giữ các cặp thiếu phép đo thay vì âm thầm bỏ qua. Không suy số probe giảm từ thời gian chạy.

## Thiết kế thực nghiệm và tái lập

Kế hoạch S6 — `benchmarks/preliminary/s6-plan.json` (local) cố định trước lượt change-aware: cùng bundle/image, seed 20261111, ba baseline ban đầu, một attempt/endpoint, CPU probe 1000m và readiness timeout 600 giây.

Hai lượt full-matrix tham chiếu là `s5-teastore-20261111-01` và `s5-online-boutique-20261111-01`, đã hoàn tất trước khi tích hợp Planner. Hai lượt change-aware chạy mới trên cùng lab. Đây là so sánh tuần tự có đối chiếu input và kiểm thử tương thích; không phải cặp đo đồng thời hay thiết kế ngẫu nhiên. Thay đổi adapter và thời điểm chạy là yếu tố gây nhiễu cần giữ trong diễn giải, đặc biệt đối với thời gian. Không công bố median/p95 từ mỗi ca chỉ có một lượt.

Chạy lần lượt, mỗi output phải là thư mục mới:

```powershell
.venv/Scripts/python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/teastore/generated --output results/s6-teastore-change-aware-NEW --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261111 --probe-cpu-limit 1000m --wait-timeout 600 --strategy change-aware
.venv/Scripts/python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/online-boutique/generated --output results/s6-online-boutique-change-aware-NEW --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261111 --probe-cpu-limit 1000m --wait-timeout 600 --strategy change-aware
```

Chỉ chạy app thứ hai sau khi app thứ nhất kết thúc và cleanup được xác nhận. Để tạo lượt full-matrix mới cùng phiên bản mã, dùng `--strategy full-matrix` với output khác; không sửa nhãn strategy trong OAM cũ.

Sau khi đủ summary cuối cùng và manifest hash:

```powershell
.venv/Scripts/python.exe scripts/summarize_s5.py --run results/s5-teastore-20261111-01 --run results/s5-online-boutique-20261111-01 --run results/s6-teastore-change-aware-20261111-01 --run results/s6-teastore-change-aware-20261112-02 --run results/s6-online-boutique-change-aware-20261112-01 --recovery results/s6-interrupted-recovery-20261112-01 --output results/s6-strategy-metrics-NEW --evidence-use strategy-comparison
$env:PYTHONPATH = (Resolve-Path tmp/plot-tools).Path
.venv/Scripts/python.exe scripts/compare_s6.py --source results/s6-strategy-metrics-NEW --output results/s6-strategy-comparison-NEW
Remove-Item Env:PYTHONPATH
```

Phụ thuộc biểu đồ: plot-requirements.txt — `benchmarks/preliminary/plot-requirements.txt` (local). Không chạy tổng hợp khi runtime vẫn đang ghi artifact. Giữ cả các lần thất bại và lý do loại trừ trong inventory của cohort.

## Kết quả và bằng chứng

Kiểm chứng trước runtime — `results/s6-verification-20261111-01/verification.json` (local) đạt 62 kiểm tra tĩnh và 165 unit/regression test — `results/s6-verification-20261111-01/tests.txt` (local). Test mới gồm nối snapshot vào Planner, baseline luôn full-matrix, identity TAM, empty plan và cách tính FN khi bỏ qua relation dương. Đây là kiểm thử bằng fixture, không phải kết quả thăm dò Kubernetes.

Full-matrix tham chiếu: summary S5 — `results/s5-preliminary-metrics-20261111-01/summary.json` (local) có sáu ca, TP=4, FP=0, FN=0, TN=140, coverage=1. Các lượt change-aware và trạng thái nghiệm thu được cập nhật ở [Sprint 6](sprint-6/README.md); không đánh dấu hoàn tất dựa vào plan hoặc unit test.

Kiểm chứng bổ sung ngày 12/11: 62 kiểm tra tĩnh — `results/s6-verification-20261112-01/verification.json` (local) và 166 test — `results/s6-verification-20261112-01/tests.txt` (local) đạt. Bộ tổng hợp nhận hồ sơ recovery riêng cho tiến trình bị ngắt trước khi có summary cuối cùng, kiểm tra hash toàn bộ raw gốc, không sửa thư mục lượt chạy và không tạo điểm connectivity thay thế. Hai lần TeaStore gián đoạn được ghi rõ ở Sprint 6; nguyên nhân OS sleep chưa được xác nhận độc lập.

### Kết quả đối chiếu đã hoàn tất ngày 12/11

Summary toàn bộ inventory — `results/s6-strategy-metrics-20261112-01/summary.json` (local) giữ bốn lượt hợp lệ và hai lượt gián đoạn. Bảng ghép ca — `results/s6-strategy-comparison-20261112-01/paired-cases.csv` (local) xác nhận sáu cặp có cùng frozen case, cấu hình probe, app/control profile và nhãn. Biểu đồ — `results/s6-strategy-comparison-20261112-01/strategy-confusion.svg` (local) tách hai chiến lược; không gộp số đếm để làm tăng số mutation độc lập.

| App | Full-matrix (TP/FP/FN/TN) | Change-aware (TP/FP/FN/TN) | Probe mỗi ca full/change |
|---|---|---|---|
| TeaStore | 2/0/0/61 | 2/0/0/61 | 21/21 |
| Online Boutique | 2/0/0/79 | 2/0/0/79 | 27/27 |

Theo từng chiến lược, nhóm M08 và M05 mỗi nhóm có TP=2, TN=46, FP=FN=0. Nhóm C04-style có TN=48, FPR=0 và Precision/Recall/F1 không xác định do không có mẫu dương/cảnh báo. Coverage của mutant được chấm bằng 1; không có FP/FN/sai hướng được quan sát trong phạm vi này. Chi tiết theo app × mutation × strategy nằm trong metrics.csv — `results/s6-strategy-metrics-20261112-01/metrics.csv` (local).

Mức giảm probe quan sát bằng 0% ở cả sáu ca. Không từ đó kết luận change-aware bảo toàn recall khi selection hẹp hơn: các phép đo này vẫn chọn toàn TAM. Full-matrix tham chiếu ngày 11/11 và change-aware hợp lệ ngày 12/11 là dữ liệu ở hai thời điểm/phiên bản adapter, không dùng thời gian chạy để kết luận speedup.

Sáu ca-lượt chưa đo hợp lệ từ hai lần gián đoạn được giữ trong attrition.csv — `results/s6-strategy-metrics-20261112-01/attrition.csv` (local). Kết quả dương tính ở các lượt thành công không xóa lịch sử gián đoạn. Mã cuối đã qua 62 kiểm tra và 166 test — `results/s6-verification-20261112-02/verification.json` (local).

## Giới hạn và công việc còn lại

1. Nhãn chưa qua review độc lập; metric chỉ dùng diagnostic. Hồ sơ review ở `results/s4-review-packet-20261027-01`, không tự điền quyết định thay người review.
2. Ba nhóm mutation chưa đại diện toàn taxonomy. Cần mở rộng lỗi port/protocol, namespace, policyTypes, default-deny và trường hợp selection thực sự bỏ qua relation.
3. Các probe cùng ca có quan hệ phụ thuộc; không lấy số relation hay số attempt làm số ca độc lập để tính khoảng tin cậy.
4. Nếu change-aware chọn toàn bộ relation, kết quả chỉ chứng minh tương thích trên tập ca đang đo, chưa chứng minh lợi ích giảm chi phí hoặc khả năng bảo toàn recall khi selection hẹp hơn.
5. Mục 6.1 về performance và 6.3 về tổng hợp giữa kỳ cần dữ liệu/thiết kế riêng; tài liệu này không đánh dấu hai mục đó hoàn tất.

## Tài liệu tham khảo

- [Thiết kế nghiên cứu](../research-design/research-design.md).
- [Probe Planner](probe-planner.md), [Change Analyzer](change-analyzer.md).
- [TAM](tam-v1alpha1.md), [OAM](oam-v1alpha1.md), [runtime controls](runtime-controls.md).
- [Benchmark sơ bộ](preliminary-mutation-benchmark.md), [định nghĩa metric](benchmark-metrics.md).
