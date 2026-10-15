# Tuần 3–4 — TAM/OAM và bộ thăm dò

> **Tích hợp đã hoàn tất trong phạm vi lab một node:** [kết quả ngày 14/10](ket-qua-tich-hop-20261014.md). 110 unit test đạt; 7 ca cluster đúng kỳ vọng, 93 mẫu chính + 465 control; cả 7 OAM replay khớp comparator và `run-offline` của Tú.

> [Audit trước sửa](doi-chieu-huu-tu.md) và [bản đọc bộ Tú](doc-huu-tu-20261014.md) được giữ như hồ sơ lịch sử. Ba vấn đề listener/control/lifecycle đã được xử lý; giới hạn nghiên cứu và phạm vi hỗ trợ được ghi trong báo cáo cuối.

Đối chiếu ảnh sheet người dùng cung cấp ngày 13/10/2026. Sprint trên sheet: 21/09–04/10/2026; công việc hợp nhất/kiểm chứng trong hồ sơ này thực hiện sau mốc Sprint, không ghi lùi ngày.

| Mục | Yêu cầu trong sheet | File tổng hợp |
|---|---|---|
| 2.1 | Schema TAM, validator, dangling reference, trùng và xung đột | [2.1 — TAM](2.1-tam.md) |
| 2.2 | OAM, match/thừa quyền/thiếu quyền, exit code, báo cáo, unit test | [2.2 — OAM và diff](2.2-oam-diff.md) |
| 2.3 | Probe Pod độc lập, namespace/labels nguồn, port/protocol, thu kết quả | [2.3 — Probe Pod](2.3-probe-pod.md) |
| 2.4 | Readiness, CNI nhận policy, retry/repeated trials, cấu hình | [2.4 — Readiness](2.4-readiness.md) |
| 2.5 | Báo cáo Sprint tháng đầu | [2.5 — Báo cáo Sprint](2.5-bao-cao-sprint.md) |

## Cách chạy lại

Từ root project, dùng Python 3.11 trở lên:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m netpolguard validate-tam examples/runtime/tam.yaml
.\.venv\Scripts\python.exe scripts/run_s2_lab.py --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/s2-runtime-lan-moi
.\.venv\Scripts\python.exe scripts/run_s2_edges.py --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/s2-edges-lan-moi
.\.venv\Scripts\python.exe scripts/verify_s2_integrated.py --runtime results/s2-runtime-lan-moi --edges results/s2-edges-lan-moi --output results/s2-verify-lan-moi
```

Kịch bản runtime cần Docker Desktop đang chạy, cụm kind/Cilium, quyền tạo/xóa probe và exec vào Cilium agent. `--output` phải là thư mục chưa tồn tại. Script apply fixture vào namespace `kltn-s2`, lần lượt đổi policy baseline → blocked → open rồi khôi phục baseline trong `finally`. Namespace/app fixture được giữ để demo lại; probe tạm được runner dọn theo tên và run ID. Không dùng fixture namespace này cho workload khác.

Cụm đang dùng: kind-netpolguard có sẵn trong project nguồn. Kubeconfig local đã đặt trong `.kube` và bị gitignore; không đưa credential vào báo cáo. Nếu dựng lab mới, có [New-Lab.ps1](../../scripts/New-Lab.ps1) và [kind.yaml](../../infra/kind.yaml), cần cài kind/Helm. Không chạy script tạo cụm khi đã có cụm cùng tên.

## Phân loại bằng chứng

Kết quả ngày 13/10/2026: **90 tests đạt**, **63 mẫu socket mới** trên 4 run. TCP baseline/blocked/open đúng kỳ vọng; UDP có 2 match và 1 inconclusive do timeout. Xem [báo cáo Sprint](2.5-bao-cao-sprint.md) để đọc bảng nghiệm thu và giới hạn.

- `results/s2-runtime-*`: dữ liệu runtime của lần hợp nhất mới, xem `verification.json` và từng `evidence.json`.
- `results/s2-verification-20261013`: kiểm thử local, hash/provenance, thống kê kết quả mới.
- `docs/evidence/dedicated-probes-20260923.zip`: bằng chứng lịch sử của project TESTING-FINAL-PROJECT-, giữ nguyên, không coi là kết quả của adapter mới.
- `examples/oam/match.json` và unit-test fixtures: dữ liệu tổng hợp để kiểm tra thuật toán.

Các tài liệu cũ ở `docs/Muc_2_3_*` và `docs/Muc_2_4_*` là phân tích phiên bản trước tích hợp; đọc cùng hồ sơ này để tránh nhầm trạng thái hiện tại. Mục 3.1/3.2 vốn có trong KLTN nằm ngoài phần nghiệm thu Sprint này.
