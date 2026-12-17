# RQ2 – S2 quy mô nhỏ, vòng 2 và 3

Ngày 17/12/2026 (UTC+7), sử dụng lại một máy m7i-flex.xlarge, cụm kind một nút, mã chạy 6029999eca6669a81ca7b1d0ac4cebdcf16f0036 và cùng lịch, cấu hình, TAM, chính sách, số bản sao như [vòng 1](../s2-small-r1/README.md). Đã kiểm tra lại các tệp đầu vào. Kubernetes v1.33.0, Cilium v1.18.3, 4 vCPU. Nút báo 16.078.328 KiB RAM, thấp hơn vòng đầu 60 KiB. Giữ riêng vòng đầu theo quy tắc đối chiếu môi trường. Không gộp với 180 cặp S1.

| Vòng | Cặp hợp lệ | Số lần thử chính toàn ma trận / S2 | Trung vị giảm thời gian toàn nhánh | TeaStore | Online Boutique |
|---|---:|---:|---:|---:|---:|
| [2](pairs-r2.csv) | 18 | 1.494 / 72 | 80,70% | 76,01% | 82,85% |
| [3](pairs-r3.csv) | 18 | 1.494 / 72 | 80,86% | 76,20% | 82,86% |

Mỗi vòng có 16 lượt sai lệch theo toàn ma trận và hai ca đối chứng. S2 phát hiện đúng chiều 32/32 lượt sai lệch, không có bất đồng trên các quan hệ được chọn. Vẫn là 18 ca lặp lại, nhãn sơ bộ. [Tổng hợp](summary.json) chỉ xét vòng 2 và 3, do đó 54 vị trí ngoài đợt này bao gồm 18 cặp vòng 1 đã lưu riêng. Còn 36 cặp quy mô nhỏ theo lịch năm vòng. Phép đối chiếu thứ tự 1–2 chưa thực hiện vì khác dung lượng nút được ghi nhận.

## Gián đoạn và khôi phục

Máy có bộ hẹn giờ netpolguard-stop.timer sau bốn giờ. Máy dừng khi kiểm tra khôi phục ca số 12 (đánh số từ 0) của vòng 3. Đợt 3a giữ 12 ca đầu đã có verified.json và bằng chứng lỗi tại restored/teastore của ca online-boutique/port-mismatch. Không sử dụng thời gian hai nhánh của lượt bị ngắt. Khi bật lại cùng máy, đối chiếu UID và mã lượt chạy rồi xóa Pod thăm dò còn sót. Đợt 3b kiểm tra nền ba lần và chạy lại các vị trí 12–17. Không thay đổi dữ liệu gốc. Đã xác nhận máy dừng lúc 07:00:53.

## Tái lập từ các gói nội bộ

Từ gốc kho mã, dùng thư mục đầu ra mới. Cờ --interrupted chỉ áp dụng cho đợt 3a. Các đợt khác bắt buộc có bằng chứng hoàn tất. Mỗi cặp được chấp nhận vẫn phải đạt kiểm tra nền, cả hai chiến lược và khôi phục.

~~~powershell
$env:PYTHONPATH = "src"
$p = "docs/experiments/s2-small-r23"
foreach ($n in "2","3a","3b") {
    python -m scripts.extract_s2 "../../NetPolGuard-S2-small-R$n.zip" "$p/SHA256SUMS-R$n" "local-r$n"
}
python -m scripts.summarize_s2 small local-r23.json local-r2/out local-r3a/out local-r3b/out --interrupted local-r3a/out
python -m scripts.publish_s2_r23 local-r23.json local-r23
~~~
