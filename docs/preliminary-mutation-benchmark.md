# Job 5.3 — Mutation benchmark sơ bộ

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

## Yêu cầu và phạm vi

### Đối chiếu mục 5.3 ngày 16/11/2026

Benchmark sơ bộ đã được thực thi trên hai baseline được xác nhận: TeaStore và Online Boutique, ba ca mỗi ứng dụng. Đã lưu nhãn trước phép đo, OAM/report, bằng chứng khôi phục, confusion matrix theo nhóm mutation và trạng thái các lượt được chấm. **Mục 5.3 hoàn thành trong phạm vi benchmark sơ bộ full-matrix hai ứng dụng**; không đồng nghĩa hoàn thành đánh giá chính thức với nhãn đã duyệt hoặc bao phủ toàn bộ taxonomy.

Lần rà soát 16/11 kiểm tra hash artifact và replay comparator trên hai lượt ngày 11/11, không tạo phép đo Kubernetes mới. Kết quả giữ nguyên sáu ca được chấm, 144 cặp ca–relation, không có ca bị loại trong cohort này. [Bản trích kết quả và provenance](sprint-5/evidence-20261116/audit-summary.json), [bảng metric](sprint-5/evidence-20261116/metrics.csv) và [confusion matrix theo mutation](sprint-5/evidence-20261116/confusion-by-mutation.svg) được xuất bản trong `docs`; raw runtime và mã tổng hợp bổ sung vẫn ở local. Bản trích hỗ trợ đọc kết quả, không thay thế raw khi tái kiểm chứng độc lập.

| Ứng dụng | Thời gian runtime ngày 11/11 (UTC) | Baseline ban đầu | Ca yêu cầu / được chấm | Khôi phục và cleanup |
|---|---|---|---:|---|
| TeaStore | 14:22:01–14:44:49 | 3 lần, mỗi lần 21/21 match | 3 / 3 | Đạt |
| Online Boutique | 14:51:57–15:20:05 | 3 lần, mỗi lần 27/27 match | 3 / 3 | Đạt |

### Tương thích với báo cáo CI và điều phối

[Báo cáo CI mục 5.2](ci-report-artifacts.md) biểu diễn quan hệ sai lệch, thời gian, mã thoát và artifact của bộ ca CI. Benchmark sử dụng cùng TAM/OAM, vocabulary phân loại và bằng chứng runtime, nhưng đánh giá theo cặp ca–relation và nhóm mutation. Bộ ba ca CI trên AWS không được nhập vào cohort ứng dụng để tăng kích thước mẫu. Một ca có drift dự kiến có thể được benchmark chấp nhận dù CLI báo sai lệch; điều này không chuyển mã thoát drift thành CI pass cho một thay đổi policy thông thường.

Việc xuất summary hoặc đọc lại artifact không tạo lượt runtime mới, không nghiệm thu workflow Pull Request của mục 5.1 và không sửa logic CI hiện có. Các relation ngoài TAM không được bổ sung làm mẫu âm; relation không đo vẫn giữ trạng thái thiếu dữ liệu theo hợp đồng [Planner/runtime](runtime-planner-integration.md).

Chạy các mutation đại diện trên baseline đã xác minh, đối chiếu kết quả phát hiện với nhãn dự kiến và lưu confusion matrix theo nhóm mutation. Hợp đồng đầu vào/đầu ra là TAM/OAM `netpolguard/v1alpha1`. Đây là benchmark sơ bộ của tuần 9–10, chưa phải đánh giá RQ1 chính thức.

Kế hoạch cố định — `benchmarks/preliminary/s5-plan.json` (local) chọn TeaStore và Online Boutique, chiến lược `full-matrix`, ba ca trên mỗi ứng dụng, seed `20261111`, ba baseline ban đầu, một attempt trên mỗi endpoint và probe CPU limit `1000m`. Không thay đổi kế hoạch chỉ vì một kết quả không khớp nhãn. Train Ticket chưa nằm trong cohort thực thi mới do giới hạn tài nguyên đã ghi nhận ở tuần 7–8.

## Tổng hợp kiến thức

Một cấu hình policy khác bản gốc chưa chắc làm thay đổi kết nối. Vì vậy benchmark cần cả ca gây thiếu quyền, ca gây thừa quyền và ca biến đổi tương đương để kiểm tra báo động giả. Đơn vị đánh giá là cặp **ca mutation – quan hệ đã khai báo trong TAM**. Quan hệ ngoài TAM không được suy thành deny và không được tự thêm vào mẫu âm.

Baseline được chấp nhận khi mọi quan hệ TAM đều có bằng chứng quan sát và khớp kỳ vọng. Socket timeout riêng lẻ không đủ chứng minh policy chặn: cần control, workload readiness, policy revision và tính ổn định trong cửa sổ đo. Lỗi môi trường hoặc khôi phục chưa được xác nhận phải xuất hiện trong bảng loại trừ, không trở thành true negative.

Full-matrix là phạm vi đo tham chiếu, không phải bộ sinh ground truth. Nhãn dự kiến được đóng băng trong bundle trước khi đo. Các nhãn hiện vẫn chờ rà soát độc lập; việc OAM trùng nhãn chỉ hỗ trợ kiểm chứng tích hợp, chưa chứng minh độ chính xác tổng quát.

## Nội dung thực hiện

Tái sử dụng [experiment runner](../src/netpolguard/experiments/runner.py) và [lệnh thực nghiệm](../scripts/run_s4_experiment.py). Mỗi ca có chuỗi riêng: baseline trước → áp mutation → thăm dò → khôi phục policy → đo baseline sau. Runner lưu cấu hình, input bất biến, lệnh và kết quả runtime, OAM/report/evidence, thời gian, trạng thái cleanup và SHA-256 artifact.

