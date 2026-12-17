# Train Ticket – thử nghiệm ghép cặp trên một nút

Đây là kế hoạch chưa chạy trên cụm. Dùng bộ [Train Ticket đã cố định](../../benchmarks/applications/train-ticket/generated/profile.json), TAM gốc 216 quan hệ và ba ca từ [cases.json](../../benchmarks/applications/train-ticket/generated/cases.json). Bộ 225 quan hệ đề xuất và 204 thay đổi mô phỏng thuộc phân tích riêng.

## Câu hỏi và phạm vi

Khi thay đổi nguồn được phép đến ts-admin-basic-info-service qua TCP/18767, S2 có phát hiện cùng sai lệch với toàn ma trận không? Cả ba ca cùng tác động đến một dịch vụ. Mỗi ca chạy hai lượt ghép cặp, đảo thứ tự chiến lược. Sáu cặp này để thử quy trình. Chưa đủ để ước lượng hiệu năng trên toàn ứng dụng.

| Ca | Dự kiến từ cấu hình | Quan hệ cần chú ý |
|---|---|---|
| peer-mismatch | Thiếu quyền | r110 từ ts-ui-dashboard |
| extra-peer | Thừa quyền | r150 từ npg-outsider |
| equivalent-peer | Không đổi quyền | Kiểm tra cả hai quan hệ |

Toàn ma trận dự kiến thử 216 kết nối chính mỗi ca. S2 chọn r110 và r150, mỗi quan hệ có một cặp Pod. Ngoài ra mỗi lần thử chính có năm phép đối chứng khi quy trình hoàn tất. Chỉ ghi nhận kết quả sau khi kiểm tra OAM. Nhãn dự kiến không được đưa vào quyết định chọn quan hệ.

## Chuẩn bị ngoại tuyến

Chạy tại thư mục gốc với môi trường Python của dự án. Chọn thư mục đầu ra chưa tồn tại.

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.pre_policy_scale train-ticket open-plan
python -m scripts.prepare_s2 train-ticket paired-plan
python -m unittest discover -s tests -p test_s2_ticket.py
```

Hai lệnh đầu chỉ xuất cấu hình. Đối chiếu tam.json, controls.json và app.json giữa hai thư mục. Xem schedule.json để biết ca, thứ tự và số lần thử dự kiến.

## Khi có cụm thử nghiệm được phép sử dụng

1. Dùng cụm kind một nút có Cilium, tách khỏi môi trường khác. Tạo riêng không gian tên kltn-s4-train-ticket có nhãn netpolguard-lab=rq-single, chỉ có chính sách đối chứng npg-sentinel-ingress từ open-plan/inputs/train-ticket/sentinel.json. Kiểm tra [sức chứa](replica-demand.md). Cần thêm 111 vị trí Pod ngoài tải hệ thống. Không dùng nút giới hạn 110 Pod.
2. Thực hiện kiểm tra trước chính sách theo [hướng dẫn triển khai mới](pre-policy-scale.md). Chương trình kiểm tra dự toán trước khi tạo ứng dụng và sức chứa theo vị trí sau khi triển khai. Trước chính sách, yêu cầu kết nối được cho cả 148 quan hệ dự kiến cho phép lẫn 68 quan hệ sẽ bị từ chối. Nếu không đạt, lưu lỗi và dừng.
3. Sau khi kiểm tra thành công, áp dụng control-policies.json và baseline.json từ paired-plan/inputs/train-ticket vào đúng không gian tên. Kiểm tra ba lượt nền trước mỗi đợt và toàn ma trận sau khi hoàn nguyên mỗi ca. Không thay đổi cấu hình giữa hai nhánh.
4. Lệnh dưới đây minh họa từng giai đoạn. Dừng khi gặp lỗi. Hoàn thành bước áp chính sách giữa hai khối lệnh. Các lệnh không tạo hạ tầng, không tự thu hồi ứng dụng.

```powershell
python -m scripts.pre_policy_scale train-ticket open-run --context $LabContext --kubeconfig $LabConfig --deploy-fresh
```

```powershell
python -m scripts.run_s2_block train-ticket ticket-r1 --context $LabContext --kubeconfig $LabConfig --round 1 --offset 0 --count 3 --execute-isolated-lab
python -m scripts.run_s2_block train-ticket ticket-r2 --context $LabContext --kubeconfig $LabConfig --round 2 --offset 0 --count 3 --execute-isolated-lab
python -m scripts.summarize_s2 train-ticket ticket-summary.json ticket-r1 ticket-r2
```

Chỉ kết luận đủ lịch khi scheduleComplete là true. Kiểm tra referenceDrift, selectedDrift, omittedDrift và disagreementOnTested từng cặp. Đối chiếu riêng với nhãn dự kiến, giữ kết quả khác dự kiến và các lần chạy lỗi. Không gộp với 180 cặp S1 hoặc lịch S2 của hai ứng dụng khác. Sao lưu thư mục triển khai, các đợt đo, mã phiên bản và kết quả tổng hợp trước khi thu hồi lab.
