# Kết quả cặp đo 1 trong môi trường khóa phiên bản

Hậu kiểm ngày 06/12/2026. Lượt GitHub Actions `47471042379` kết thúc thành công, mã nguồn thực nghiệm `e1bfde9f3d367f3aa6e3bd75be3263e8cf33ee23`. Đây là cặp đo đầu tiên sau lượt làm nóng, không phải cặp chẩn đoán cũ.

## Nền và phương pháp

TeaStore 1.4.2 trên EC2 m7i-flex.large (2 vCPU, 8 GiB RAM danh nghĩa, gp3 30 GiB), kind một control-plane, Kubernetes v1.33.0, Cilium 1.18.3. Mỗi Deployment một replica: 7 Pod ứng dụng và 3 Pod đối chứng; xem [phụ lục thông số](../thong-so-day-du-teastore.md) để đối chiếu cổng, tài nguyên và cấu hình thăm dò của cùng định nghĩa thực nghiệm.

Ca `peer-mismatch`: thay peer selector ingress auth, dự kiến webui → auth TCP/8080 thiếu quyền. TAM có 21 quan hệ, timeout 1 giây, 1 lần thử, 3 baseline đầu mỗi chiến lược; baseline trước/sau lỗi luôn đo full-matrix. Thứ tự cặp 1: change-aware rồi full-matrix, theo seed 20261130. Nhãn độc lập còn pending.

## Kết quả đã hậu kiểm

| Chỉ số tại cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Quan hệ khớp | 20 | 20 |
| Thiếu quyền | 1 | 1 |
| Thừa quyền / chưa quan sát / chưa thể kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe chính / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian cửa sổ (giây) | 96,826562 | 96,611629 |
| CPU user / system tiến trình điều phối (giây) | 0,47 / 0,12 | 0,48 / 0,12 |
| RSS đầu / cuối (byte) | 35364864 / 35364864 | 35049472 / 35057664 |

Giảm probe bằng 0%; chênh lệch thời gian khoảng 0,222% trong cặp này. Một cặp chưa chứng minh tăng tốc. CPU/RSS chỉ thuộc tiến trình điều phối, không gồm kubectl, Pod hoặc toàn cụm; RSS không phải đỉnh. Không quy đổi thời gian cửa sổ thành hóa đơn AWS.

Bộ tổng hợp kiểm tra hash, mã nguồn, cấu hình môi trường khóa và các cửa sổ baseline/TAM/OAM; chấp nhận cặp 1 ở mức `diagnostic-summary`. Cặp 2–6 chưa có trong gói, không phải năm lượt thất bại. `mainEvaluationEligible=false` được giữ nguyên.

Đối chiếu bổ sung giữa lượt làm nóng và cặp 1: bốn bản ghi `environment.json` (hai chiến lược mỗi lượt) đều khớp, không thiếu bản ghi và đã kiểm tra hash. Biên nhận: `results/teastore-locked-environment-review-20261206-01.json`, trạng thái `matching-records`. Phạm vi chỉ gồm Python, thư viện và hợp đồng runtime; không chứng minh mức tranh chấp máy chủ hay toàn bộ cấu hình cụm tương đương.

## Bằng chứng và thu hồi

- Thư mục: `results/teastore-locked-pair-1-47471042379/`.
- Báo cáo hậu kiểm: `paired-summary.json`.
- SHA-256 gói `lab/evidence.tar.gz`: `13614115c730a6309df8611c6b344a169c1d347004c7b4846203588ecc2595ad`, khớp `export-verified.json`.
- Hash định nghĩa: `984aabf326902373eb9efaab4de915c4c6c7e1f4648509896720a084f02bcba3`, cùng lượt làm nóng mới; không ghép dữ liệu cũ khác định nghĩa.
- Biên nhận cleanup: `exported=true`, EC2 `i-0643e19ef73e11d95` terminated; EBS liên quan `vol-0bf7035471f8e6de1`. Workflow cleanup thành công sau kiểm tra thu hồi ổ đĩa. Phiên AWS CLI cục bộ hết hạn khi hậu kiểm, nên chưa có kiểm kê độc lập mới.
- Đã gỡ quyền triển khai nhánh tạm; môi trường aws-lab chỉ còn chính sách nhánh main.

Còn năm cặp đo theo định nghĩa mới, đối chiếu môi trường giữa các lượt và duyệt nhãn độc lập. Kết quả này đánh giá phép thử hồi quy, chưa phải kết quả huấn luyện hoặc đánh giá bản vá mô hình trên TeaStore.

Sau đăng nhập lại ngày 06/12/2026, truy vấn EC2 trực tiếp cho ID máy và ổ đĩa trên đều trả danh sách rỗng, bổ sung kiểm tra độc lập cho biên nhận workflow. Lưu tại `cleanup-observation-20261206.json` trong thư mục kết quả. Cặp 2 đã khởi chạy riêng ở lượt `47551567089`; chưa tính là kết quả hoàn tất.
