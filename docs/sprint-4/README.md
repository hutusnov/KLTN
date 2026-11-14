# Sprint tuần 7–8 — Ứng dụng benchmark và experiment runner

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Ngày cập nhật: 27/10/2026. Phạm vi theo sheet: mục 4.3 và 4.4. Hợp đồng dữ liệu: TAM/OAM `netpolguard/v1alpha1`.

## Tài liệu theo mục

- [Job 4.3 — Chuẩn bị TeaStore, Online Boutique và Train Ticket](../benchmark-applications.md).
- [Job 4.4 — Mutation injector và experiment runner](../mutation-experiment-runner.md).
- [Bổ sung 27/10 — Hồ sơ rà soát TAM và nhãn độc lập](ra-soat-tam-va-nhan.md).

## Trạng thái kiểm chứng

Code, bundle ba ứng dụng và tài liệu đã được chuẩn bị. Chưa công nhận toàn bộ mục 4.3 hoàn tất: Train Ticket bị chặn tài nguyên trước triển khai, chưa có OAM baseline.

| Mục theo sheet | Trạng thái hiện tại |
|---|---|
| 4.3 — Ba ứng dụng benchmark | TeaStore và Online Boutique đã xác nhận baseline; Train Ticket có bundle đầy đủ nhưng **Blocked** ở runtime. Mục 4.3 chưa đủ điều kiện Completed toàn bộ. |
| 4.4 — Injector và experiment runner | Đã hiện thực và kiểm chứng end-to-end ba ca trên mỗi ứng dụng Online Boutique và TeaStore; raw, metric, reset và cleanup có bằng chứng. Chưa chạy mutation trên Train Ticket hay so sánh change-aware. |

| Bằng chứng | Kết quả | Ý nghĩa |
|---|---|---|
| [Kiểm chứng tĩnh lần 01](../../results/s4-verification-20261020-01/verification.json) | 53 kiểm tra đạt; 143 unit test ở phiên bản tương ứng | Hash nguồn, tái sinh bundle, reference labels và Planner; không phải runtime |
| [Tương thích runtime-orchestration](../../results/s4-compatibility-20261020-01/verification.json) | 145 test hồi quy + 6 test Planner/runtime đạt | Overlay độc lập với commit `f03ac42`; không merge nhánh |
| [Train Ticket lần 01](../../results/s4-train-ticket-20261020-01/summary/summary.json) | Blocked, không triển khai | Resource/Pod gate; không có kết quả kết nối |
| [Kiểm chứng tĩnh lần 02](../../results/s4-verification-20261020-02/verification.json) | 62 kiểm tra đạt; 146 unit test | Bổ sung guard, cấu hình probe và kiểm tra affected relations nằm trong selection |
| [Online Boutique lần 03](../../results/s4-online-boutique-20261020-03/summary/summary.json) | Passed; baseline được xác nhận trong phạm vi profile | Ba baseline 27/27; ba ca mutation và các lần restore đều đạt |
| [Audit Online Boutique ngày 23/10](../../results/s4-boutique-acceptance-20261023-01/acceptance.json) | Passed | Hash artifact, OAM replay, metric và lifecycle nhất quán; không phải chạy lại socket |
| [Kiểm chứng sau sửa JVM](../../results/s4-verification-20261023-02/verification.json) | 62 kiểm tra và 147 unit test đạt | Bundle TeaStore mới và regression test cho cấu hình heap |
| [Tương thích bản mã cuối](../../results/s4-compatibility-20261023-01/verification.json) | 147 test hồi quy + 6 test Planner/runtime đạt | Kiểm tra overlay ngày 23/10; không sửa nhánh runtime-orchestration |
| [TeaStore lần 02](../../results/s4-teastore-20261023-02/summary/summary.json) | Passed; ba baseline đều 21/21 match | Profile JVM đã sửa; 63 main attempts, cleanup thành công |
| [TeaStore lần 03](../../results/s4-teastore-20261023-03/summary/summary.json) | Passed; ba ca mutation và restore đúng nhãn | 12 lượt đo, 252 main attempts và 1.260 control; cleanup thành công |
| [Audit mutation TeaStore](../../results/s4-teastore-mutation-acceptance-20261023-01/acceptance.json) | Passed | Hash, TAM bất biến, OAM replay, metric và lifecycle nhất quán |
| [Kiểm tra trước khi đẩy main ngày 24/10](../../results/s4-prepush-verification-20261024-01/verification.json) | 62 kiểm tra đạt; 147 unit test | Kiểm tra phần mềm và tái sinh bundle; không phải lượt đo Kubernetes mới |
| Gói review ngày 27/10 — `results/s4-review-packet-20261027-01/packet.json` (local) | 3 ứng dụng, 9 ca, 6 mẫu trống | Chuẩn bị review; chưa có nhãn được chấp nhận độc lập |
| Kiểm chứng ngày 27/10 — `results/s4-verification-20261027-01/verification.json` (local) | 62 kiểm tra và 150 unit test đạt | Bổ sung kiểm tra tách nhãn, giữ input và phát hiện thay đổi artifact |
| Truy cập lab ngày 27/10 — `results/s4-readiness-20261027-01/check.json` (local) | API local không kết nối được | Không có phép đo runtime hoặc số liệu tài nguyên mới |

## Online Boutique — thực nghiệm ngày 20/10/2026

Lượt `s4-online-boutique-20261020-03` chạy từ 01:58:31 đến 02:33:08 UTC ngày 20/10, hoàn tất trước lần rà soát ngày 23/10. Có 12 lượt đo đầy đủ: ba baseline đầu, ba baseline trước mutation, ba mutant và ba baseline sau khôi phục. Tổng cộng 324 main socket attempts và 1.620 phép control; không có relation inconclusive/untested. Cả ba baseline đầu đều có 27/27 match. Namespace được cleanup thành công.

