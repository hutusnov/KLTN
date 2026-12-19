# RQ2 – S2 thực sự kiểm tra những quan hệ nào?

Trong năm vòng đo nhỏ, mỗi ca đều chọn lại cùng hai quan hệ qua các vòng. Cả 18 ca chỉ tác động đến hai dịch vụ đích. Hợp các tập được chọn trong mỗi vòng gồm **4 trong 48 quan hệ**. Kết quả phát hiện đúng chiều 16/16 lượt sai lệch mỗi vòng vì thế chỉ phản ánh phạm vi thay đổi đã thử.

| Ứng dụng và mã | Nguồn → đích | TCP | Kỳ vọng | Lượt được chọn mỗi vòng | Lượt sai lệch theo toàn ma trận |
|---|---|---:|---|---:|---:|
| TeaStore r010 | teastore-webui → teastore-auth | 8080 | Cho phép | 9 | 6 |
| TeaStore r015 | npg-outsider → teastore-auth | 8080 | Từ chối | 9 | 2 |
| Online Boutique r008 | frontend → adservice | 9555 | Cho phép | 9 | 6 |
| Online Boutique r017 | npg-outsider → adservice | 9555 | Từ chối | 9 | 2 |

## Ba cách đếm

- **Theo ca**, mỗi vòng có 18 × 48 = 864 tổ hợp ca và quan hệ. S2 đo 36 tổ hợp (4,17%), gồm 16 sai lệch và 20 khớp. 828 tổ hợp còn lại chưa được S2 thử. Chỉ toàn ma trận cung cấp kết quả quan sát cho chúng.
- **Theo quan hệ riêng biệt**, 4/48 quan hệ (8,33%) được S2 đo ít nhất một lần mỗi vòng. Còn 44 quan hệ chưa được S2 chọn trong năm vòng. Khi kiểm tra nền, hoàn nguyên và chạy toàn ma trận, phạm vi đo khác với S2.
- **Theo lần kết nối**, S2 thực hiện 72 lần thử chính so với 1.494 của toàn ma trận mỗi vòng. Tỷ lệ giảm 95,18% tính theo số lần thử giữa các Pod. Một quan hệ có thể tạo nhiều lần thử khi có nhiều bản sao.

Trong 90 cặp đo (18 ca × 5 vòng), toàn ma trận ghi nhận 80 lượt sai lệch (60 thiếu quyền, 20 thừa quyền). Đây là 16 ca có lỗi được đo lặp năm lần, bên cạnh hai ca đối chứng mỗi vòng. S2 đo 180 trong 4.320 lượt quan hệ và phát hiện đúng chiều cả 80 lượt sai lệch theo toàn ma trận. 4.140 lượt còn lại không có quan sát từ S2. Không thể suy ra S2 sẽ phát hiện lỗi ở 44 quan hệ chưa từng được chọn.

Lặp lại cùng 18 ca giúp quan sát độ ổn định theo lần chạy. Để kiểm tra khả năng áp dụng ngoài hai dịch vụ này, cần thay đổi đích, nguồn và phạm vi chính sách. Không dùng kết quả mô phỏng để thay cho lần đo trên cụm. Giữ riêng các vòng khi phân tích thời gian và tách khỏi bộ 180 cặp S1.

## Tái lập

Chạy từ thư mục gốc sau khi cài dự án. Các đối số sau tên tệp đầu ra là thư mục đã giải nén chứa block.json. Lệnh đầu tái lập ba vòng đầu, gồm cả hai phần vòng 3. Lệnh cuối tạo thư mục mới cho hai vòng còn lại. Chỉ lấy các cặp đã xác minh có trong bảng công bố. Lượt gián đoạn được mô tả ở [vòng 3](s2-small-r23/README.md).

```powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.coverage_s2_small coverage-local.json ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-coverage.json coverage-local.json
python -m scripts.publish_s2_r45 ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out audit-r45
```

Đối chiếu coverage và comparisons trong [vòng 4](s2-small-r45/summary-r4.json) và [vòng 5](s2-small-r45/summary-r5.json) với rounds["1"] trong s2-coverage.json và s2-labels.json tương ứng. Cả hai trường đều trùng với vòng 1. Thời gian chạy được phân tích riêng.

[Chi tiết theo ca và vòng](s2-coverage.json) · [Chương trình kiểm tra](../../scripts/coverage_s2_small.py) · [Vòng 1](s2-small-r1/README.md)

## Hai chiến lược có cùng bỏ sót sai lệch dự kiến không?

