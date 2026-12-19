# RQ2 – Năm vòng S2 quy mô nhỏ trên EC2

Ngày 17/12/2026, nhóm hoàn thành vòng 4 và 5. Cộng với [vòng 1](../s2-small-r1/README.md) và [vòng 2–3](../s2-small-r23/README.md), có **90 cặp đo hợp lệ trên 18 ca**. Mỗi cặp chạy cùng một thay đổi theo hai cách, kiểm tra toàn ma trận và chỉ kiểm tra các quan hệ S2 chọn. Mỗi vòng có chín ca mỗi ứng dụng. Ca bị ngắt ở vòng 3 chỉ tính lượt đo lại hoàn chỉnh.

| Vòng | Trung vị giảm thời gian toàn nhánh | TeaStore | Online Boutique |
|---|---:|---:|---:|
| 1 | 80,57% | 76,19% | 82,79% |
| 2 | 80,70% | 76,01% | 82,85% |
| 3 | 80,86% | 76,20% | 82,86% |
| [4](pairs-r4.csv) | 80,59% | 76,00% | 82,70% |
| [5](pairs-r5.csv) | 80,35% | 76,20% | 82,48% |

Tính 100 × (1 − thời gian S2 / thời gian toàn ma trận) cho từng cặp rồi lấy trung vị trong vòng. Ví dụ, ca extra-peer của Online Boutique ở vòng 4 giảm từ 196,15 xuống 32,12 giây. Mỗi vòng có chín cặp chạy toàn ma trận trước và chín cặp chạy S2 trước. [Quy ước tính thời gian](../rq2-s2-block.md).

Mỗi vòng giảm từ 1.494 xuống 72 lần thử TCP chính (95,18%). Trong từng ca, S2 chọn hai trong 48 quan hệ của hai ứng dụng. Số lần thử phụ thuộc số cặp Pod. S2 quan sát 36/864 tổ hợp ca và quan hệ mỗi vòng. Trong đó 20 khớp, 4 thừa quyền và 12 thiếu quyền. 828 tổ hợp còn lại chưa được S2 kiểm tra. Cả 16 sai lệch đều cùng chiều với toàn ma trận, hai ca đối chứng không phát sinh cảnh báo. Xem [vòng 4](summary-r4.json) và [vòng 5](summary-r5.json).

**Giới hạn.** Năm vòng lặp lại cùng 18 ca đã khảo sát ngoại tuyến. S2 chỉ chọn bốn quan hệ khác nhau trên hai dịch vụ đích. Chưa có hai lượt rà soát nhãn độc lập cho RQ1. Kết quả sơ bộ này chưa chứng minh S2 giữ nguyên khả năng phát hiện trên thay đổi mới. Lịch thử nhỏ đã đủ năm vòng, mục tiêu nghiên cứu là mười lần lặp mỗi cấu hình. Đã có [18 cặp vòng đầu quy mô vừa](../s2-medium-r1.md), còn 72 cặp trong lịch năm vòng. Giữ riêng 180 cặp S1.

## Thiết lập và tái lập

Một EC2 m7i-flex.xlarge tại ap-southeast-2, kind một nút, 4 vCPU, Kubernetes v1.33.0, Cilium v1.18.3. Nút báo 16.078.324 KiB RAM vòng 4 và 16.078.332 KiB vòng 5. Trình bày riêng từng vòng do thông số môi trường khác nhau. Mã đo 6029999eca6669a81ca7b1d0ac4cebdcf16f0036.

TeaStore có 12 Pod ứng dụng, DB và registry mỗi thành phần một bản sao, năm thành phần khác mỗi thành phần hai bản sao. Online Boutique có 12 Pod kể cả bộ tạo tải, mỗi thành phần một bản sao. Mỗi ứng dụng có thêm ba Pod hỗ trợ. Tổng cấu hình 30 Pod chưa tính Pod hệ thống và thăm dò.

Kiểm tra nền ba lần, sau mỗi ca khôi phục và kiểm tra lại toàn ma trận. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi 2 giây. Pod thăm dò giới hạn 1000m CPU. Mỗi cặp Pod thử TCP một lần, thời hạn 1 giây, không phát sinh thử lại. Hai ứng dụng chạy song song trong từng chiến lược.

Từ thư mục gốc kho mã, dùng hai ZIP gốc lưu riêng và các thư mục đầu ra chưa tồn tại. Mỗi ZIP chứa run.sh và bảng kiểm SHA-256. Lệnh dưới đây kiểm tra dữ liệu và tính lại kết quả ngoại tuyến.

```powershell
$env:PYTHONPATH='src;.'
$p='docs/experiments/s2-small-r45'
foreach ($n in 4,5) {
    python -m scripts.extract_s2 "../../NetPolGuard-S2-small-R$n.zip" "$p/SHA256SUMS-R$n" "local-r$n"
}
python -m scripts.publish_s2_r45 local-r4/out local-r5/out local-r45
```

