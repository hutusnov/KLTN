# RQ3 – Kiểm tra lại các phản hồi mô hình đã lưu

Bảy đợt phát triển ngày 19–20/11/2026 sử dụng hai ca lặp lại. Ca `blocked` thiếu quyền của frontend tới API. Ca `open` thừa quyền của outsider tới API. Trong cả hai ca, nguồn control phải tiếp tục tới được API. Mỗi đợt có một phản hồi cho từng ca. Mô hình, lời nhắc, giới hạn đầu ra và kích thước ngữ cảnh có thay đổi. Đây là dữ liệu phát triển, không phải mẫu đánh giá độc lập.

| Tiêu chí | Số lượt | Ý nghĩa |
|---|---:|---|
| Phản hồi gốc đọc được dưới dạng JSON | 14 | Khớp yêu cầu, phản hồi và biên bản từng đợt |
| Đã xuất tệp YAML tại thời điểm thử | 8 | Mở lại tệp và đối chiếu với chính sách trong phản hồi gốc |
| Không đạt yêu cầu đầu vào hiện tại | 5 | Bốn lời giải thích quá 600 ký tự và một quy tắc ngoài phạm vi hỗ trợ |
| Qua kiểm tra cấu trúc nhưng bị loại | 4 | Làm mất quyền hợp lệ theo khai báo |
| Qua sàng lọc hiện tại | 5 | Một lượt thiếu quyền, bốn lượt thừa quyền. Cả năm tạo cùng một chính sách |
| Có liên kết trực tiếp đến lượt kiểm chứng trên cụm | 2 | Cả hai thuộc đợt 19/11 số 06, Qwen3 4B |

Chỉ ba hàng có số lượt 5, 4 và 5 là ba nhóm loại trừ nhau khi xét lại 14 phản hồi. Các hàng khác mô tả bằng chứng tại thời điểm thử hoặc bước kiểm chứng khác. Không tính tỷ lệ sửa lỗi đầu cuối từ 2/14. Việc có cùng nội dung chính sách không đủ để gán kết quả kiểm chứng của một lượt cho những lượt khác.

Khi áp dụng tiêu chí hiện tại cho tám tệp YAML đã xuất, hai lượt đầu làm mất quyền cần giữ và một lượt có giải thích quá dài. Ngược lại, một phản hồi bị loại vì độ dài chưa cho biết bản thân chính sách đúng hay sai. Với năm lượt còn lại, mô hình phân tích chính sách dự đoán ba quan hệ đều khớp. Đối chiếu theo quy tắc trên cùng TAM và OAM tái tạo được các đề xuất đã lưu ở cả bảy đợt. Xem riêng [bằng chứng kiểm chứng Kubernetes](rq3-history.md).

## Ảnh hưởng của giới hạn độ dài lời giải thích

Để phân biệt lỗi trình bày với lỗi chính sách, nhóm giữ nguyên chính sách của bốn phản hồi có lời giải thích dài hơn 600 ký tự và thay riêng lời giải thích bằng một chuỗi ngắn trong bộ nhớ. Phép kiểm tra ngoại tuyến này giữ nguyên kết quả loại của cả bốn phản hồi. Trường `replay.lengthDiagnostic` ghi kết quả riêng.

| Đợt ngày 19/11 | Ca | Số ký tự gốc | Kết quả phân tích chính sách |
|---|---|---:|---|
| 03 | blocked | 714 | Mất quyền của control, mở thêm quyền cho outsider |
| 03 | open | 642 | Cả ba quan hệ khớp theo mô hình |
| 04 | blocked | 861 | Cùng nội dung chính sách và hai sai lệch như đợt 03 |
| 05 | blocked | 6.420 | Không đạt yêu cầu về loại tài nguyên và phiên bản API của NetworkPolicy |

Chỉ một trong bốn phản hồi có chính sách vượt qua bước sàng lọc riêng. Hai lượt blocked ở đợt 03 và 04 cho thấy nếu chỉ xem kết nối của frontend đã được khôi phục hay chưa, người kiểm tra có thể bỏ qua hai sai lệch mới. Cần đối chiếu cả các quyền phải giữ và các quyền phải từ chối trong TAM. Phép phân tích này không gửi chính sách tới Kubernetes và không bổ sung lượt xác minh trên cụm.

## Tái lập

[Chương trình](../../scripts/audit_local_pilot.py) dùng OAM trước sửa đã lưu, đối chiếu hàm băm, kiểm tra các chính sách cùng tồn tại và nhãn Pod khi phân tích. Các bản sao của một nguồn hoặc đích phải có nhãn thống nhất. Bản ghi liên kết với kiểm chứng trên cụm phải trùng cả yêu cầu suy luận, phản hồi gốc và nhật ký tạo đề xuất, sau đó khớp nội dung bản vá. [Kết quả từng lượt](rq3-pilot.json) không chứa khóa hoặc nội dung lời nhắc.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.audit_local_pilot ../reconcile-main/results ../../KLTN/results/remediation-runtime-20261117-44039653230/aws-lab-44039653230-1/evidence/runtime/remediation ../../aws-lab-44660099443-1/evidence/runtime/remediation rq3-pilot-local.json
Compare-Object (Get-Content docs/experiments/rq3-pilot.json) (Get-Content rq3-pilot-local.json) -SyncWindow 0
```