| Ca | Nhóm | Can thiệp | Drift dự kiến |
|---|---|---|---|
| `peer-mismatch` | M08 | Thay peer bằng selector không khớp nguồn được phép | Một relation under-permission |
| `extra-peer` | M05 | Thêm peer outsider vào ingress rule | Một relation over-permission |
| `equivalent-peer` | C04-style | Lặp peer hiện có | Không đổi quyền; ca kiểm soát báo động giả |

Chi tiết nguồn/đích, đường dẫn mutation và nhãn từng relation nằm trong `benchmarks/applications/<app>/generated/cases.json`. Hai app dùng lần lượt 21 và 27 relation; không sử dụng số Pod hay số gói tin làm kích thước mẫu mutation.

Bộ tổng hợp — `src/netpolguard/experiments/benchmark.py` (local) kiểm tra toàn bộ hash, replay comparator trên OAM gốc, xác nhận TAM không đổi và baseline/restore trước khi chấm điểm. Ca có nhãn không khớp vẫn được giữ nếu bằng chứng đo hợp lệ; không lọc theo `passed` hoặc `labelsAgree`. Lượt cũ chỉ có summary thủ công được ghi rõ thiếu trường runtime, không tự tạo run ID/thời điểm thay thế.

## Cách tái lập

Chạy tuần tự để không ảnh hưởng policy revision của lượt khác. Cụm phải có Cilium, image và tài nguyên phù hợp. Mỗi `--output` phải là thư mục chưa tồn tại; thay hậu tố nếu tái lập.

```powershell
.venv/Scripts/python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/teastore/generated --output results/s5-teastore-NEW --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261111 --probe-cpu-limit 1000m --wait-timeout 600
.venv/Scripts/python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/online-boutique/generated --output results/s5-online-boutique-NEW --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 3 --attempts 1 --seed 20261111 --probe-cpu-limit 1000m --wait-timeout 600
```

Chỉ chạy lệnh thứ hai sau khi lượt thứ nhất kết thúc và cleanup được xác nhận. Không xóa kết quả của lần lỗi để chạy đè. Lệnh tổng hợp và định nghĩa metric nằm trong [Job 5.4](benchmark-metrics.md).

## Kết quả và bằng chứng

**Phân tích lại dữ liệu lịch sử:** summary — `results/s5-historical-metrics-20261111-01/summary.json` (local), bảng metric — `results/s5-historical-metrics-20261111-01/metrics.csv` (local) và attrition — `results/s5-historical-metrics-20261111-01/attrition.csv` (local). Hai lượt hoàn chỉnh ngày 20/10 và 23/10 cho sáu ca, 144 cặp ca–relation, TP=4, FP=0, FN=0, TN=140. Coverage bằng 1 trong các ca được chấm. Đây là replay dữ liệu cũ vào bộ tổng hợp mới, không phải 144 phép đo mới ngày 11/11.

Inventory phân tích giữ cả các lượt lỗi/bị chặn: TeaStore baseline lỗi, Train Ticket preflight bị chặn, Online Boutique dừng giữa chừng và lượt bị guard namespace từ chối. Hai lượt Boutique không đủ điều kiện tạo tổng cộng sáu case exclusion; hai lượt baseline-only yêu cầu không có mutation nên không được cộng giả vào mẫu mutant.

**Thực nghiệm mới ngày 11/11:** TeaStore — `results/s5-teastore-20261111-01/summary/summary.json` (local) và Online Boutique — `results/s5-online-boutique-20261111-01/summary/summary.json` (local) đều hoàn tất ba ca, baseline trước/sau và cleanup. Tổng hợp mới — `results/s5-preliminary-metrics-20261111-01/summary.json` (local) đã kiểm tra hash toàn bộ artifact và replay OAM: sáu ca, 144 cặp ca–relation, TP=4, FP=0, FN=0, TN=140, coverage=1, không có ca bị loại trong hai lượt mới. Tổng 24 cửa sổ đo gồm 576 main attempts và 2.880 control; các lượt baseline không được đưa vào mẫu chấm mutant. Chi tiết thời gian, relation bị ảnh hưởng và giới hạn tại [Sprint 5](sprint-5/README.md).

## Giới hạn và phần còn lại

- Ba loại ca tích hợp chưa bao phủ taxonomy selector, namespace, port/protocol, rule thiếu/thừa, policyTypes và default-deny đầy đủ.
- Chưa có nhãn được duyệt độc lập; chưa đủ cơ sở đánh giá chính thức hoặc ước lượng khoảng tin cậy có ý nghĩa trên số ca nhỏ.
- Chưa có runtime change-aware trong cohort này. Không kết luận giảm probe hay bảo toàn recall khi chưa có phép so sánh cùng case và cấu hình.
- Train Ticket chưa có baseline đạt; cần testbed đủ tài nguyên, không thay bằng một phần service rồi coi là toàn bộ ứng dụng.
- Đây là kiểm tra kết nối TCP theo TAM, chưa chứng minh toàn bộ giao dịch nghiệp vụ hoạt động.

## Tài liệu tham khảo

- [Thiết kế nghiên cứu](../research-design/research-design.md).
- [Mutation operators](mutation-operators.md), [ground-truth cases](ground-truth-cases.md).
- [TAM](tam-v1alpha1.md), [OAM](oam-v1alpha1.md), [runtime controls](runtime-controls.md).
- [Runner và giới hạn thực nghiệm tuần 7–8](mutation-experiment-runner.md).
