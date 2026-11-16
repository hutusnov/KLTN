# Mục 6.2 — Chuẩn bị thực nghiệm detection accuracy trên cloud

Ngày lập: 16/11/2026. Trạng thái: **đã chuẩn bị thiết kế; chưa đủ điều kiện thực thi cloud**. Phạm vi: TeaStore và Online Boutique, full-matrix và change-aware. Không bao gồm nghiệm thu performance mục 6.1 hoặc tổng hợp giữa kỳ mục 6.3.

## Yêu cầu và cơ sở

So sánh khả năng phát hiện sai lệch của hai chiến lược trên cùng ý định, baseline và mutation, báo cáo theo ứng dụng và nhóm lỗi. TAM/OAM `netpolguard/v1alpha1` là hợp đồng chính. Nhãn phải độc lập với đầu ra detector; không dùng full-matrix để tạo ground truth cho change-aware. Các quan hệ ngoài TAM không bị suy thành deny; quan hệ chưa đo không tự trở thành match.

Hồ sơ local ngày 11–12/11 đã có sáu cặp ca, nhưng hai chiến lược chạy ở thời điểm/phiên bản adapter khác nhau. Tất cả mutant change-aware chọn toàn TAM, mức giảm probe bằng 0%. Do đó hồ sơ này chỉ là pilot tích hợp, không thay thế thực nghiệm cloud cùng phiên bản hoặc chứng minh recall khi selection thu hẹp.

## Điều kiện môi trường hiện tại

[Hồ sơ AWS](../aws-runtime-ci.md) ghi nhận lab CI trước đây đã thu hồi tại thời điểm kiểm tra. Workspace có kubeconfig local `netpolguard.config`; chưa có testbed cloud, context và lịch sử bàn giao tài nguyên được xác nhận cho đợt 6.2. Việc có workflow tạo lab không đồng nghĩa đã có cụm sẵn sàng cho benchmark hai ứng dụng. Lần chuẩn bị này không truy vấn tài khoản AWS, không tạo tài nguyên và không chạy probe cloud.

Không sử dụng workflow/lab CI đang phục vụ công việc khác như một testbed benchmark ngầm định. Chỉ thực thi khi đã xác định cụm thử nghiệm, namespace độc quyền, thời gian sử dụng và phạm vi thu hồi tài nguyên.

## Thiết kế đợt chạy đầu tiên

| Thành phần | Quy định trước phép đo |
|---|---|
| Ứng dụng | TeaStore và Online Boutique, dùng bundle đã khóa source/image |
| Tập ca chính | `peer-mismatch` (M08), `extra-peer` (M05), `equivalent-peer` (C04-style) |
| Chiến lược | Chạy mới cả full-matrix và change-aware trên cùng bản mã đóng băng |
| Quy mô pilot | 4 lượt ứng dụng–chiến lược, 3 ca mỗi lượt: 12 ca-lượt, 6 ca ứng dụng duy nhất |
| Baseline | 3 lần đầu mỗi lượt; trước và sau từng mutant đều full-matrix |
| Cấu hình probe | 1 attempt/endpoint, CPU limit 1000m, seed 20261116, timeout readiness 600 giây |
| Thứ tự pilot | TeaStore full → TeaStore change → Boutique change → Boutique full; chạy tuần tự, cleanup xác nhận trước lượt kế tiếp |
| Ghép cặp | Cùng app/case và hash TAM, baseline, mutant, app/control/image; cùng tài nguyên và bản mã |
| Phạm vi suy luận | Diagnostic pilot; thứ tự cân bằng giữa hai app không phải randomization hoặc phép đo performance có lặp |

Không ghép lượt cloud với full-matrix local tháng 11 để thay một lượt cloud còn thiếu. Nếu môi trường thay đổi giữa hai chiến lược, giữ cả hai hồ sơ và ghi yếu tố gây nhiễu; không coi đó là cặp kiểm soát tương đương.

Tập mở rộng port/protocol và missing/extra rule có bundle ứng viên local tại `benchmarks/extended-v1`. Đây là tầng thử nghiệm bổ sung, chưa tự nhập vào cohort chính. Cần review nhãn, kiểm tra backend và khóa kế hoạch riêng trước khi chạy; không chọn ca sau khi đã nhìn kết quả để tăng metric. Namespace/policyTypes/default-deny chưa được tuyên bố hỗ trợ runtime chỉ vì có trong taxonomy.

## Điều kiện chuyển từ chuẩn bị sang thực thi

| Điều kiện | Bằng chứng cần có | Trạng thái ngày 16/11 |
|---|---|---|
| Testbed được bàn giao | Context/kubeconfig thử nghiệm, phạm vi sở hữu, lịch sử dụng và thu hồi | Chưa xác nhận |
| Phiên bản môi trường được khóa | Kubernetes/Cilium, cấu hình mạng, node, kernel, image digest, giới hạn tài nguyên | Chưa thu cho đợt cloud |
| Khả năng triển khai | Preflight Node/Cilium, memory request/Pod capacity và rollout app | Chưa kiểm tra cloud |
| Bản phần mềm thực nghiệm | Commit hoặc source snapshot có hash, đầy đủ adapter strategy và analyzer | Thành phần có tại local; chưa phát hành gói cloud |
| Bundle và kế hoạch bất biến | Hash TAM/baseline/mutants/control/image, thứ tự/seed ghi trước lượt đầu | Bundle sẵn có; cần đóng băng theo gói cloud |
| Nhãn đủ điều kiện đánh giá | Review độc lập, quyết định và lý do cho từng case/relation | Pending |
| Baseline thực tế | OAM hợp lệ, đủ relation, 3 lần khớp TAM, listener/control/revision đạt | Chưa đo cloud |