SHA-256 của hai ZIP theo thứ tự vòng 4 và 5

```
802ADB1A7AAA30DDC2410F970067CFA51D23D5F9BBC3278EE98D4A6C7DF2A296
9D20E881DFFB8488C81F54516867350E3494F3EACF56A90DACF1A47AF8A8BA49
```

## Độ nhạy theo thứ tự chạy

Mỗi vòng có chín cặp chạy toàn ma trận trước và chín cặp chạy S2 trước. Với từng ca, nhóm lấy trung vị mức giảm thời gian toàn nhánh khi toàn ma trận chạy trước trừ trung vị khi S2 chạy trước. Giá trị dương cho biết S2 tiết kiệm nhiều thời gian hơn khi chạy sau. Bảng tổng hợp chín chênh lệch của từng ứng dụng, đơn vị điểm phần trăm.

| Vòng | Ứng dụng | Trung vị | Nhỏ nhất | Lớn nhất |
|---|---|---:|---:|---:|
| 1–5 | teastore | +0.000 | -0.282 | +0.250 |
| 1–5 | online-boutique | -0.005 | -0.246 | +0.210 |
| 1, 2, 4, 5 | teastore | -0.047 | -0.364 | +0.381 |
| 1, 2, 4, 5 | online-boutique | -0.030 | -0.116 | +0.340 |

Với năm vòng, mỗi ca có hai lượt theo một thứ tự và ba lượt theo thứ tự còn lại. Khi loại vòng 3 từng bị gián đoạn, mỗi ca còn hai lượt cho mỗi thứ tự. Trong cả hai cách tính, độ lớn chênh lệch trung vị dưới 0,05 điểm phần trăm ở từng ứng dụng. Giá trị +0.000 đã làm tròn. Thứ tự thay đổi theo vòng nên chưa thể tách riêng ảnh hưởng của thứ tự chạy và biến động môi trường. Kết quả chỉ mô tả 18 ca nhỏ, không dùng để hiệu chỉnh thời gian đo.

Chạy `python scripts/s2_order_sensitivity.py` từ thư mục gốc để tính lại từ năm tệp CSV của các vòng 1–5. Phép tính giữ nguyên thời gian từng nhánh và không dùng dữ liệu S1.

## Kiểm tra ảnh hưởng của thời gian chờ

Ở [bộ thử tự dựng](../rq2-synthetic.md), toàn ma trận luôn chạy trước. Có ca cả hai nhánh thử đủ chín quan hệ nhưng thời gian chờ khác nhau đáng kể. Với 90 cặp EC2 nhỏ, nhóm dùng thứ tự đã đảo để kiểm tra riêng thời gian thăm dò của ứng dụng bị sửa. Cửa sổ này gồm cả các phép đối chứng. Phần chờ gồm hai giai đoạn workloadReadiness và probeReadinessAndPolicy. Không cộng thời gian của hai ứng dụng chạy đồng thời.

Với mỗi ca và mỗi thứ tự, lấy trung vị mức giảm trong cửa sổ thăm dò. Cột 3 và 4 là trung vị của chín ca theo từng thứ tự. Cột 5 là trung vị của chín hiệu tính theo từng ca, lấy thứ tự toàn ma trận trước trừ thứ tự S2 trước. Cột 6 làm tương tự với số giây chờ của toàn ma trận trừ số giây chờ của S2.

| Vòng | Ứng dụng | Toàn ma trận trước | S2 trước | Chênh lệch theo ca (điểm %) | Chênh lệch thời gian chờ theo ca (giây) |
|---|---|---:|---:|---:|---:|
| 1–5 | TeaStore | 83,559% | 83,475% | +0,074 | +0,083 |
| 1–5 | Online Boutique | 85,712% | 85,488% | +0,016 | −0,068 |
| 1, 2, 4, 5 | TeaStore | 83,549% | 83,513% | −0,007 | +0,060 |
| 1, 2, 4, 5 | Online Boutique | 85,712% | 85,472% | −0,043 | −0,080 |

Mức giảm trong cửa sổ thăm dò vẫn trên 83% ở cả hai thứ tự theo các trung vị trên. Khi loại vòng 3 từng gián đoạn, chênh lệch theo ca đổi dấu nhưng vẫn dưới 0,05 điểm phần trăm về độ lớn. Chỉ có hai hoặc ba lần đo mỗi ca theo từng thứ tự. Chưa thể loại trừ ảnh hưởng do thứ tự chạy hoặc suy rộng sang quy mô vừa mới có một vòng.

[Bảng từng ca](../s2-stage-order.csv) được dựng lại từ sáu thư mục giải nén theo thứ tự vòng 1, 2, hai phần vòng 3, vòng 4 và 5. Lệnh sau chạy từ gốc kho mã.

~~~powershell
python -m scripts.s2_stage_order order-local.csv ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out
git diff --no-index --ignore-cr-at-eol docs/experiments/s2-stage-order.csv order-local.csv
~~~
