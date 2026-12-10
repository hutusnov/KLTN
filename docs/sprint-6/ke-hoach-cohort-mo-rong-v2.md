# Cohort mở rộng v2 cho RQ1/RQ2

## Yêu cầu và phạm vi

Thực thi 18 ca ứng viên của TeaStore và Online Boutique bằng cả full-matrix và change-aware. Mục tiêu gần nhất là có bằng chứng runtime cho nhiều nhóm biến đổi và đo chi phí từng lượt; không thêm chức năng khắc phục. Nhãn chưa được duyệt độc lập nên mọi kết quả vẫn là chẩn đoán, `mainEvaluationEligible=false`.

Đây là kế hoạch mới cho [bộ v2](../../benchmarks/extended-candidates-v2/README.md), không ghi đè cohort lịch sử hoặc nhập vào sáu cặp TeaStore đã đo. Chưa có phép đo runtime nào từ bước chuẩn bị này.

## Thiết kế khóa trước phép đo

Mỗi ứng dụng chia ba lô, mỗi lô ba ca:

| Lô | Các ca |
|---|---|
| 1 | peer-mismatch, extra-peer, equivalent-peer |
| 2 | port-mismatch, protocol-mismatch, missing-rule |
| 3 | extra-open-rule, target-mismatch, missing-app-policy |

Có 12 lượt ứng dụng–lô–chiến lược, tương ứng 36 ca-lượt nhưng chỉ 18 ca ứng dụng duy nhất. Thứ tự hai chiến lược được đảo xen kẽ giữa ứng dụng/lô trong `cohort_schedule()`. Đây là cân bằng thứ tự, không phải thí nghiệm hiệu năng có lặp hoặc random hóa đầy đủ. Mỗi cặp giữ cùng thứ tự ca với seed 20261211.

Mỗi lượt: ba baseline ban đầu, rồi baseline trước → mutant → baseline khôi phục cho từng ca. Tổng dự kiến 12 cửa sổ đo/lượt; cả cohort có 144 cửa sổ, trong đó 36 mutant và 108 baseline. Các baseline luôn dùng full-matrix. Một attempt/quan hệ, timeout kết nối 1 giây, khoảng cách trial 0,2 giây, readiness tối đa 600 giây, CPU limit probe 1000m. Không so thời gian trực tiếp với lượt dùng cấu hình probe khác.

Một lượt được ghi nhận đo đủ khi baseline hợp lệ, đủ ba ca, phép đo phần được chọn hoàn tất, baseline khôi phục đạt và cleanup namespace đạt. Kết quả khác nhãn ứng viên vẫn được giữ và báo cáo; không loại bỏ để tăng accuracy. Thu hồi máy/ổ ở tầng AWS là điều kiện riêng, không được suy từ cleanup namespace.

Manifest giữ mã băm bundle, package thực sự được import, script điều phối, source/image lock và khóa Python/thư viện. `comparisonDefinitionSha256` loại riêng tên chiến lược để kiểm tra hai lượt có cùng định nghĩa; nó không thay việc đối chiếu cấu hình cụm thực tế và inventory live.

## Cách chuẩn bị và chạy

Đặt `PYTHONPATH=src`, dùng Python của dự án; đầu ra phải mới:

```powershell
python scripts/run_extended_batch.py --application teastore --strategy full-matrix --batch 1 --output results/extended-preparation-new
```

Mặc định chỉ chuẩn bị. Thực thi cần thêm `--execute --context kind-netpolguard-aws --kubeconfig <file-lab>`, đồng thời khớp `scripts/teastore-runtime-lock.json`. Không dùng lệnh thực thi trên máy hoặc context khác. Tên context chỉ là chốt tránh nhầm; phạm vi sở hữu, định danh project và điều kiện lab vẫn phải kiểm tra riêng.

## Kết quả chuẩn bị

Bốn kiểm thử chuyên biệt đạt: bao phủ đầy đủ hai ứng dụng × ba lô × hai chiến lược; khóa đầu vào/nguồn và thứ tự tương ứng; từ chối môi trường chưa xác nhận trước khi tạo output; không coi lệch nhãn ứng viên là lỗi làm mất mẫu nếu phép đo hoàn tất; yêu cầu khôi phục/cleanup.

Đã chuẩn bị 12 lượt local tại `results/extended-cohort-preparation-20261211-02`, sáu cặp định nghĩa khớp nhau. [Lịch chuẩn bị](../../results/extended-cohort-preparation-20261211-02/schedule.json) chỉ chứng minh cấu hình đã được đóng gói, không phải thực nghiệm đã chạy.

## Phần còn thiếu

- Nối bộ chạy với workflow xuất artifact/thu hồi AWS hiện có; chưa tạo lab trong lần chuẩn bị này.
- Kiểm tra tài nguyên, rollout, baseline và điều kiện mạng cho từng ứng dụng trên lab thực.
- Thu inventory Pod/replica/cổng, phiên bản cụm, raw OAM/report, thời gian và kế hoạch lựa chọn; đối chiếu mã băm trước khi dọn tài nguyên.
- Hậu kiểm từng lượt và ghép cặp theo định nghĩa/môi trường. Không suy giảm probe từ tên change-aware: heuristic hiện mở rộng theo namespace và có thể chọn toàn TAM.
- Phê duyệt nhãn độc lập trước khi dùng kết quả làm đánh giá chính; hai slot có hỗ trợ không đáp ứng điều kiện này. Phần quy mô lớn/Train Ticket vẫn là công việc riêng chưa hoàn tất.
