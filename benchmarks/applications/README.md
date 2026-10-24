# Bundle ứng dụng benchmark — Sprint 4

Ba bundle dùng TAM/OAM `netpolguard/v1alpha1`: [TeaStore](teastore/generated/profile.json), [Online Boutique](online-boutique/generated/profile.json), [Train Ticket](train-ticket/generated/profile.json).

`upstream/` giữ source chính thức và giấy phép; không sửa các file này để phù hợp lab. `source-lock.json` và `image-lock.json` giữ provenance/digest. `generated/` chứa manifest đã chuẩn hóa, inventory template, connectivity có dẫn chứng, TAM, baseline, controls, case và hash. Trạng thái `baselineAccepted=false` trong profile là mặc định thiết kế; bằng chứng công nhận baseline chỉ nằm trong kết quả thực nghiệm cụ thể.

Tái sinh vào thư mục mới:

```powershell
.\.venv\Scripts\python.exe scripts/build_s4_profiles.py --output results/s4-regenerated-new
```

Chạy thật bằng `scripts/run_s4_experiment.py`; không áp thủ công mutant lên namespace dùng chung. Mỗi lượt dùng namespace riêng, raw/summary tách biệt và cleanup có ownership guard.

Đọc [Job 4.3](../../docs/benchmark-applications.md) để hiểu nguồn, intent và giới hạn baseline rộng nội bộ; [Job 4.4](../../docs/mutation-experiment-runner.md) để tái lập runner; [Sprint 4](../../docs/sprint-4/README.md) để xem trạng thái thực nghiệm. Kiểm tra tĩnh hoặc image pinning không thay thế OAM khớp TAM.
