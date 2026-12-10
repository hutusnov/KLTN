# Báo cáo thực hiện slot-1: lập luận và kết quả

Đã điền đủ 18 ca của TeaStore và Online Boutique, gồm 432 lượt xét quan hệ. Đây là **bản nháp rà soát có hỗ trợ, đã biết nhãn ứng viên**, không phải bản rà soát mù hoặc biên bản đã được Tú ký xác nhận. Hai phiếu gốc được giữ nguyên; bản đã điền ở [teastore.json](teastore.json) và [online-boutique.json](online-boutique.json). Kết quả máy đọc ở [summary.json](summary.json).

## Các bước đã thực hiện

1. Kiểm tra mã băm toàn bộ gói đầu vào và mã băm manifest gắn với phiếu. Mục đích là bảo đảm đang đọc đúng phiên bản đã gửi cho người rà soát.
2. Đọc TAM, namespace, nhãn trong mẫu Deployment, policy nền và policy đối chứng. Không sử dụng OAM hoặc kết quả detector làm đầu vào gán nhãn.
3. Kiểm tra cấu hình nền trên toàn bộ 21 quan hệ TeaStore và 27 quan hệ Online Boutique. Kết quả mô hình tham chiếu phù hợp TAM ở cả hai ứng dụng. Đây là kiểm tra cấu hình, không chứng minh Pod đã sẵn sàng hay listener thực sự hoạt động.
4. Với từng `case-xx/after.json`, thay tập policy ứng dụng bằng trạng thái sau, giữ policy đối chứng. Dựng một Pod đại diện từ mỗi mẫu Deployment để xét ngữ nghĩa policy; đây không phải Pod quan sát trên cụm.
5. Xét trạng thái cho phép/từ chối từ cấu hình rồi đối chiếu TAM: cùng giá trị là khớp; TAM allow nhưng cấu hình deny là thiếu quyền; TAM deny nhưng cấu hình allow là thừa quyền. Lưu mỗi quan hệ trong `relationChecks` kèm nguồn, đích, cổng, ý định và kết quả suy ra.
6. Đối chiếu kết quả với nhãn ứng viên sau phép tính. Cả 18 ca khớp nhãn ứng viên. Cùng mô hình đã dùng khi chuẩn bị bộ ca nên sự đồng thuận này không phải xác nhận độc lập.
7. Giữ `reviewer=null`, `reviewedAt=null`, `decision=pending`, `evaluationEligible=false`. Không ghi thay tên người thực hiện hoặc thời gian ký của Tú. Trường `independentLabels` giữ tên từ mẫu nhưng nội dung được đánh dấu rõ không độc lập.

## Các quan hệ cần chú ý

| Ứng dụng | Quan hệ được phép ở nền | Quan hệ bị từ chối ở nền |
|---|---|---|
| TeaStore | r010: webui → auth, TCP/8080 | r015: outsider → auth, TCP/8080 |
| Online Boutique | r008: frontend → adservice, TCP/9555 | r017: outsider → adservice, TCP/9555 |

Các tên ngắn trên tương ứng tên đầy đủ trong TAM. Hai cặp này là quan hệ tới đích bị sửa; các quan hệ khác được xét đầy đủ trong phiếu.

## Kết quả và lý do từng ca

| Ca | Biến đổi | Cách suy ra kết quả | TeaStore | Online Boutique |
|---|---|---|---|---|
| case-01 | Sai selector nguồn | Nguồn ứng dụng không khớp `nonexistent`; witness không cấp quyền cho nguồn ứng dụng | r010 thiếu quyền | r008 thiếu quyền |
| case-02 | Thêm outsider | Outsider được thêm vào peer cho cổng đang khai báo | r015 thừa quyền | r017 thừa quyền |
| case-03 | Lặp peer | Thêm cùng điều kiện nguồn không mở thêm quyền trên TAM | 21 khớp | 27 khớp |
| case-04 | Sai cổng | Rule cấp cổng mới, không cấp cổng TCP cũ trong TAM | r010 thiếu quyền | r008 thiếu quyền |
| case-05 | Sai giao thức | Rule chuyển UDP nên không cấp cho kết nối TCP đang xét | r010 thiếu quyền | r008 thiếu quyền |
| case-06 | Mất rule | Đích vẫn bị cô lập ingress nhưng không còn grant ứng dụng | r010 thiếu quyền | r008 thiếu quyền |
| case-07 | Thêm rule mở | Rule rỗng cho phép cả outsider vào cổng khai báo | r015 thừa quyền | r017 thừa quyền |
| case-08 | Sai selector đích | App policy không chọn đích, nhưng witness vẫn chọn và cô lập đích | r010 thiếu quyền | r008 thiếu quyền |
| case-09 | Xóa app policy | Witness còn hiệu lực, chỉ cấp cho witness, không cấp nguồn ứng dụng | r010 thiếu quyền | r008 thiếu quyền |

Mỗi ca có sai lệch trong bảng còn 20 quan hệ khớp ở TeaStore hoặc 26 ở Online Boutique. Tổng trên 18 ca: **416 khớp, 12 thiếu quyền, 4 thừa quyền**. Đây là số lượt quan hệ của các ca, không phải 432 kết nối khác nhau; cùng quan hệ được xét lại qua nhiều biến đổi. Không dùng các con số này làm Precision/Recall/F1 hoặc tỷ lệ phát hiện runtime.

Hai điểm dễ nhầm: `after.json` thay baseline ứng dụng, không cộng thêm baseline cũ; xóa app policy không đồng nghĩa bỏ toàn bộ sự cô lập vì còn policy witness. Ca đổi giao thức chỉ xét mất quyền TCP, chưa kiểm thử UDP.

## Cách tái lập

Từ gốc repository, dùng môi trường Python của dự án, đặt `PYTHONPATH=src`:

```powershell
python scripts/complete_assisted_slot1.py --packet results/extended-v2-review-20261210-01 --output review-responses/slot-1-assisted-new
python -m unittest discover -s tests -p test_assisted_slot1.py -v
```

Đầu ra phải là thư mục chưa tồn tại. Script không gọi AWS, Kubernetes hoặc mô hình ngôn ngữ. Nó đọc snapshot bằng mô hình ngữ nghĩa sẵn có và xuất bản điền có khai báo giới hạn. Các đoạn lập luận tiếng Việt được viết theo từng loại biến đổi.

## Tú cần làm gì tiếp?

Đọc bảng trên cùng cấu hình gốc, kiểm tra từng lập luận và ghi lại điểm đồng ý/chưa rõ. Không chỉ đổi `reviewer` thành tên mình rồi coi là đã rà soát độc lập. Nếu muốn ghi nhận công việc thực tế, lưu một bản xác nhận riêng có tên, thời gian, phạm vi tự kiểm tra và khai báo đã đọc lời giải. Việt nên lưu slot-2 trước khi đọc bản này. Sau đó mới đối chiếu và xử lý bất đồng.

Chưa có người xác nhận độc lập, chưa API dry-run và chưa chạy runtime cho toàn cohort mới. Duyệt nhãn và đủ điều kiện thực nghiệm là hai việc riêng. Tài liệu này hoàn thành phần hỗ trợ điền slot-1, không hoàn thành điều kiện nghiệm thu bộ nhãn của nghiên cứu.

## Nguồn đối chiếu

- [Hướng dẫn đọc một ca và trích dẫn đặc tả Kubernetes](../../docs/huong-dan-ra-soat-mot-ca.md).
- [Quy trình rà soát nhãn](../../docs/sprint-3/review-protocol.md).
- [Gói đầu vào bất biến](../../results/extended-v2-review-20261210-01/README.md).
