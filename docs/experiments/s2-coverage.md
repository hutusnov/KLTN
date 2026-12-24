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

## Ước tính chi phí khi cần kết luận đạt

Xét quy trình giả định chạy S2 trước trên cả hai ứng dụng. Khi có sai lệch đã xác nhận, quy trình từ chối thay đổi. Nếu cả hai báo cáo trả mã 3 do chưa kiểm tra hết, quy trình chạy toàn ma trận trên cả hai ứng dụng. Cách này phục vụ quyết định đạt hay không đạt. Khi cần liệt kê mọi sai lệch, dừng ở sai lệch đầu tiên có thể thiếu thông tin.

Mỗi vòng có 16 lượt báo lỗi và 2 lượt cần chạy lại. Gọi F là tổng thời gian toàn ma trận, S là tổng thời gian S2 và R là thời gian toàn ma trận của riêng hai lượt chưa kết luận. H gồm kiểm tra cơ sở và khôi phục, tính một lần cho mỗi phương án. Mức giảm ước tính bằng (F − S − R)/(F + H). Khi chỉ tính thời gian hai chiến lược, bỏ H khỏi mẫu số.

| Quy mô và vòng | R (giây) | Giảm khi bỏ H | Giảm khi tính H | Tỷ lệ báo lỗi hòa vốn |
|---|---:|---:|---:|---:|
| Nhỏ 1 | 377,20 | 68,91% | 31,83% | 19,41% |
| Nhỏ 2 | 383,06 | 68,78% | 31,72% | 19,45% |
| Nhỏ 3 | 387,43 | 68,78% | 29,59% | 19,53% |
| Nhỏ 4 | 382,06 | 68,85% | 31,50% | 19,39% |
| Nhỏ 5 | 387,23 | 68,53% | 31,70% | 19,68% |
| Vừa 1 | 1.733,03 | 76,76% | 28,96% | 10,91% |

Trước khi ước tính chi phí chạy lại, `scripts.s2_retry_cost` tính lại thời gian từ 10 đợt đo gốc và đối chiếu từng dòng với `s2-shared-costs.csv` theo thứ tự đợt. Cả 30 lượt kiểm tra ban đầu (3 lượt mỗi đợt) và 108 lượt khôi phục đều được kiểm tra riêng. Chương trình dừng nếu bảng thiếu dòng, thừa dòng hoặc sai thành phần thời gian, kể cả khi tổng không đổi. Mức giảm trong bảng là ước tính từ các lần chạy ghép cặp. Nhóm chưa đo trực tiếp toàn bộ quy trình tự động chạy lại trên 108 cặp này.

Nếu S2 phát hiện lỗi thì tiết kiệm trung bình A giây so với toàn ma trận. Nếu cần chạy lại thì tốn thêm trung bình B giây, bằng thời gian S2 ở các lượt đó. Khi giữ cố định hai mức trung bình này, tỷ lệ lượt S2 báo lỗi để hòa vốn là B/(A+B). Ví dụ, ở quy mô vừa A = 771,317 giây và B = 94,472 giây. Nếu chỉ 5% lượt báo lỗi và 95% phải chạy lại, quy trình ước tính chậm hơn khoảng 51 giây mỗi lượt.

Đây là phép tính hồi cứu từ thời gian từng nhánh, chưa đo quy trình chuyển tiếp tự động. Trong 12 lượt đối chứng, 6 lượt chạy S2 trước, 6 lượt chạy toàn ma trận trước. Mô hình bỏ qua chi phí chuyển tiếp và giả định thời gian chạy lại bằng thời gian toàn ma trận trong cùng cặp. Mỗi vòng chỉ có hai ca đối chứng, cùng nhóm ca được lặp lại. Không dùng ngưỡng này làm quy tắc triển khai chung. Tỷ lệ 16/18 do thiết kế thí nghiệm quyết định, không đại diện cho tần suất lỗi ở doanh nghiệp.

Để tái lập [bảng kết quả](s2-retry-cost.json), thay `scripts.s2_decisions` bằng `scripts.s2_retry_cost` trong lệnh ở trên. Chương trình kiểm tra lại quyết định, thứ tự và tổng thời gian từng vòng với [bảng chi phí](s2-shared-costs.csv).

