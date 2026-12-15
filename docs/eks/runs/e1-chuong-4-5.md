# Kiểm chứng NetPolGuard trên Amazon EKS

## Chương 4. Thiết kế kiểm chứng

Mục tiêu là kiểm tra khả năng tái hiện sai lệch quyền khi triển khai NetPolGuard trên Kubernetes do AWS quản lý. Đơn vị đối chiếu là một ca thay đổi chính sách trên cùng phiên bản ứng dụng, cùng tập quan hệ và cùng quy tắc mạng. Việc trùng mã quan hệ chưa đủ để ghép cặp.

### Môi trường và dữ liệu

Phiên [E1](e1-20261214144050.md) ngày 14/12/2026 UTC tại Sydney dùng EKS 1.35.9, kubelet 1.35.11 trên một node m6i.xlarge chạy Amazon Linux 2023, 4 vCPU, RAM 16 GiB, gp3 40 GiB và giới hạn 58 Pod. VPC CNI cấp IP và tắt thực thi NetworkPolicy. Cilium 1.20.5 thực thi chính sách theo chế độ aws-cni. Hubble 1.20.5 cung cấp sự kiện POLICY_DENIED đúng luồng và cửa sổ thời gian. Timeout đơn lẻ không đủ để kết luận chặn.

| Ứng dụng | Bản nguồn | Pod ứng dụng | Quan hệ TAM | Đường allow trước policy | Ba lượt nền |
|---|---|---:|---:|---:|---|
| TeaStore | 14648b79406d | 7 | 21 | 14/14 | 21/21 mỗi lượt |
| Online Boutique | 5b608cb1dfe3 | 12 | 27 | 16/16 | 27/27 mỗi lượt |

Hai ứng dụng chạy tuần tự, một bản sao mỗi Deployment. Mỗi gói dùng thêm ba Pod hỗ trợ và bảy Pod thăm dò, bên cạnh Pod điều phối và bảy Pod hệ thống ở thời điểm kiểm tra tài nguyên. Mỗi Pod thăm dò yêu cầu 5m CPU và 16 MiB, giới hạn 1000m và 64 MiB. Python 3.12.9, kubectl 1.35.0, seed 20261020, thời hạn sẵn sàng 240 giây, timeout TCP một giây, một lần thử chính mỗi quan hệ và khoảng cách cấu hình 0,2 giây.

### Quy trình

TAM v1alpha1 quy định các kết nối cần kiểm tra. Sau khi xác nhận các đường được phép trước policy, runner triển khai nền và đo ba ma trận đầy đủ. Mỗi ca bắt đầu bằng một phép đo nền mới. Runner thay một policy, kiểm tra cấu hình đã áp dụng và revision tại endpoint, thu OAM rồi khôi phục policy và đo lại toàn bộ TAM. Việc ghép endpoint xét cả UID chủ sở hữu, địa chỉ IP và identity. Không suy quyền cho kết nối ngoài TAM. Xem [cấu hình và cách tái lập](../reproduce-120.md).

## Chương 5. Kết quả và giới hạn

### Quan sát EKS

[Hậu kiểm](e1-audit.md) tái tạo đúng hai bảng kết quả. Hai ứng dụng có tổng cộng 24 ma trận, 576 lượt thăm dò chính và 2.880 đối chứng. Trong đó sáu ma trận tại trạng thái thay đổi dùng để kiểm tra các giả thuyết ban đầu. Mỗi liên kết dẫn đến JSON của ứng dụng, trường cases được đánh số từ 0.

| Ứng dụng | Ca và vị trí bằng chứng | Dự kiến theo thiết kế | Quan sát | Khôi phục |
|---|---|---|---|---|
| TeaStore | [T3 · peer-mismatch · 0](e1-20261214144050-teastore-5.json) | r010 thiếu quyền | r010 thiếu quyền | 21/21 |
| TeaStore | [T1 · extra-peer · 2](e1-20261214144050-teastore-5.json) | r015 thừa quyền | r015 thừa quyền | 21/21 |
| TeaStore | [T2 · equivalent-peer · 1](e1-20261214144050-teastore-5.json) | Giữ nguyên | 21/21 khớp | 21/21 |
| Online Boutique | [B2 · peer-mismatch · 0](e1-20261214144050-online-boutique-1.json) | r008 thiếu quyền | r008 thiếu quyền | 27/27 |
| Online Boutique | [B3 · extra-peer · 2](e1-20261214144050-online-boutique-1.json) | r017 thừa quyền | r017 thừa quyền | 27/27 |
| Online Boutique | [B1 · equivalent-peer · 1](e1-20261214144050-online-boutique-1.json) | Giữ nguyên | 27/27 khớp | 27/27 |

