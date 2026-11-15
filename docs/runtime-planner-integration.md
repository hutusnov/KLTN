# Job 4.1 — Nối Probe Planner với runtime

> Hồ sơ lần tích hợp ngày 16/10/2026. Mã CLI, runtime và kiểm thử tương ứng đã được
> đưa vào `main`; ngày 15/11 đối chiếu lại thấy các phần này trùng với nhánh runtime.
> Các số liệu và giới hạn dưới đây thuộc lần kiểm chứng lịch sử, không phải lượt đo mới.

## Yêu cầu và cơ sở

Tiếp tục phần CLI/điều phối của Tú trên mã probe/readiness do Việt cập nhật. Đã cập nhật từ origin/main tới `7a50764` (sau `db9bdf7`), làm việc trên `feature/runtime-orchestration`.

TAM vẫn là oracle đầy đủ. Chọn ít relation chỉ giảm phạm vi đo, không biến các relation còn lại thành match. Đây là quyết định thiết kế theo hợp đồng TAM/OAM, không phải kết quả đánh giá recall.

## Nội dung đã làm

- `probe` nhận `--strategy full-matrix|change-aware`, `--before`, `--after`, `--baseline-tam`, `--default-namespace`.
- CLI gọi Planner trước khi tạo client, lưu `logical-plan.json` và đưa danh sách relation cho runtime.
- Runtime chuyển relation đã chọn thành flow cho dedicated backend. Không cắt TAM để tạo hash mới.
- OAM mang strategy tương ứng, giữ hash TAM gốc và chỉ chứa probe thuộc relation được chọn.
- Kế hoạch rỗng không gọi dedicated backend, không tạo mẫu đo; trả inconclusive/exit 3.
- Full-matrix vẫn mặc định chọn mọi relation. Selection sai hoặc full-matrix thiếu relation bị từ chối trước backend.
- `evidence.planning` giữ hash manifest đầu vào Planner; `evidence.selection` giữ strategy, relation IDs và hash TAM.

## Tái lập

Chạy unit/integration test với backend giả lập:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Lệnh runtime sau dành cho **lab NetPolGuard đã chuẩn bị**, thay context và snapshot đúng revision thực tế:

```powershell
.\.venv\Scripts\python.exe -m netpolguard probe --tam examples/runtime/tam.yaml --controls examples/runtime/controls.json --context <lab-context> --output results/<new-run> --strategy change-aware --baseline-tam <baseline-tam> --before <before.json> --after <after.json>
```

Không dùng dấu `<...>` nguyên văn. Thư mục output phải chưa tồn tại. Lệnh này không triển khai snapshot: người chạy phải bảo đảm policy đang áp dụng tương ứng snapshot sau.

## Kết quả kiểm chứng

- 135 test đã đạt; log tại `results/runtime-planner-20261016T021303Z/tests.txt`.
- Mã: `src/netpolguard/cli.py`, `src/netpolguard/runtime/runner.py`.
- Test mới: `tests/test_runtime_planning.py`; tái sử dụng fixture có bằng chứng control từ `tests/test_runtime_integration.py`.
- Kiểm tra chọn flow, OAM giữ TAM gốc, relation chưa đo, empty plan không gọi backend, selection lỗi, full-matrix tương thích và CLI lưu artifact.
- Đây là kiểm chứng bằng mock/fixture. Không coi các kết quả runtime lịch sử được pull từ Việt là lần chạy mới trên mã vừa sửa.

## Giới hạn và việc còn lại

1. Chưa chạy thực nghiệm mới trên lab NetPolGuard; các kiểm tra của lần tích hợp này dùng mock/fixture.
2. Backend vẫn có các giới hạn tập con NetworkPolicy của Việt, gồm barrier chỉ hỗ trợ peer podSelector cùng namespace; việc Planner giữ namespaceSelector không khiến backend tự hỗ trợ nó.
3. Hash snapshot trong evidence phục vụ truy vết, chưa chứng minh snapshot trùng live manifest. Revision gate của backend và hash đầu vào Planner là hai loại bằng chứng khác nhau.
4. Change-aware có relation bỏ qua vẫn trả inconclusive nếu không có drift theo comparator toàn TAM. Chưa triển khai cơ chế tái sử dụng baseline cho CI pass.
5. Backend có thể vẫn kiểm tra inventory toàn TAM. Chưa đo giảm chi phí hoặc recall; cần lab phù hợp và mutation có ground truth để đánh giá.

## Tài liệu liên quan

- `docs/probe-planner.md`: quy tắc chọn phạm vi.
- `docs/runtime-controls.md`: bằng chứng phép đo và control.
- `docs/sprint-2/ket-qua-tich-hop-20261014.md`: kết quả tích hợp lịch sử của Việt.
- `docs/oam-v1alpha1.md`: hợp đồng dữ liệu và giới hạn diễn giải.
