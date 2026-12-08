# Kết quả cặp 4 trong môi trường khóa phiên bản

Lượt [47855627374](https://github.com/hutusnov/KLTN/actions/runs/47855627374), nguồn `93a1c1b334ff4d7360b2a96efe16d6163411d3ed`, hoàn tất thành công. Phép đo chạy từ 15:39:05 đến 16:01:55 UTC ngày 07/12/2026; hậu kiểm ngày 08/12/2026 theo giờ Việt Nam. Thứ tự: full-matrix rồi change-aware. Cấu hình, replica, cổng và giới hạn tài nguyên: [phụ lục TeaStore](../thong-so-day-du-teastore.md).

Nền thử là EC2 m7i-flex.large, 2 vCPU, RAM danh nghĩa 8 GiB, gp3 30 GiB; cụm kind có một control-plane, Kubernetes v1.33.0, Cilium 1.18.3. TeaStore có 7 Deployment ứng dụng và 3 đối chứng, mỗi Deployment 1 replica; thêm 7 Pod thăm dò trong cửa sổ đo. DB dùng TCP/3306, sáu dịch vụ Java dùng TCP/8080; đối chứng TCP/8090 và TCP/8091. Không coi 17 Pod trong namespace là tổng Pod toàn cụm hoặc đỉnh đo tài nguyên.

Ca peer-mismatch thay bộ chọn nguồn ingress của auth; quan hệ dự kiến bị ảnh hưởng là r010 webui → auth TCP/8080. Nhãn độc lập vẫn chờ duyệt, nên đây là kết quả chẩn đoán, chưa dùng để kết luận độ chính xác tổng quát.

| Chỉ số cửa sổ lỗi | Full-matrix | Change-aware |
|---|---:|---:|
| Khớp / thiếu quyền | 20 / 1 | 20 / 1 |
| Thừa quyền / chưa quan sát / chưa kết luận | 0 / 0 / 0 | 0 / 0 / 0 |
| Probe / lần thử chính | 21 / 21 | 21 / 21 |
| Thời gian (giây) | 95,431471 | 93,691344 |
| CPU user / system điều phối (giây) | 0,45 / 0,10 | 0,45 / 0,10 |
| RSS đầu / cuối (byte) | 34725888 / 34926592 | 35196928 / 35831808 |

Ba baseline đầu, cửa sổ trước lỗi và sau khôi phục đều khớp 21/21 ở mỗi chiến lược. Không giảm probe; chênh lệch thời gian 1,823% trong cặp này không chứng minh tăng tốc đáng kể. CPU/RSS chỉ đo tiến trình điều phối, không gồm kubectl, Pod hoặc toàn cụm; RSS không phải giá trị đỉnh.

Bằng chứng nằm tại `results/teastore-locked-pair-4-47855627374/`. `paired-summary.json` chấp nhận cặp 4 sau kiểm tra hash, baseline và TAM/OAM. Các cặp khác bị ghi thiếu trong bản tổng hợp riêng này vì không nằm trong artifact cặp 4, không phải lượt đo thất bại. `environment-review.json` xác nhận 10 bản ghi Python/thư viện của làm nóng và cặp 1–4 khớp, không thiếu; không chứng minh toàn bộ máy chủ tương đương. Định nghĩa thực nghiệm: `984aabf326902373eb9efaab4de915c4c6c7e1f4648509896720a084f02bcba3`.

SHA-256 `lab/evidence.tar.gz` khớp biên nhận: `92ef59bd45cb65c7e7062b596af5390dd901d6fda5c7064f367e842c72baa674`. Artifact lab `16079654126`, cleanup `16078594132`. Cleanup ghi exported=true, EC2 `i-052dcdb8d44621760` terminated; ổ liên quan `vol-0f51ffe67e54eefbd`. Workflow cleanup thành công, quyền nhánh tạm `69900667` đã gỡ. Kiểm kê AWS độc lập sau đó chưa thực hiện được vì công cụ kết nối trả lỗi; không tuyên bố toàn project không còn chi phí.

Hiện đã hậu kiểm 4/6 cặp mới. Còn cặp 5–6, rà soát nhãn độc lập và tổng hợp toàn bộ cohort. Đây chưa phải đánh giá bản vá mô hình trên TeaStore.