Có thể chạy diagnostic sau khi đủ điều kiện môi trường và phần mềm, dù nhãn còn pending, nhưng phải giữ `mainEvaluationEligible=false`. Chỉ dùng cho accuracy chính thức khi review nhãn hoàn tất. Trạng thái `Completed` không được suy từ bảng kế hoạch này.

## Quy trình thực thi khi đủ điều kiện

1. Đóng băng bản mã, bundle và cấu hình; lưu manifest hash và thời gian UTC vào output mới. Xác nhận bản thực thi có `--strategy` và analyzer tương ứng; bản `main` chỉ xuất bản docs không bảo đảm đã chứa các phần mở rộng local.
2. Thu cấu hình môi trường, kiểm tra tài nguyên và cụm thử nghiệm. Preflight đạt là điều kiện cần, chưa chứng minh enforcement hoặc baseline đúng.
3. Thực hiện bốn lượt theo thứ tự đã định bằng `scripts/run_s4_experiment.py`, bundle tương ứng và strategy riêng. Thay context/kubeconfig bằng testbed đã xác nhận; không dùng wrapper `run_local_benchmark.py` vì wrapper đó chỉ cho phép kind local.
4. Mỗi lượt xác nhận baseline ba lần; mỗi ca có baseline trước, mutant, restore và baseline sau. Lưu logical plan của mutant change-aware, OAM chứa hash TAM gốc và selection thực tế. Kiểm tra readback policy và revision; hash snapshot Planner không thay thế bằng chứng live state.
5. Khi tiến trình lỗi/ngắt: giữ raw, run ID và ownership UID; không ghi đè output. Lập hồ sơ khôi phục riêng, xác nhận baseline/cleanup trước lượt tiếp theo. Ghi mọi lần thử vào inventory, kể cả lượt không có summary cuối cùng.
6. Sau khi sealed artifact và cleanup được xác nhận, chạy `scripts/summarize_s5.py` trên toàn bộ inventory; ghép cặp bằng `scripts/compare_s6.py`. Mỗi output phải mới. Công cụ ghép hiện từ chối nhiều phép đo cùng app/case/strategy; đợt có lặp phải phân tích từng block hoặc bổ sung thiết kế tổng hợp được kiểm thử trước khi sử dụng.

Không đưa lệnh triển khai tự chạy khi context, gói code và cấu hình cloud chưa được khóa. Các lệnh minh họa local ở [tài liệu 6.2](../detection-accuracy-two-apps.md) là hướng dẫn tái lập pilot lịch sử, không phải cấu hình cloud đã nghiệm thu.

## Sản phẩm và quy tắc phân tích

- Raw: command/exit/UTC, source snapshot, config, inventory, policy trước/sau, plan, TAM/OAM/report/control, ownership, restore và cleanup; giữ artifact hash.
- Summary: metric theo app × mutation × strategy; confusion matrix ba nhãn kỳ vọng và năm nhãn kết quả; FP/FN/sai hướng; coverage; ca bị loại và lý do; số ca duy nhất tách khỏi ca-lượt.
- So sánh: ghép cùng frozen case; lưu selected/omitted relation, probe thực tế và mức giảm probe. Selection toàn TAM phải báo giảm 0%, không chỉnh heuristic hoặc số liệu sau phép đo.
- Mẫu số: relation dương bị bỏ qua là FN trong metric toàn TAM; relation âm chưa quan sát không được gọi là kết nối đã xác nhận. Cửa sổ hỏng do hạ tầng đưa vào attrition, không chấm giả TP/TN. Mẫu số bằng 0 là N/A.
- Báo cáo: tách local lịch sử, cloud mới và replay. Không cộng local/cloud hoặc hai strategy thành các mutation độc lập. Không suy median/p95 hoặc speedup từ một lượt cho mỗi app/strategy.

## Kết quả chuẩn bị và phần còn lại

Đã xác định cohort, thứ tự, cấu hình dự kiến, quy tắc baseline/khôi phục, tiêu chí ghép cặp, metric và sản phẩm lưu trữ. Hợp đồng dữ liệu được đối chiếu với [Planner/runtime](../runtime-planner-integration.md) và [báo cáo CI](../ci-report-artifacts.md). Bộ ca CI AWS vẫn là cohort riêng; chuẩn bị mục 6.2 không thay đổi mã thoát CI, workflow hoặc runtime production.

Chưa có phép đo cloud mới; chưa có bằng chứng baseline cloud và chưa có nhãn được nghiệm thu độc lập. Mục 6.2 nên ghi **In progress — đã có pilot local và chuẩn bị kế hoạch cloud, chờ testbed/review nhãn**. Sau khi có tài nguyên, cần khóa gói thực thi rồi thực hiện đợt mới theo quy trình trên.

## Tài liệu tham khảo

- [TAM](../tam-v1alpha1.md), [OAM](../oam-v1alpha1.md), [runtime controls](../runtime-controls.md).
- [Ứng dụng benchmark](../benchmark-applications.md), [injector và runner](../mutation-experiment-runner.md).
- [Ground truth](../ground-truth-cases.md), [định nghĩa metric](../benchmark-metrics.md).
