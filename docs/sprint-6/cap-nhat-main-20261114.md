# Đồng bộ mã nguồn và kiểm chứng tích hợp ngày 14/11/2026

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

## Yêu cầu

Cập nhật mã nguồn GitHub trước khi tiếp tục mục 5.3, 5.4 và 6.2; giữ tương thích với CLI/runtime, báo cáo CI và TAM/OAM v1alpha1. Bảo toàn thay đổi local và toàn bộ bằng chứng thực nghiệm trước đó.

## Tổng hợp kiến thức và đối chiếu tài liệu

`main` được cập nhật từ `78702aae` đến `17e254f8` bằng fast-forward. Các thay đổi mới bổ sung workflow AWS theo yêu cầu, xác thực đúng commit của PR, báo cáo CI và preflight Kubernetes/Cilium. Tài liệu cần đọc cùng nhau gồm [tiến độ hiện tại](../tien-do-huu-tu-20261114.md), [PR gate](../pr-ci-gate.md), [AWS runtime](../aws-runtime-ci.md), [CI artifact](../ci-report-artifacts.md), [kiểm thử CI](../kiem-thu-ci.md) và [kết nối AWS](../aws-connection-check.md).

Ba tầng bằng chứng có phạm vi khác nhau:

| Tầng | Chứng minh được | Không chứng minh được |
|---|---|---|
| Unit/static | Nhánh xử lý, schema, guard và tái sinh fixture | Enforcement trên cụm |
| Preflight | API truy cập được, node và Cilium sẵn sàng ở thời điểm kiểm tra | Baseline TAM/OAM khớp hoặc policy đã thực thi |
| Runtime | Quan sát kết nối trong cấu hình và thời gian đã lưu | Độ chính xác tổng quát trên mọi mutation |

Bộ ba ca CI nhỏ trong bản cập nhật không phải benchmark TeaStore/Online Boutique. Mục 5.2 có hồ sơ nghiệm thu báo cáo CI; mục 5.1 vẫn cần bằng chứng PR pass/fail đúng commit và cleanup. Kết quả benchmark không tự hoàn thành yêu cầu CI gate hoặc performance.

### Bàn giao giữa các thành phần

| Mục theo sheet | Sản phẩm có thể sử dụng | Điều kiện còn thiếu |
|---|---|---|
| 5.3 — Benchmark sơ bộ | Hai lượt full-matrix, ba ca/app, confusion matrix theo mutation và inventory lỗi | Rà soát nhãn trước đánh giá chính thức; mở rộng taxonomy |
| 5.4 — Precision/Recall/F1/FPR | CSV theo app, mutation, strategy; biểu đồ và quy tắc mẫu số/coverage | Không suy rộng metric từ sáu ca; không dùng relation làm mutation độc lập |
| 6.2 — Accuracy hai ứng dụng | Sáu cặp ca full/change-aware cùng input, raw và bảng đối chiếu | Nhãn độc lập; ca có selection thực sự nhỏ hơn toàn TAM |
| Đầu vào cho 6.1 | Frozen bundle, case ID, cấu hình probe và logical plan | Thiết kế đo lặp riêng, kiểm soát thứ tự và tách các thành phần thời gian |
| Đầu vào cho 6.3 | Bảng kết quả Sprint 5/6, attrition và giới hạn | Tổng hợp với kết quả performance sau khi có dữ liệu |

Các artifact benchmark hiện nằm trong working tree local; tài liệu tiến độ trên remote chưa nghiệm thu chúng không có nghĩa các lượt local chưa được chạy. Cần chuyển giao cả code, cấu hình, bảng tổng hợp và bằng chứng liên quan để người đọc trên GitHub kiểm tra được cùng một trạng thái.

## Nội dung đã thực hiện

- Giữ bản sao thay đổi trước đồng bộ tại `tmp/github-sync-20261114-01`; xác nhận phần CLI/runtime trùng bản remote trước khi cập nhật các file giao nhau. Không ghi đè các thư mục kết quả cũ.
- Hồ sơ đồng bộ — `results/repo-sync-20261114-01/sync.json` (local) lưu commit trước/sau, danh sách thay đổi upstream và hash tài liệu tại thời điểm đối chiếu. Inventory/hash không thay thế đánh giá nội dung hoặc xác nhận runtime.
- [Experiment runner](../../src/netpolguard/experiments/runner.py) gọi chung [preflight assessor](../../src/netpolguard/runtime/preflight.py) trước bước tạo namespace. Ba truy vấn chỉ đọc gồm phiên bản, node và DaemonSet Cilium; mỗi lệnh có giới hạn thời gian.
- Khi node/Cilium chưa sẵn sàng, runner dừng trước triển khai; vẫn giữ kiểm tra tài nguyên, readiness, policy revision, control và đo baseline/restore sau đó.
- [Test experiment](../../tests/test_experiments.py) bổ sung trường hợp Cilium chưa hội tụ phải chặn trước tạo namespace và trường hợp sẵn sàng trả lại inventory node mà không sửa cụm.
- Cập nhật ghi chú [Probe Planner](../probe-planner.md) để phân biệt trạng thái tích hợp hiện tại với mô tả lịch sử chưa tích hợp.

## Cách tái lập

Chạy từ thư mục gốc bằng Python trong virtual environment. Mỗi lần phải chọn đường dẫn output mới chưa tồn tại:

```powershell
.venv/Scripts/python.exe scripts/verify_s4.py --output results/<verification-moi>
.venv/Scripts/python.exe -m netpolguard.runtime.preflight --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/<preflight-moi>
```

Không chạy workflow AWS để thay thế kiểm thử local khi chưa cần thực nghiệm cloud. Không sửa output cũ để phản ánh phiên bản code mới.

