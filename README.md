# NetPolGuard

[Web UI cục bộ](docs/web-ui.md) · [Đối chiếu Web UI với CLI](docs/experiments/web-ui-parity.md) · [Đo trực tiếp](docs/experiments/web-ui-live.md) · [Hướng phát triển](docs/web-ui-roadmap.md)

[CLI theo dự án và báo cáo HTML](docs/workspace-cli.md) · [Amazon VPC CNI](infra/eks-vpc/README.md) · [Kiểm chứng CLI trên EKS](docs/experiments/eks-vpc-cli.md)

[Cài đặt CLI](docs/install-cli.md) · [Kiểm tra ứng dụng mới](docs/check-scope.md) · [Kịch bản trình diễn](docs/demo-thesis.md) · [Kết quả theo dạng lỗi](docs/experiments/rq1-replay.md)

[Thực nghiệm EC2 đơn nút – 180 cặp đo RQ1/RQ2](docs/experiments/ec2-180/README.md) · [Phân tích thuật toán RQ2](docs/experiments/rq2-destination.md)

Prototype nghiên cứu kiểm thử hồi quy NetworkPolicy theo ý định kết nối.

- Job 1.1: `literature/related-work-matrix.md`.
- Job 1.3: `research-design/research-design.md`.
- Job 2.1: schema và validator TAM offline, hướng dẫn tại `docs/tam-v1alpha1.md`.
- Job 2.2: OAM, phân loại TAM/OAM và báo cáo JSON/Markdown, hướng dẫn tại `docs/oam-v1alpha1.md`.
- Job 3.1: Change Analyzer offline cho manifest trước/sau, hướng dẫn và demo tại `docs/change-analyzer.md`.
- Job 3.2: Probe Planner full-matrix/change-aware và dependency graph offline, hướng dẫn tại `docs/probe-planner.md`.
- Job 3.3: [taxonomy và mutation operators](docs/mutation-operators.md), bộ ca có guard và expected drift.
- Job 3.4: [ground-truth mutation cases](docs/ground-truth-cases.md), kiểm chứng nhãn và quy tắc chấm điểm.
- Job 4.1 (phạm vi offline): `run-offline` dùng chung CLI với `probe`; [hướng dẫn](docs/offline-orchestration.md).
- Job 4.3: [ứng dụng benchmark và baseline](docs/benchmark-applications.md), bundle TeaStore/Online Boutique/Train Ticket có source và image lock.
- Job 4.4: [mutation injector và experiment runner](docs/mutation-experiment-runner.md), đo bằng TAM/OAM chính, reset có guard, raw/summary tách riêng.

Tuần 3–4: bắt đầu tại [bộ hồ sơ Sprint 2](docs/sprint-2/README.md). Mỗi mục 2.1–2.5 có tổng hợp kiến thức, nội dung thực hiện, kết quả và giới hạn riêng.

Tuần 5–6: [bộ hồ sơ Sprint 3](docs/sprint-3/README.md) liên kết mục 3.1–3.4, corpus mutation và bằng chứng kiểm tra. Corpus hiện hành nằm ở `benchmarks/mutations/v2`; nhãn chưa qua review độc lập vẫn được giữ ở trạng thái pending.

Tuần 7–8: [bộ hồ sơ Sprint 4](docs/sprint-4/README.md) ghi trạng thái từng ứng dụng và bằng chứng mới. Source pinning, unit test và API dry-run không thay thế baseline OAM khớp TAM; Train Ticket cần testbed đủ tài nguyên trước khi được công nhận.

Đã hợp nhất probe Pod chuyên dụng và Cilium readiness barrier vào `src/netpolguard/runtime`, nối với TAM/OAM v1alpha1 qua lệnh `probe`. Fixture lab nằm ở `examples/runtime`, kịch bản chạy ở `scripts/run_s2_lab.py`. Kết quả lab nhỏ không thay thế benchmark hay chứng minh độ chính xác tổng quát.

Lệnh `probe` yêu cầu `--controls examples/runtime/controls.json`; áp dụng thêm fixture `controls-app.yaml`. Xem [control độc lập và mã thoát điều phối](docs/runtime-controls.md). `report.exitCode` là kết luận connectivity; mã thoát tiến trình là `report.orchestration.exitCode`, có tính lỗi lifecycle/cleanup.

Python 3.11+; môi trường local dùng `.venv/Scripts/python.exe`. Cài đặt: `python -m pip install -r requirements.lock` rồi `python -m pip install --no-deps -e .`. Chạy tests: `python -m unittest discover -s tests -v`.
