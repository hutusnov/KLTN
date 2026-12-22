# RQ3 – Kiểm chứng bốn bản vá trên hai ca thiếu quyền

Ngày 22/12/2026 UTC, nhóm so sánh hai cách sửa trên cùng lỗi của mỗi ứng dụng. Mỗi phương pháp đạt 2/2 ca trong TAM. Đây là hai ca đã dùng khi phát triển, mỗi ca có hai bản vá. Kết quả chưa cho thấy phương pháp nào tốt hơn hoặc khả năng khái quát sang lỗi khác.

| Ứng dụng và đích | Bản vá theo quy tắc | Bản vá Qwen3 | Sau sửa, mỗi phương pháp | Ngoài TAM, mỗi phương pháp |
|---|---|---|---|---|
| TeaStore, teastore-recommender, TCP 8080 | [2 quy tắc](https://github.com/hutusnov/KLTN/actions/runs/50964991408) | [1 quy tắc](https://github.com/hutusnov/KLTN/actions/runs/50964994679) | Khôi phục r008 và r013, khớp 21/21 | 5 kết nối vẫn bị chặn |
| Online Boutique, productcatalogservice, TCP 3550 | [3 quy tắc](https://github.com/hutusnov/KLTN/actions/runs/50964998595) | [1 quy tắc](https://github.com/hutusnov/KLTN/actions/runs/50965001559) | Khôi phục r006, r012 và r016, khớp 27/27 | 9 kết nối vẫn bị chặn |

Số quy tắc là số phần tử ingress, không đo mức an toàn. Các nguồn trong TeaStore là teastore-recommender và teastore-webui. Các nguồn trong Online Boutique là checkoutservice, frontend và recommendationservice. Cả bốn bản vá được Kubernetes chấp nhận. Từng phản hồi được đối chiếu với nội dung đề xuất và phiên bản chính sách quan sát được. Không có sai lệch mới trong TAM hoặc trong các quan hệ kiểm tra bổ sung. Các kết nối ngoài TAM nêu trên hoạt động ở cấu hình nền, bị chặn sau khi tạo lỗi và vẫn bị chặn sau bản vá. Chưa xác định đây có phải các quyền nghiệp vụ cần giữ hay không. Vì vậy cả bốn bản vá cần người phụ trách rà soát.

## Cách đo

Mỗi lượt chạy trên một cụm kind tạm, một nút, Kubernetes 1.33.0 và Cilium 1.18.3. GitHub Actions chạy quy trình b975f092, mã thử nghiệm eb375849 và dữ liệu đề xuất 89c41ba8. Nhóm dùng lại đề xuất đã chốt, không gọi mô hình mới. Mỗi lần thăm dò dùng một lần thử với thời hạn một giây. Xem trial/run.json, trial/cluster.json và trial/before.json cho cấu hình cụ thể.

1. Kiểm tra kết nối mở, chính sách nền và các quan hệ bổ sung ở trạng thái nền.
2. Tạo lỗi rồi đo toàn bộ TAM và các quan hệ bổ sung.
3. Áp dụng bản vá đã chốt, lưu phản hồi API, đo lại cả hai tập.
4. Hoàn tác bản vá, xác nhận lỗi cũ xuất hiện trở lại trong TAM.
5. Khôi phục chính sách nền và xác nhận cả hai tập đều khớp.

Mỗi lượt có 10 bước đo. TeaStore thực hiện 400 lần thử chính mỗi phương pháp, Online Boutique thực hiện 198. Bốn cụm đã được thu hồi. Trạng thái thành công của công việc GitHub chỉ xác nhận quy trình thực thi hoàn tất. Kết luận về bản vá dựa trên [kết quả phát lại](rq3-frozen-series.json), bao gồm phản hồi API, sai lệch trước và sau, kiểm tra bổ sung, hoàn tác và phục hồi. Không tự động hợp nhất bản vá.

## Tái lập ngoại tuyến

Gói NetPolGuard-RQ3-4trials-b975f092.zip lưu riêng, SHA-256 `0583f9b36711f7f66ae071b872c850f8eb1f8435673c1ae87666612c92e65b9c`. Giải nén vào thư mục mới evidence. Từ gốc nhánh nghiên cứu với Python 3.12 và requirements.lock, chạy các lệnh sau.

~~~powershell
$env:PYTHONPATH='src;.'
$folders = @(Get-ChildItem evidence/rq3-*-patch-*-509*-1 -Directory | ForEach-Object { $_.FullName })
python -m scripts.replay_frozen_series rebuilt.json @folders
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-frozen-series.json rebuilt.json
~~~

Công cụ kiểm tra SHA256SUMS, mã nguồn, dữ liệu đề xuất, mã thoát và kết quả từng lượt. Chỉ so sánh khi hai phương pháp bắt đầu với cùng tập sai lệch ở cả hai phạm vi.