[Thử nghiệm riêng trên kind](rq2-synthetic.md#đo-trực-tiếp-khi-s2-kiểm-tra-một-phần-và-chưa-thấy-lỗi) đã đo trực tiếp trường hợp S2 trả mã 3 và toàn ma trận trả mã 0. Dữ liệu này không tham gia phép tính EC2.

### Ảnh hưởng của ứng dụng có chính sách thay đổi

Khi phải xác nhận bằng toàn ma trận, thời gian chạy S2 trước đó trở thành phần chi phí tăng thêm. Phân nhóm theo ứng dụng có chính sách thay đổi, mỗi vòng có tám ca phát hiện sai lệch và một ca đối chứng `equivalent-peer` cho mỗi ứng dụng. Thời gian đo bao gồm cả nhánh kiểm tra trên cụm dùng chung.

| Quy mô | Ứng dụng thay đổi | Thời gian tăng thêm ở ca đối chứng (giây) | Tỷ lệ S2 báo lỗi để hòa vốn |
|---|---|---:|---:|
| Nhỏ, 5 vòng | TeaStore | 41,82–42,97 | 21,82–22,39% |
| Nhỏ, 5 vòng | Online Boutique | 31,81–32,79 | 16,73–16,97% |
| Vừa, vòng 1 | TeaStore | 141,03 | 16,30% |
| Vừa, vòng 1 | Online Boutique | 47,92 | 5,53% |

Ví dụ, nếu S2 báo lỗi ở 20% lượt và phải kiểm tra lại 80% còn lại, mô hình quy mô nhỏ dự báo tiết kiệm thời gian cho Online Boutique nhưng tăng thời gian cho TeaStore trong cả năm vòng. Mức gộp 19,39–19,68% che khuất khác biệt này. Các khoảng trong bảng là cực trị giữa các vòng. Ở quy mô vừa, S2 chạy trước ở ca đối chứng TeaStore và chạy sau ở Online Boutique. Một vòng chưa tách được ảnh hưởng của thứ tự chạy và ứng dụng. Cả hai quy mô chỉ có một loại thay đổi tương đương nên chưa thể suy rộng cho mọi thay đổi hợp lệ.

Để tái lập [số liệu từng vòng](s2-retry-targets.json), dùng lệnh trên với `python -m scripts.s2_retry_cost --targets` và giữ nguyên danh sách thư mục. Trường `selectedFirst` trong từng nhóm bằng 1 khi S2 chạy trước ở ca đối chứng.

### Đối chiếu đầu vào với chính sách thực tế

Khi chiến lược nhận biết thay đổi bỏ qua một phần TAM và đã ghi được chính sách trên cụm, lệnh probe so sánh các NetworkPolicy trong không gian tên của TAM với tệp sau thay đổi. Trường policyScope trong evidence.json ghi chính sách chỉ có ở cụm, chỉ có trong tệp hoặc khác đặc tả. Khi có khác biệt, report.md đề nghị kiểm tra lại đầu vào và đo toàn ma trận. So sánh bỏ qua thứ tự quy tắc, quy ước TCP mặc định và một số trường rỗng. Khác biệt về cách viết vẫn có thể tạo cảnh báo dù quyền tương đương.

Khi phát lại [lượt 50493697089](https://github.com/hutusnov/KLTN/actions/runs/50493697089) ở hai bố trí không gian tên, cả hai hồ sơ chỉ khai báo chiều vào đều thiếu chính sách chiều ra. Cả hai hồ sơ chỉ khai báo chiều ra đều khác đặc tả của chính sách chiều vào. Hai hồ sơ đầy đủ không có cảnh báo. Lúc đo, mỗi hồ sơ thiếu thông tin chỉ phát hiện 3/5 sai lệch. Cảnh báo bổ sung sau phép đo không làm thay đổi kết quả này, mã thoát hoặc số lần thử.

Trong 90 cặp nhỏ và 18 cặp vừa trên EC2, cả 108 bản ghi chính sách của ứng dụng được đo đều khớp. 108 lượt ở ứng dụng còn lại không chạy nên chưa thể đối chiếu. Kiểm tra này không xác nhận tính đầy đủ của cấu hình trước thay đổi, nhãn thực tế hay yêu cầu nghiệp vụ. Khi kế hoạch rỗng, kiểm tra nhãn bằng `--check-empty-scope` vẫn là bước riêng.

Để tái lập, thay `python -m scripts.s2_decisions` trong lệnh ở trên bằng `python -m scripts.replay_policy_scope ./archives`. Thư mục archives chứa hai gói NetPolGuard-RQ2-retry-{single,split}-50493697089-1.zip.

Nếu cấu trúc đầu vào không cho phép đối chiếu, ví dụ `ingress: null`, tên chính sách nằm trong `policyScope.uncompared` và báo cáo ghi “Unable to compare”. Không tính chính sách này vào nhóm khác đặc tả hay nhóm chỉ có ở một phía. Đây là cảnh báo về dữ liệu đầu vào. Trạng thái kết nối và mã thoát vẫn do phép đo quyết định. Kiểm thử hồi quy dùng bộ thăm dò giả lập dừng với mã 3 để kiểm tra việc lưu TAM, OAM, kế hoạch, bằng chứng và báo cáo ngay cả khi chưa có mẫu.

### Đọc cảnh báo khi tích hợp CI

Khi phát hiện chênh lệch hoặc không thể đối chiếu một chính sách, CLI ghi `policyScopeWarning` vào `report.json` của lượt đo chọn lọc. Với `--confirm-partial`, trường `selectedPolicyScopeWarning` trong `decision.json` và đầu ra chuẩn giữ lại cảnh báo này, kể cả khi lượt toàn ma trận sau đó khớp TAM. Mã 0 khi đó cho biết kết nối quan sát được khớp kỳ vọng. Người duyệt vẫn cần xác minh đúng phiên bản chính sách đã triển khai. Thiếu trường cảnh báo có thể do không có bản chụp. Kiểm tra `policyScope` trong `evidence.json` trước khi kết luận đã đối chiếu.

Thay đổi định dạng được kiểm thử bằng dữ liệu mô phỏng của CLI. Phép đối chiếu lại các gói EC2 và kind chỉ đọc dữ liệu cũ, không thêm trường vào hồ sơ gốc.

### Khi tệp đầu vào chưa phản ánh thay đổi cổng

[Lần đo 50575322716](https://github.com/hutusnov/KLTN/actions/runs/50575322716) tại a097dc3c dùng hai cụm kind tạm, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi cụm có chín quan hệ TAM. Chính sách thực tế chuyển cổng cho phép từ TCP 8080 sang TCP 8081. TAM vẫn yêu cầu client được kết nối tới beta qua 8080 và bị chặn qua 8081. Hai lệnh trong cùng cụm chỉ khác tệp sau thay đổi và thư mục ghi kết quả. Mỗi cặp nguồn và đích thử một lần, thời hạn một giây. Nhóm đảo thứ tự hai lệnh giữa hai cụm.

| Bố trí | Lệnh chạy trước | Tệp thiếu thay đổi, 4 + 9 lần thử | Tệp đầy đủ, 8 lần thử |
|---|---|---:|---:|
| Chung không gian tên | Đầy đủ | 92,32 giây | 52,83 giây |
| Tách không gian tên | Thiếu thay đổi | 83,11 giây | 47,09 giây |

Khi thiếu thay đổi, cả bốn quan hệ được chọn đều khớp. S2 trả mã 3 vì còn năm quan hệ chưa đo. Tùy chọn `--confirm-partial` cho chạy lại toàn ma trận trong hạn mức còn lại. Lượt này phát hiện thiếu quyền ở 8080 và thừa quyền ở 8081. Đầu ra chuẩn và `decision.json` đều trả mã 1 và giữ đúng tên chính sách sai khác. Khi nhận đủ thay đổi, S2 phát hiện cả hai lỗi ngay ở lượt đầu, trả mã 1 và không cảnh báo sai khác giữa tệp với cụm. Sau khôi phục, mỗi cụm khớp 9/9 quan hệ.

Thời gian tính từ lúc gọi đến khi tiến trình CLI kết thúc. Số lần thử chỉ tính kết nối chính. Hai bố trí đều dùng cùng một ca, mỗi bố trí đo một lần. Không gộp vào kết quả EC2 hoặc suy ra mức tiết kiệm chung. [Dữ liệu từng lệnh](s2-warning-pair.json) ghi cấu hình và thứ tự. Trong mỗi gói, `trial/cli-command.json` và `trial/reported-command.json` lưu lệnh gốc.

Để tái lập, giải nén hai gói vào single và split. Chạy từ gốc kho với đường dẫn đầu ra mới.

```powershell
python -m scripts.audit_input_pair single/trial split/trial replay-warning.json --warnings
```

SHA-256 của hai gói đã kiểm tra với GitHub Actions

- NetPolGuard-Scope-retry-single-50575322716-1.zip `20f44a65e2505b95f5f1ffc84fbd97fc96090fa284c6c218e4e1be5c5b5ff1cb`
- NetPolGuard-Scope-retry-split-50575322716-1.zip `50a1fe4dc256332f824c093e9460d6f7450367ca23ef832b4cdfaa895d405736`

### Thời gian đối chứng khi hai ứng dụng chạy song song

[Bảng 18 ca](s2-concurrent-costs.csv) dùng lại dữ liệu [vòng 1 quy mô vừa](s2-medium-r1.md). Mỗi ca toàn ma trận có 473 phép thử chính trên hai ứng dụng. Để tái lập, dùng bốn thư mục theo đúng thứ tự của bảng phân rã thời gian và một tệp đầu ra mới.

~~~powershell
python -m scripts.s2_concurrent_costs recovered/out m06/out m10/out m14/out concurrent-new.csv
~~~

Mỗi nhóm đối chứng trước hoặc sau phép thử TCP được tính từ lúc bắt đầu phép đối chứng đầu tiên đến khi kết thúc phép cuối cùng trong nhóm. Chương trình đối chiếu kết quả với bảng phân rã đã công bố và yêu cầu chênh lệch giữa các mốc quy đổi từ đồng hồ đơn điệu sang giờ thực dưới 0,1 giây. Các cột thời gian dùng đơn vị giây.

Ở ca teastore/missing-rule, toàn ma trận mất 897,94 giây (branch). TeaStore đối chứng trong 610,69 giây (target), Online Boutique trong 204,94 giây (other). Hai khoảng chồng lên nhau 177,73 giây (simultaneous). Tính từ mốc gốc trước khi làm tròn, có ít nhất một ứng dụng đối chứng trong 637,89 giây (anyControl). Trong đó 76,74 giây trùng với phép thử chính của ứng dụng kia (controlDuringPrimary), còn 561,15 giây không trùng phép thử chính nào (controlWithoutPrimary).

S2 chỉ đo TeaStore ở ca này, mất 177,58 giây (s2Branch), gồm 71,26 giây đối chứng (s2Control). Phân tích này giữ nguyên thời gian đo của hai chiến lược. Muốn ước tính tác động của việc bỏ đối chứng cần thí nghiệm riêng.

### Nếu phần lớn thay đổi đều hợp lệ thì S2 có tiết kiệm thời gian không?

Trong [108 cặp](s2-decisions.json), S2 phát hiện 96/96 lượt có sai lệch theo toàn ma trận. 12 lượt đối chứng còn lại chưa đủ bằng chứng để kết luận đạt vì S2 bỏ qua một số quan hệ. Xét quy trình dừng khi S2 xác nhận có sai lệch và chạy lại toàn ma trận khi S2 chưa đủ bằng chứng. Nếu đa số thay đổi hợp lệ, chi phí chạy cả hai bước có thể lớn hơn chi phí đo toàn ma trận ngay từ đầu.

Bảng dưới là số giây tiết kiệm ước tính trên mỗi lượt so với chạy toàn ma trận ngay. Số âm nghĩa là chậm hơn. Mỗi cột giả định một tỷ lệ lượt S2 phát hiện sai lệch để dừng sớm. Quy mô nhỏ ghi khoảng từ giá trị thấp nhất đến cao nhất của năm vòng. Quy mô vừa mới có một vòng.

| Ứng dụng thay đổi | Quy mô | 5% | 10% | 20% |
|---|---|---:|---:|---:|
| TeaStore | Nhỏ | −33,38 đến −32,32 | −23,78 đến −22,83 | −4,595 đến −3,508 |
| Online Boutique | Nhỏ | −23,13 đến −22,30 | −13,46 đến −12,80 | 5,82 đến 6,22 |
| TeaStore | Vừa | −97,768 | −54,511 | 32,005 |
| Online Boutique | Vừa | −4,60 | 38,72 | 125,37 |

Với p là xác suất dừng sớm, lợi ích trung bình bằng p × thời gian tiết kiệm khi dừng sớm trừ (1 − p) × chi phí thăm dò S2 và chuyển tiếp khi phải đo lại. Bảng giả định chuyển tiếp tức thời. [Bảng chi tiết](s2-ci-mix.csv) thử thêm giả định chuyển tiếp mất 5 giây mỗi lần chạy lại. Ở p = 10%, lợi ích giảm thêm 4,5 giây mỗi lượt cho cả hai ứng dụng.

Dữ liệu [đầu vào](s2-retry-targets.json) gồm tám ca gây lỗi và chỉ một ca đối chứng cho từng ứng dụng mỗi vòng. Các tỷ lệ giả định không phải tần suất lỗi quan sát trong doanh nghiệp. Mô hình giữ nguyên phân bố thời gian trong từng nhóm ca và coi chi phí nền hai bên bằng nhau. Chưa xét lỗi hạ tầng hay thay đổi thành phần ca theo thời gian. Không dùng kết quả này để suy ra tỷ lệ bỏ sót hoặc mức giảm hóa đơn.

~~~powershell
python -m scripts.s2_ci_mix mix-new.csv
python -m unittest discover -s tests -p test_s2_ci_mix.py
~~~

## Chi phí xác nhận theo từng cặp

Nếu S2 phát hiện sai lệch, quy trình có thể từ chối thay đổi ngay. Nếu chưa phát hiện sai lệch nhưng còn quan hệ chưa đo, quy trình cần xác nhận toàn ma trận trước khi kết luận đạt. Bảng dùng thời gian chạy lệnh trên EC2. Cột S2 là số đo sàng lọc. Hai cột cuối là ước tính khi tính thêm xác nhận.

| Quy mô và nhóm | Cặp | Trung vị mức giảm với S2 | Trung vị mức giảm có xác nhận | Mức giảm tổng thời gian có xác nhận |
|---|---:|---:|---:|---:|
| Nhỏ, năm vòng | 90 | 80,78% | 78,78% | 68,77% |
| Có sai lệch | 80 | 80,78% | 80,78% | 79,71% |
| Đối chứng | 10 | 80,47% | −19,53% | −19,45% |
| Vừa, một vòng | 18 | 89,19% | 84,49% | 76,76% |
| Có sai lệch | 16 | 89,19% | 89,19% | 87,53% |
| Đối chứng | 2 | 89,18% | −10,82% | −10,90% |

Gọi F là thời gian toàn ma trận và S là thời gian S2 của cùng một cặp. Thời gian ước tính T bằng S khi phát hiện sai lệch, bằng S + F khi cần xác nhận. Trung vị lấy trên các giá trị 100 × (F − T) / F. Mức giảm tổng dùng 100 × (ΣF − ΣT) / ΣF. Số âm biểu thị thời gian tăng. Ví dụ nếu F bằng 80 giây và S bằng 20 giây, ca đối chứng cần 100 giây, tăng 25%.

Cả 12 ca đối chứng đều tốn thêm thời gian theo mô hình. Trong mỗi vòng, 16/18 ca được thiết kế để gây sai lệch nên mức giảm chung phụ thuộc mạnh vào cơ cấu ca. Không dùng kết quả này để dự báo trực tiếp hiệu quả của một dự án CI. Mô hình dùng lại F đã đo ở cùng cặp, kể cả khi đo F trước S. Chưa tính chi phí chuyển bước, dựng nền hay khôi phục. Quy mô vừa mới có một vòng nên chưa đủ cơ sở kết luận về tác động của tăng quy mô.

Để tái lập từ cùng các thư mục đã giải nén, đối chiếu đầu ra với [số liệu theo nhóm](s2-confirmation-pairs.json).

```powershell
python -m scripts.s2_confirmation_pairs ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out --medium ../med18-combined/out ../verify-m06-1812/out ../verify-m10-1812/out ../verify-m14-1812/out
```

## Phân bố mức giảm thời gian theo ca

So sánh thời gian chạy lệnh S2 và toàn ma trận trong cùng một cặp. Mỗi lệnh xử lý phạm vi của cả bộ thử. Cột ứng dụng cho biết nơi chính sách thay đổi. Hai cột trung vị được tính riêng từ chênh lệch số giây và phần trăm giảm của từng cặp. Chưa cộng thời gian xác nhận, triển khai hoặc khôi phục.

| Quy mô | Ứng dụng thay đổi | Cặp | Trung vị tiết kiệm (giây) | Trung vị giảm (%) | Tứ phân vị 1–3 (%) | Khoảng lấy mẫu lại 95% của trung vị (%) |
|---|---|---:|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 148,52 | 76,08 | 75,87–78,00 | 75,90–78,18 |
| Nhỏ | Online Boutique | 45 | 158,58 | 82,77 | 82,57–83,28 | 82,62–83,29 |
| Nhỏ | Gộp | 90 | 155,18 | 80,78 | 76,10–82,76 | 80,09–80,81 |
| Vừa | TeaStore | 9 | 722,33 | 80,22 | 80,10–83,99 | Chưa ước tính |
| Vừa | Online Boutique | 9 | 822,68 | 93,87 | 93,84–94,38 | Chưa ước tính |
| Vừa | Gộp | 18 | 768,51 | 89,19 | 80,26–93,87 | Chưa ước tính |

Ở quy mô nhỏ, mỗi ứng dụng có chín ca, mỗi ca chạy năm vòng. Theo [thiết kế phân tích](../../research-design/research-design-details-2026-09-28.md), trong mỗi lần lấy mẫu lại, nhóm chọn có hoàn lại chín ca cho từng ứng dụng và giữ cả năm cặp của mỗi ca được chọn. Nhóm lặp 2.000 lần với hạt giống 20261216, lấy phân vị 2,5% và 97,5% của các trung vị. Tứ phân vị mô tả phân bố các cặp quan sát, còn khoảng lấy mẫu lại mô tả biến động của trung vị khi thay đổi thành phần ca trong mỗi ứng dụng.

Trung vị gộp phụ thuộc vào tỷ lệ hai ứng dụng cố định 1:1. Khoảng này không phản ánh bất định khi thay ứng dụng, đích hoặc hạ tầng. Chín ca mỗi ứng dụng cùng tác động lên một đích nên kết quả chỉ có giá trị mô tả. Quy mô vừa có một vòng, chưa quan sát được biến động giữa các vòng. Chưa dùng các số liệu này để xác nhận H2.

[Tệp kết quả](s2-case-statistics.json) có cả phân bố số giây tiết kiệm. Tính lại trên các thư mục dữ liệu gốc bằng lệnh sau.

```powershell
python -m scripts.s2_case_statistics ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out --medium ../med18-combined/out ../verify-m06-1812/out ../verify-m10-1812/out ../verify-m14-1812/out
```

## Thời gian chờ khi S2 chưa thể kết luận

Trong [20 cặp đối chứng](s2-control-intervals.csv) của bộ 180 cặp EC2, S2 đều trả mã 3 trên ứng dụng được thay đổi. Toàn ma trận trả mã 0 trên cả hai ứng dụng. Mười cặp chạy S2 trước. Với các cặp này, nhóm đo khoảng từ lúc bắt đầu S2 đến lúc toàn ma trận kết thúc theo đồng hồ đơn điệu của cùng máy, gồm cả khoảng chuyển tiếp. Mười cặp chạy ngược thứ tự được giữ trong bảng dữ liệu và để trống cột s2ThenFullSeconds.

| Quy mô | Ứng dụng thay đổi | Cặp chạy S2 trước | Thời gian S2 (giây) | Thời gian hai nhánh liên tiếp (giây) |
|---|---|---:|---:|---:|
| Nhỏ | TeaStore | 3 | 41,82–42,97 | 231,15–238,30 |
| Nhỏ | Online Boutique | 2 | 31,81–32,79 | 222,99–225,05 |
| Vừa | TeaStore | 3 | 135,54–141,03 | 974,67–1.021,83 |
| Vừa | Online Boutique | 2 | 50,03–51,97 | 924,70–947,28 |

Ví dụ, ở vòng đầu quy mô nhỏ, S2 chạy 41,82 giây và chưa thể kết luận. Toàn ma trận sau đó mất 189,33 giây. Người chờ đủ hai bước phải đợi 231,15 giây. Do đó, mức giảm thời gian của riêng S2 không thể dùng làm mức giảm thời gian chờ kết luận trong ca này.

Thứ tự chạy đã được ấn định trong thí nghiệm ghép cặp. Hai nhánh đều chạy dù S2 trả mã nào. Khoảng đo này không bao gồm tạo cụm, triển khai, khôi phục hoặc xử lý của bộ điều phối xác nhận tự động. Chưa có lần chạy độc lập cùng điều kiện để ước lượng ảnh hưởng của việc chạy S2 trước lên chính thời gian toàn ma trận. Mỗi ứng dụng chỉ có một kiểu đối chứng. Các khoảng trên là giá trị nhỏ nhất và lớn nhất quan sát được, không phải khoảng tin cậy.

Từ thư mục gốc với PYTHONPATH gồm src và thư mục gốc, chạy lệnh sau trên dữ liệu của 18 đợt. Cột block đánh số liên tiếp từ 1 đến 18, sáu đợt nhỏ trước rồi đến 12 đợt vừa.

~~~powershell
python -m scripts.s2_control_intervals .. intervals-local.csv
~~~