| Ca | Phân loại mutant trên 27 relation | Baseline sau khôi phục |
|---|---|---|
| `peer-mismatch` | 1 under-permission, 26 match | 27 match |
| `extra-peer` | 1 over-permission, 26 match | 27 match |
| `equivalent-peer` | 27 match | 27 match |

Nguồn đối chiếu là `raw/<case>/mutant/{oam,report,evidence}.json` và `raw/<case>/restored/` trong [thư mục kết quả](../../results/s4-online-boutique-20261020-03/). Metric trong summary là diagnostic trên ba ca này, không phải kết quả độ chính xác tổng quát.

Các lượt không đạt/không hoàn tất cũng được giữ: [lần 01](../../results/s4-online-boutique-20261020-01/summary/summary.json) dừng chủ động sau một baseline đạt để tách profile probe 100m khỏi lượt 1000m; [lần 02](../../results/s4-online-boutique-20261020-02/summary/summary.json) bị guard từ chối vì namespace cũ đang cleanup. Không gộp các lượt này vào số lần baseline của lần 03.

## TeaStore — sửa lỗi môi trường ngày 23/10/2026

[Lượt đầu](../../results/s4-teastore-20261023-01/summary/summary.json) bị từ chối baseline: container image và webui bị OOMKilled trong cửa sổ đo; inventory thay đổi nên 21 relation đều inconclusive. Raw Pod status và bằng chứng instability được giữ nguyên, cleanup thành công.

Đối chiếu [startup script](../../benchmarks/applications/teastore/upstream/utilities/tools.descartes.teastore.dockerbase/start.sh) cho thấy `JAVA_OPTS` bị ghi đè. [Memory configurator](../../benchmarks/applications/teastore/upstream/utilities/tools.descartes.teastore.dockermemoryconfigurator/src/main/java/tools/descartes/teastore/dockermemoryconfigurator/Configurator.java) chỉ đọc đường dẫn cgroup v1. Profile mới đặt heap qua `CATALINA_OPTS`, request/limit 256/768Mi cho service Java; giữ nguyên image digest, ý định TAM và policy.

[Kiểm tra JVM thực](../../results/s4-teastore-jvm-diagnostic-20261023-01/verification.json) xác nhận cả sáu JVM có `MaxHeapSize=268435456`, tức 256MiB. Đây là kiểm tra cấu hình runtime, không phải bằng chứng giao dịch nghiệp vụ.

[Lượt 02](../../results/s4-teastore-20261023-02/summary/summary.json) chạy từ 01:55:58 đến 02:02:24 UTC ngày 23/10, đạt cả ba baseline với 21/21 relation match mỗi lần, 63 main attempts và 315 phép control. Không có inconclusive/untested; cleanup namespace thành công. Lượt này dùng `--baseline-only`, không có kết quả mutation TeaStore. [Audit riêng](../../results/s4-teastore-acceptance-20261023-01/acceptance.json) đối chiếu hash và replay OAM của lượt này.

### TeaStore — thực nghiệm mutation đầy đủ

[Lượt 03](../../results/s4-teastore-20261023-03/summary/summary.json) chạy từ 02:22:50 đến 02:45:22 UTC ngày 23/10/2026 (09:22:50–09:45:22 giờ Việt Nam). Ba baseline ban đầu đều đạt 21/21 match. Thứ tự ca được lưu theo seed 20261020: `peer-mismatch`, `equivalent-peer`, `extra-peer`. Mỗi ca có lượt baseline trước, mutant và baseline sau khôi phục riêng.

| Ca | Phân loại mutant trên 21 relation | Baseline sau khôi phục |
|---|---|---|
| `peer-mismatch` | 1 under-permission tại r010 (`teastore-webui → teastore-auth`); 20 match | 21 match |
| `equivalent-peer` | 21 match; không báo drift khi lặp peer | 21 match |
| `extra-peer` | 1 over-permission tại r015; 20 match | 21 match |

Tổng 12 lượt đo, 252 main attempts và 1.260 phép control, không có relation inconclusive/untested. Raw ở `raw/<case>/{before,mutant,restored}/` lưu OAM, report và evidence; policy trước/sau nằm cạnh các thư mục đo. Ví dụ ca chặn nhầm ghi revision Cilium 62 trước mutation, 63 khi đo mutant và 64 sau khôi phục; revision ổn định trong từng cửa sổ đo. Namespace được cleanup và [audit](../../results/s4-teastore-mutation-acceptance-20261023-01/acceptance.json) đạt. Kết quả chỉ xác nhận ba ca tích hợp trên profile này; nhãn vẫn chờ review độc lập, metric không được dùng như kết quả RQ1 chính thức.

## Phần bị chặn

Train Ticket đã có source/image lock, inventory, TAM, baseline và case. Chưa có baseline runtime: 68 Deployment ứng dụng cùng helper/probe vượt khả năng RAM và Pod capacity của lab local. Ngày 23/10 đã xác nhận chưa có cụm lớn hơn; giữ trạng thái **Blocked — chờ testbed đủ tài nguyên**, không đánh dấu toàn bộ mục 4.3 Completed và không thay bằng một tập service rút gọn.

## Ranh giới kết luận

Baseline đo đạt không đồng nghĩa TAM đã được review độc lập hoặc giao dịch nghiệp vụ đã được kiểm thử đầy đủ. Ba ca mutation mỗi ứng dụng là ca tích hợp runner, chưa thay thế corpus chính thức; mọi metric hiện ở chế độ diagnostic. Thử nghiệm local không thay thế testbed NC Cloud và chưa chứng minh hiệu quả change-aware.
