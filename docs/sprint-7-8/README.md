# Tuần 13–16: khắc phục và đánh giá chất lượng bản vá

Đối chiếu sheet `KLTN - Sync-up.xlsx`, các hàng 37–39 và 43; mốc mã nguồn `417010c3`, ngày 11/12/2026. Gói bổ sung chỉ nằm trong `docs/sprint-7-8`, không sửa source runtime, workflow hoặc hạ tầng production.

| Mục sheet | Tài liệu cần gắn | Trạng thái có căn cứ |
|---|---|---|
| 7.2 — Baseline remediation theo quy tắc | [7.2-baseline-remediation.md](7.2-baseline-remediation.md) | Có hiện thực và xác minh ca phát triển; giữ Completed trong phạm vi được nêu |
| 7.3 — AI giải thích drift và đề xuất YAML | [7.3-de-xuat-ai.md](7.3-de-xuat-ai.md) | In progress; có đường gọi local, bổ sung chuẩn bị Git diff; chưa nối diff vào inference hiện hành |
| 7.4 — Bộ test AI patch quality | [7.4-chat-luong-ban-va.md](7.4-chat-luong-ban-va.md) | Có tiêu chí, công cụ audit và kiểm thử; còn đóng băng/duyệt bộ độc lập |
| 8.3 — Đánh giá AI patch và rerun chính | [8.3-danh-gia-va-khoa-du-lieu.md](8.3-danh-gia-va-khoa-du-lieu.md) | In progress; đã chuẩn bị và phân tích lại lịch sử, chưa có lượt chính mới |

## Sản phẩm và kết quả mới

- Công cụ tạo cohort khóa nguồn: 12 ca ứng viên, 24 vị trí phương pháp, 10 ca thuộc phạm vi policy tĩnh và hai ca unsupported được giữ lại.
- Công cụ chuẩn bị request có Git diff và dấu băm; chưa gọi mô hình bằng request mở rộng.
- Công cụ audit hồ sơ verifier, cùng 14 unit/integration tests local đạt.
- Hai hồ sơ lịch sử `model-import` qua kiểm tra nhất quán artifact; không phải thực nghiệm mới, không được đưa vào tỷ lệ đánh giá chính.
- 24 vị trí chưa chạy được giữ là unverified, chỉ số đánh giá chính null.
- Suite upstream chạy 281 test, ba lỗi tại `test_bootstrap_package_retry.py` do đường gọi `wsl.exe -d Ubuntu-22.04` không thực thi thành công trên máy. Giữ log lỗi, không chỉnh code để bỏ qua.

## Điều kiện tiếp tục

AWS đăng nhập được; kiểm tra phạm vi tag/vùng của dự án chưa thấy instance lab đang hoạt động hoặc đã dừng. Local Kubernetes không kết nối được. Chưa tạo tài nguyên mới. Review độc lập và khóa thiết kế còn thiếu; không báo thiếu quyền cloud hoặc đã khóa dataset.

Trước khi chạy chính cần: hoàn tất review nhãn, khóa model/prompt, kiểm tra ứng dụng/controls trên lab, nối Git diff vào đường inference nếu dùng biến thể này, rồi chạy rule và model từ cùng trạng thái lỗi. Kết quả thuộc production verifier được tiêu thụ qua file; không sửa bộ verifier trong gói nghiên cứu này.

## Tái lập kiểm tra local

Tại gốc checkout của nhánh chứa gói này, dùng Python đã cài `requirements.lock`:

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m unittest discover -s docs/sprint-7-8/tools -p "test_*.py" -v
python docs/sprint-7-8/tools/prepare_cohort.py --output results/s7-s8-preparation-new/cohort.json
python docs/sprint-7-8/tools/evaluate_patch.py --manifest docs/sprint-7-8/evidence/historical-44660099443/manifest.json --output results/s7-s8-historical-audit-new
```

Lệnh cuối không chạy lại cloud. Không dùng output đã tồn tại. Manifest sơ bộ `cohort-candidate.json` và audit lần 01 được giữ làm lịch sử chuẩn bị; dùng `cohort-bound-candidate.json` cho bản có khóa nguồn. Tất cả kết quả dẫn tới [thư mục bằng chứng](evidence/).