Nhóm đối chiếu lại [từng ca của ba vòng đầu](s2-labels.json) và hai vòng cuối nêu trên với nhãn sơ bộ của [TeaStore](../../benchmarks/extended-candidates-v2/teastore/cases.json) và [Online Boutique](../../benchmarks/extended-candidates-v2/online-boutique/cases.json). Các tệp nhãn hiện tại trùng phiên bản 6029999e dùng khi đo. Với ứng dụng không thay đổi, nhóm kỳ vọng các quan hệ giữ nguyên quyền do hai ứng dụng dùng không gian tên riêng và bộ ca chỉ sửa chính sách nội bộ. Đây là giả định của bộ ca.

| Chiến lược | Thiếu quyền đúng | Thừa quyền đúng | Khớp đã đo | Chưa thử | Báo sai | Bỏ sót | Sai chiều |
|---|---:|---:|---:|---:|---:|---:|---:|
| Toàn ma trận | 12 | 4 | 848 | 0 | 0 | 0 | 0 |
| S2 | 12 | 4 | 20 | 828 | 0 | 0 | 0 |

Bảng trình bày một vòng vì cả năm vòng cho cùng kết quả ở từng ca. Không phát hiện sai lệch dự kiến nào mà cả hai cùng bỏ sót. Một quan hệ chưa thử nhưng có sai lệch dự kiến vẫn được tính là bỏ sót. Nếu cảnh báo sai chiều, chương trình ghi riêng vào wrongDirection. Không dùng số liệu này để khẳng định độ chính xác trên nhãn đã rà soát độc lập.

Để tái lập, thêm `--labels` sau `scripts.coverage_s2_small` trong lệnh trên, chọn tên đầu ra mới và so với `s2-labels.json`. Kiểm tra phiên bản bộ ca bằng `git diff 6029999e HEAD -- benchmarks/extended-candidates-v2`. Tệp kết quả lưu mã băm nhãn tại lúc đối chiếu, không bổ sung dữ liệu vào phiên đo cũ.

## Phát hiện sai lệch và kết luận đạt

Trong 108 cặp đo EC2, mỗi chiến lược xuất một báo cáo cho mỗi ứng dụng. Đối chiếu 432 báo cáo cho thấy S2 phát hiện đúng chiều cả 96 lượt sai lệch toàn ma trận quan sát được. Tuy nhiên, **cả 12 lượt đối chứng đều chưa đủ bằng chứng để kết luận đạt bằng S2**. Đây là hai ca đối chứng lặp lại qua sáu vòng đo ở hai quy mô.

| Quy mô | Cặp | Ứng dụng có thay đổi, cả hai báo sai lệch | Ứng dụng có thay đổi, toàn ma trận đạt nhưng S2 chưa kết luận | Ứng dụng còn lại, S2 không thăm dò |
|---|---:|---:|---:|---:|
| Nhỏ, 5 vòng | 90 | 80 | 10 | 90 |
| Vừa, 1 vòng | 18 | 16 | 2 | 18 |

Cột cuối mô tả ứng dụng thứ hai trong cùng cặp. Với ứng dụng có thay đổi, S2 quan sát 216/2.592 lượt quan hệ. Với ứng dụng còn lại, S2 quan sát 0/2.592. Tổng cộng S2 kiểm tra 216/5.184 lượt quan hệ (4,17%). Con số này đếm mỗi quan hệ một lần trong mỗi cặp, khác với số lần thử kết nối giữa các Pod và số quan hệ phân biệt trong TAM.

Một sai lệch đã xác nhận đủ để báo lỗi (mã 1). Khi các quan hệ đã thử đều khớp nhưng còn quan hệ chưa thử, báo cáo trả mã 3. Ứng dụng chưa được thăm dò cũng nhận mã 3. Vì vậy, nếu quy trình tích hợp yêu cầu mã 0 cho cả hai ứng dụng, các lượt đối chứng cần kiểm tra bổ sung. Mức giảm thời gian đã đo cho S2 chưa bao gồm bước đó. Chưa thể dùng mức giảm này để dự báo thời gian có kết luận cuối cùng của quy trình tích hợp.

### Tái lập

Chạy từ gốc kho mã với các thư mục kết quả đã giải nén, theo thứ tự các đợt nhỏ rồi vừa. Đối chiếu với [kết quả tổng hợp](s2-decisions.json).

```sh
python -m scripts.s2_decisions ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out --medium ../med18-combined/out ../verify-m06-1812/out ../verify-m10-1812/out ../verify-m14-1812/out
```

Chỉ xét cặp có `verified.json`. Kiểm tra đủ 18 chỉ số và 18 mã ca mỗi vòng, cùng TAM và cùng mã quan hệ giữa hai chiến lược. Kết quả đo lại thay thế lần bị ngắt. Phép đối chiếu dùng toàn ma trận làm tham chiếu cho RQ2, không xác nhận nhãn chuẩn của RQ1.