Đổi selector thành nhãn không tồn tại làm gián đoạn webui → auth TCP/8080 và frontend → adservice TCP/9555. Thêm nguồn npg-outsider cho phép nguồn này truy cập hai đích tương ứng. Lặp selector không làm tăng tập nguồn được phép vì phép hợp hai tập giống nhau giữ nguyên tập ban đầu. Các diễn giải này dựa trên kết quả đã biết, không phải phiếu rà soát độc lập.

### Đối chiếu EKS với EC2/kind

[Bảng sáu dòng](e1-vs-ec2.csv) ghi tập sai lệch trước, trong và sau từng thay đổi. Ký hiệu [] chỉ áp dụng cho phép đo đầy đủ có tập sai lệch rỗng. Ghép được **3/6 ca**, cả **3/3 cặp** đều khớp. Ba ca Online Boutique thiếu bằng chứng EC2 tương ứng. Chưa suy rộng sang ứng dụng này.

Nguồn EC2 là [lượt 48738106362](https://github.com/hutusnov/KLTN/actions/runs/48738106362) ngày 11/12/2026, commit 417010c3e1aa5a4041c2be4b2c5146eff8e63bec. [Gói 16498834962](https://github.com/hutusnov/KLTN/actions/runs/48738106362/artifacts/16498834962) có SHA-256 `9a6cef08408feb2f5a24493f7e6ec509ea56e7e5676800cc44992fcd0e1ae9a4`. Đã kiểm 5.606 tệp theo artifact-hashes.json tại `evidence/runtime/rq-batch/experiment/`. Để tái lập, so sánh JSON đầu vào app, profile, tam, baseline và control-policies với teastore-5. Danh mục EC2 có chín ca, EKS có ba. Ghép riêng từng phần tử cases theo ID rồi kiểm tra toàn bộ nội dung, hai tệp before.json và after.json, nhãn namespace và template của 10 Deployment kể cả hỗ trợ. Đọc từng report.json ở raw/<ca>/{before,mutant,restored}, yêu cầu đủ 21 quan hệ trước khi so tập ID và hướng lỗi. Không sử dụng sáu mục chưa đo trong danh mục EC2.

Kết quả peer-mismatch còn được kiểm tra chéo bằng [cặp số 6](https://github.com/hutusnov/KLTN/actions/runs/48097466022), artifact 16188350593, 2.829 tệp full-matrix khớp bảng kê. Đây là phép lặp, không tăng số ca ghép được. EC2/kind dùng Kubernetes 1.33.0, Cilium 1.18.3, seed 20261211 và thời hạn sẵn sàng 600 giây ở lượt 48738106362. Không gộp thời gian hoặc quy chênh lệch cho nền tảng.

### Điều kiện sử dụng và phần cần bổ sung

- **RQ1 có 0/6 ca đủ điều kiện.** Người rà soát độc lập cần hoàn thành [sáu phiếu](../review/e1/README.md) trước khi xem đáp án, khai báo mức tiếp xúc và ghi nhận bất đồng. Giữ pending và evaluationEligible=false. Không tính precision, recall hoặc F1 từ kết quả chẩn đoán.
- Phía phụ trách EC2/kind cần bổ sung mã phiên, cấu hình, artifact và mã băm cho ba ca Online Boutique hoặc xác nhận chưa đo. Phía phụ trách EKS cập nhật bảng sau khi xác minh. Người phụ trách báo cáo kiểm tra số liệu trước khi tích hợp vào Word.
- **RQ2 chưa đo trên EKS.** [Điểm vào E1](../in_pod.py) chỉ chạy full-matrix. Sau P0, kiểm tra cùng quy ước thời gian và đầu vào cho hai chiến lược, thử TeaStore peer-mismatch và equivalent-peer, đảo thứ tự AB/BA giữa các lần lặp. Ghi số quan hệ, số probe, thời gian đo và toàn lượt, lỗi bỏ sót, báo động giả, nền và khôi phục theo từng cặp. Với mẫu số dương, tính 100 × (full − change) / full cho từng cặp trước khi lấy trung vị. Chỉ mở rộng khi đã giải thích chênh lệch. Lưu riêng kết quả thử và bộ 180 cặp EC2/kind.
