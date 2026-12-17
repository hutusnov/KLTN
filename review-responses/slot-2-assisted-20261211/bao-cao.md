# Slot-2 — Các bước thực hiện và kết quả

Đã điền phần slot-2 cho TeaStore và Online Boutique theo yêu cầu của nhóm. Đây là **bản có hỗ trợ, đã biết nhãn**, dùng cùng mô hình tham chiếu với slot-1. Không phải bản do Việt tự rà soát hoặc ký xác nhận, không tính thành người rà soát độc lập thứ hai.

Phiếu đã điền: [TeaStore](teastore.json), [Online Boutique](online-boutique.json). Tổng hợp máy đọc: [summary.json](summary.json).

## Các bước đã thực hiện

1. Đối chiếu mã băm gói đầu vào và manifest của phiếu slot-2; giữ nguyên phiếu trống gốc.
2. Kiểm tra toàn bộ TAM nền: 21 quan hệ TeaStore, 27 quan hệ Online Boutique. Mô hình tham chiếu cho kết quả phù hợp ý định trong cấu hình nền.
3. Đọc từng cấu hình sau biến đổi, giữ nguyên policy đối chứng. Xét quyền từ mẫu Pod/namespace/label/cổng; không đọc kết quả detector để gán nhãn.
4. So sánh quyền suy từ cấu hình với TAM, điền nhãn và lập luận từng ca. Mỗi quan hệ có bản ghi nguồn, đích, cổng, giao thức, ý định, quyền suy ra và phân loại trong `relationChecks`.
5. Đối chiếu nhãn ứng viên: 18/18 ca nhất quán. Giữ tên người rà soát và thời gian ký là null, trạng thái pending và chưa đủ điều kiện đánh giá chính.

## Kết quả

| Ca | Biến đổi | TeaStore | Online Boutique |
|---|---|---|---|
| case-01 | Sai selector nguồn | r010 thiếu quyền | r008 thiếu quyền |
| case-02 | Thêm outsider | r015 thừa quyền | r017 thừa quyền |
| case-03 | Lặp peer | 21 quan hệ khớp | 27 quan hệ khớp |
| case-04 | Sai cổng | r010 thiếu quyền | r008 thiếu quyền |
| case-05 | Đổi grant TCP sang UDP | r010 thiếu quyền | r008 thiếu quyền |
| case-06 | Mất rule | r010 thiếu quyền | r008 thiếu quyền |
| case-07 | Thêm rule ingress mở | r015 thừa quyền | r017 thừa quyền |
| case-08 | Sai selector đích | r010 thiếu quyền | r008 thiếu quyền |
| case-09 | Xóa app policy | r010 thiếu quyền | r008 thiếu quyền |

Mỗi ca có sai lệch còn 20 quan hệ khớp ở TeaStore hoặc 26 ở Online Boutique. Tổng cộng **432 lượt xét quan hệ: 416 khớp, 12 thiếu quyền, 4 thừa quyền**. Không cộng slot-1 và slot-2 thành 864 quan sát thực nghiệm: đây là cùng dữ liệu và cùng phương pháp tính lại.

TeaStore: r010 là webui → auth TCP/8080; r015 là outsider → auth TCP/8080. Online Boutique: r008 là frontend → adservice TCP/9555; r017 là outsider → adservice TCP/9555.

Lập luận quan trọng: policy witness vẫn chọn Pod đích và chỉ cấp quyền cho witness. Do đó xóa app policy hoặc làm selector đích không khớp không mở toàn bộ ingress; nguồn ứng dụng mất quyền. Rule mở ở case-07 mới cấp thêm quyền cho outsider. Xem [báo cáo slot-1](../slot-1-assisted-20261210/bao-cao.md) và trường `reasoning` trong từng phiếu để đọc giải thích đầy đủ.

## Lệnh tái lập và kiểm tra

Đặt `PYTHONPATH=src`, dùng Python của dự án và thư mục đầu ra mới:

```powershell
python scripts/complete_assisted_slot1.py --packet results/extended-v2-review-20261210-01 --output review-responses/slot-2-assisted-new --slot slot-2
python -m unittest discover -s tests -p test_assisted_slot1.py -v
```

Hai kiểm thử đạt: bản điền đủ quan hệ nhưng không tự phê duyệt; slot-2 được ghi đúng, không ký thay người dùng và từ chối tên slot không hợp lệ. Không ghi đè slot-1, không gọi AWS hoặc Kubernetes.

## Giới hạn và việc còn lại

Đã hoàn thành hỗ trợ điền phiếu, chưa hoàn thành rà soát độc lập theo quy trình nghiên cứu. Việt có thể đọc, kiểm tra và lưu nhận xét thực tế vào bản riêng; phải khai báo đã xem lời giải. Không chỉ đổi tên người rà soát rồi coi như đánh giá mù. Chưa có API dry-run hoặc kết quả runtime cho toàn cohort mới; các con số trên không phải độ chính xác phát hiện lỗi.