Lượt hồi quy runtime thu gọn dùng kế hoạch riêng — `benchmarks/preliminary/s6-integration-smoke-20261114.json` (local) và lý do chạy lại — `benchmarks/preliminary/s6-integration-smoke-retry-20261114.json` (local). Một baseline đầu, một ca mutation và baseline trước/sau ca tạo bốn cửa sổ đo. Cấu hình này không đáp ứng giao thức ba baseline đầu của cohort benchmark, nên không đưa vào các bảng accuracy S5/S6:

```powershell
.venv/Scripts/python.exe scripts/run_s4_experiment.py --bundle benchmarks/applications/teastore/generated --output results/<integration-moi> --context kind-netpolguard --kubeconfig .kube/netpolguard.config --baseline-repeats 1 --case peer-mismatch --strategy change-aware
```

## Kết quả và dẫn chứng

- Nhật ký test — `results/s6-integration-20261114-02/tests.txt` (local): **194 test đạt**. Đây là unit/regression test, có mock hạ tầng.
- Verification — `results/s6-integration-20261114-02/verification.json` (local): **62 kiểm tra đạt**, gồm test suite, tái sinh bundle và đối chiếu mô hình tham chiếu. Hash mã nguồn — `results/s6-integration-20261114-02/code-hashes.json` (local) xác định mã đã kiểm tra.
- Preflight lần đầu — `results/s6-preflight-20261114-01/preflight.json` (local): `blocked`, `exitCode=3`, lỗi tại `version`; không thực hiện runtime probe. Kiểm tra tiếp theo cho thấy Docker Engine chưa hoạt động. Sau khi khởi động Docker Desktop, preflight lần hai — `results/s6-preflight-20261114-02/preflight.json` (local) đạt trên Kubernetes 1.33.0/Cilium 1.18.3.
- Lượt tích hợp đầu — `results/s6-integration-runtime-20261114-01/summary/summary.json` (local) vẫn bị chặn do Cilium thay đổi trạng thái sẵn sàng ngay sau khởi động. Runner không tạo namespace; raw command và trạng thái Cilium được giữ lại. Đây là bằng chứng preflight được kiểm tra lại bên trong runner, không sử dụng kết quả sẵn sàng cũ để bỏ qua điều kiện đo.
- Lượt hồi quy chạy lại — `results/s6-integration-runtime-20261114-02/summary/summary.json` (local), 15:55:11–16:03:40 UTC ngày 14/11: bốn cửa sổ đủ dữ liệu, tổng 84 main attempts. Baseline đầu, baseline trước ca và sau khôi phục đều 21/21 match. Mutant có 20 match và một under-permission tại `r010` (webui → auth TCP/8080), đúng nhãn ứng viên; cleanup đã xác nhận namespace bị xóa. Logical plan chọn 21/21 relation, không giảm probe.
- Trạng thái toàn lượt là **`incomplete`, `baselineAccepted=false`** vì cấu hình hồi quy chỉ có một baseline đầu, không đạt yêu cầu tối thiểu ba baseline của benchmark. Không đổi trạng thái thành pass, không nhập lượt này vào cohort accuracy. Audit riêng — `results/s6-integration-acceptance-20261114-02/acceptance.json` (local) kiểm tra hash, replay, bốn cửa sổ đo, cleanup và việc giữ trạng thái chưa nghiệm thu; audit đạt không đồng nghĩa benchmark đạt. Audit lần 01 giữ nguyên lỗi kiểm tra liên kết tới chính file chưa được xuất ở thời điểm kiểm tra; các kiểm tra bằng chứng runtime của lần đó đều đạt.
- [Kết quả Sprint 6](README.md) vẫn là bằng chứng runtime ngày 11–12/11: sáu cặp ca trên hai ứng dụng, mỗi chiến lược TP=4, TN=140, FP=FN=0; số probe giảm 0%. Không gán các kết quả cũ cho mã preflight vừa bổ sung.

## Giới hạn và công việc còn lại

1. Nhãn mutation và TAM vẫn cần rà soát độc lập theo [quy trình](../sprint-4/ra-soat-tam-va-nhan.md). Chỉ báo cáo metric diagnostic cho tập nhỏ hiện có; chưa nghiệm thu accuracy chính thức.
2. Đã có hồi quy runtime thu gọn trên mã tích hợp ngày 14/11, nhưng chưa chạy lại cohort benchmark đầy đủ trên phiên bản này. Giữ cả lượt bị chặn và lượt hồi quy `incomplete`; không thay bằng chứng benchmark ngày 11–12/11.
3. Heuristic chọn toàn bộ relation cho các ca hiện tại; chưa có bằng chứng giảm chi phí. Đánh giá performance cần thiết kế lượt lặp có kiểm soát, không dùng chênh lệch thời gian của hai ngày chạy tuần tự.
4. Train Ticket còn giới hạn tài nguyên; không dùng trạng thái của hai ứng dụng nhỏ để đánh dấu hoàn thành ứng dụng này.
5. Đợt xuất bản này chỉ cập nhật `docs/`. Các thay đổi code, cấu hình benchmark và raw evidence bổ sung vẫn nằm tại workspace local; không coi việc xuất bản tài liệu là đã bàn giao bản thực thi hoặc toàn bộ bằng chứng lên GitHub.

## Tài liệu tham khảo

- [TAM v1alpha1](../tam-v1alpha1.md), [OAM v1alpha1](../oam-v1alpha1.md).
- [Thiết kế nghiên cứu](../../research-design/research-design.md), [runtime controls](../runtime-controls.md).
- [Phương pháp metric](../benchmark-metrics.md), [detection accuracy hai ứng dụng](../detection-accuracy-two-apps.md).
- [Commit đã đồng bộ](https://github.com/hutusnov/KLTN/commit/17e254f8).
