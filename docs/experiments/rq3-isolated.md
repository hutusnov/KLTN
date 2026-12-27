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

## Đối chiếu dự đoán với kết nối thực tế

[Các dự đoán được lưu trước thử nghiệm](rq3-group-npguard.json) dùng cùng danh sách tài nguyên với bốn lượt đo. Công cụ đối chiếu kiểm tra mã băm danh sách ở từng trạng thái rồi ghép theo ứng dụng, phương pháp, phạm vi và mã quan hệ. Kết quả chi tiết nằm trong [bảng từng quan hệ](rq3-runtime-predictions.csv).

| Trạng thái | Dự đoán nội bộ khớp | NP-Guard khớp trên phần so sánh được | Lượt NP-Guard không so sánh |
|---|---:|---:|---:|
| Chính sách nền | 124/124 | 120/120 | 4 |
| Sau khi gây lỗi | 124/124 | 120/120 | 4 |
| Sau khi vá | 124/124 | 120/120 | 4 |

Mỗi trạng thái có 2 × (21 + 5 + 27 + 9) = 124 lượt gồm cả quan hệ bổ sung. Ba trạng thái dùng lại 62 quan hệ trên hai ca phát triển. Không diễn giải 372 lượt như 372 lỗi độc lập hoặc dùng làm độ chính xác RQ1. Bộ đối chiếu NP-Guard loại quan hệ cùng dịch vụ, gồm r008 của TeaStore và extra-6 của Online Boutique, mỗi quan hệ lặp ở hai phương pháp. Các ô bị loại không được tính là dự đoán khớp.

Kết quả làm rõ giới hạn của bản vá. Trên TeaStore, kết nối từ teastore-recommender đến chính dịch vụ này thuộc TAM nên được phục hồi. Trên Online Boutique, kết nối từ productcatalogservice đến chính dịch vụ này thuộc nhóm kiểm tra bổ sung nên vẫn bị chặn. Cả hai hiện tượng đều xuất hiện với cả hai phương pháp. Việc khôi phục đủ TAM không đồng nghĩa khôi phục tất cả quyền của cấu hình nền.

Để dựng lại bảng từ cùng thư mục evidence, chạy các lệnh sau. Chương trình sử dụng kết quả NP-Guard đã lưu, không chạy lại bộ phân tích.

~~~powershell
python -m scripts.rq3_runtime_predictions evidence predictions.csv
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-runtime-predictions.csv predictions.csv
~~~

## Đối chiếu bốn tiêu chí RQ3 trong mục 8 của đề cương

[Tổng hợp từ bốn gói gốc](rq3-paired-metrics.json) dùng hai ca phát triển đã chọn trước cho mỗi phương pháp. Mẫu số 2 chỉ gồm các đề xuất đã chốt để thử trên cụm. Không dùng tỷ lệ này để suy ra khả năng sinh bản vá thành công trên toàn bộ yêu cầu gửi cho mô hình.

| Tiêu chí | Qwen3 | Quy tắc |
|---|---:|---:|
| YAML gốc đọc được và khớp đề xuất | 2/2 | Không có tệp YAML gốc |
| Chuyển đối tượng JSON sang YAML rồi đọc lại không đổi | Không dùng | 2/2 |
| Kubernetes chấp nhận bản vá | 2/2 | 2/2 |
| Khắc phục đủ sai lệch mục tiêu | 2/2 | 2/2 |
| Không phát sinh sai lệch mới trong TAM | 2/2 | 2/2 |
| Đạt tất cả điều kiện khôi phục trong TAM | 2/2 | 2/2 |
| Khôi phục cả TAM lẫn mọi kết nối bổ sung đã đo | 0/2 | 0/2 |

Hàng cuối là phép kiểm tra bổ sung. Năm kết nối TeaStore và chín kết nối Online Boutique bị chặn ngay sau đột biến, trước khi áp dụng bản vá. Chúng vẫn bị chặn sau sửa. Không có bằng chứng bản vá gây ra các lỗi này. Việc có nên mở lại các kết nối đó phụ thuộc vào ý định nghiệp vụ. Nếu chủ ứng dụng yêu cầu duy trì một kết nối, cần bổ sung yêu cầu vào TAM trước đợt đánh giá tiếp theo.

Để tái lập, dùng bốn thư mục trong biến $folders ở trên và kho Git có phiên bản 89c41ba8. Chương trình kiểm tra lại mã băm, đối chiếu đề xuất gốc, phản hồi API và các trạng thái trước, sau, hoàn tác và khôi phục. Không gọi lại mô hình.

~~~powershell
python -m scripts.rq3_paired_metrics metrics-local.json @folders
git diff --no-index --ignore-cr-at-eol docs/experiments/rq3-paired-metrics.json metrics-local.json
~~~

### Tái lập ngoại tuyến khi không có lịch sử Git

Có thể thêm `--originals <thư-mục>` vào lệnh trên. Thư mục này chứa sáu tệp nguyên gốc từ `docs/sprint-8/grouped/trial` tại commit `89c41ba8501faae1449537edfa27b5e0238f3f3f`. Với mỗi tên `tea` và `catalog`, cần có `<tên>/proposal.json`, `<tên>/candidate.yaml` và `<tên>-rule.json`. Giữ nguyên từng byte khi xuất. Chương trình đối chiếu SHA-256 trước khi đọc đề xuất, dừng nếu thiếu hoặc thay đổi tệp. Bốn thư mục đo vẫn phải có đầy đủ nhật ký và SHA256SUMS. Không tái sinh bản vá hay chạy lại cụm.
