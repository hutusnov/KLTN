# NetPolGuard trên EC2 đơn nút – RQ1 và RQ2

**Đã đo và xác minh 180/180 cặp** từ ngày 12 đến 16/12/2026. Hai chiến lược đều phát hiện 160 lượt sai lệch theo nhãn dự kiến. Khi chỉ đo ứng dụng chịu tác động, tổng số lần thăm dò chính giảm một nửa ở cả hai quy mô. Hiệu quả về thời gian phụ thuộc rõ vào ứng dụng thay đổi. Nhãn chưa qua hai lượt rà soát độc lập, nên các chỉ số phát hiện dưới đây là kết quả sơ bộ.

## 1. Kịch bản và cấu hình

Mỗi cụm kind có một nút Kubernetes v1.33.0, Cilium 1.18.3 tại ap-southeast-2. TeaStore và Online Boutique cùng chạy trong hai namespace riêng. TAM gồm 21 quan hệ TeaStore và 27 quan hệ Online Boutique. Mỗi quan hệ mô tả nguồn, đích, cổng TCP và quyền mong đợi. Một quan hệ có thể cần nhiều lần kết nối vì có nhiều bản sao.

| Thông số | Nhỏ | Vừa |
|---|---:|---:|
| EC2 | m7i-flex.xlarge | m7i-flex.2xlarge |
| vCPU / RAM danh định | 4 / 16 GiB | 8 / 32 GiB |
| Pod TeaStore / Online Boutique | 12 / 12 | 32 / 30 |
| Pod hỗ trợ / hệ thống | 6 / 12 | 6 / 12 |
| Tổng Pod trước thăm dò / giới hạn nút | 42 / 110 | 80 / 150 |
| Đợt có dữ liệu hợp lệ | 5 | 19 |

TeaStore giữ cơ sở dữ liệu và dịch vụ đăng ký ở một bản sao, năm dịch vụ còn lại dùng 2 hoặc 6 bản sao. Online Boutique giữ frontend, Redis và bộ sinh tải ở một bản sao, chín dịch vụ còn lại dùng 1 hoặc 3 bản sao. [Kiểm kê từng dịch vụ, ảnh và tài nguyên nút](inventory-audit.json) ghi trạng thái trước khi đo, chưa gồm Pod thăm dò tạm thời.

Mỗi ứng dụng có 8 ca gây sai lệch và 1 đối chứng giữ nguyên quyền. Các ca thay đổi bộ chọn đích, nguồn, cổng, giao thức, xóa quy tắc, xóa chính sách ứng dụng, mở rộng nguồn hoặc thêm quy tắc quá rộng. Tổng cộng 18 ca × 5 vòng × 2 quy mô = 180 cặp, tương ứng 360 lượt chạy chiến lược. Các lần lặp không phải lỗi mới.

Mỗi đợt kiểm tra nền ba lần. Với từng ca, áp dụng thay đổi, chạy cả hai chiến lược theo [thứ tự đã lập](order.md), khôi phục chính sách rồi kiểm tra lại toàn ma trận. Mỗi cặp Pod được thử TCP một lần, thời hạn một giây, ba đối chứng trước và hai sau. Khoảng thử lại cấu hình 0,2 giây không phát sinh lần thử thêm. Chờ sẵn sàng tối đa 240 giây, kiểm tra mỗi 2 giây, thời gian chờ bổ sung 0 giây và giới hạn CPU của Pod thăm dò 1000m.

## 2. RQ1 – Phát hiện sai lệch

[Đối chiếu OAM](oam-audit.json) tính lại từ từng kết nối, chỉ chấp nhận kết quả nhất quán khi đủ điều kiện kiểm tra. Toàn ma trận ghi nhận 40 lượt thừa quyền, 120 lượt thiếu quyền và 8.480 lượt khớp. Không có báo sai, bỏ sót hay sai hướng theo nhãn dự kiến. Sau khôi phục, cả 8.640 lượt quan hệ khớp TAM.

| Quy mô | Phát hiện đúng | Âm đúng | Báo sai | Bỏ sót | Precision / Recall / F1 | Tỷ lệ báo sai |
|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | 80 | 4.240 | 0 | 0 | 100% / 100% / 100% | 0% |
| Vừa | 80 | 4.240 | 0 | 0 | 100% / 100% / 100% | 0% |

Các tỷ lệ này chỉ mô tả [bộ ca đã đo](report.md). Đã đối chiếu đầu vào của 18 ca với cả 180 cặp. Cần hai người đọc riêng phiếu 1 và phiếu 2, khai báo việc đã xem nhãn, giải quyết bất đồng và khóa nhãn trước khi kết luận chính thức. Hai bộ phiếu được lưu riêng ngoài gói kết quả.

## 3. RQ2 – Chi phí và khả năng phát hiện

| Quy mô | Tổng lần thử toàn bộ → chọn lọc | Trung vị giảm thời gian chiến lược | Giảm theo tổng thời gian | Bỏ sót thêm |
|---|---:|---:|---:|---:|
| Nhỏ | 7.470 → 3.735 | 23,71% | 23,50% | 0 |
| Vừa | 42.570 → 21.285 | 31,73% | 31,09% | 0 |

Nhận biết thay đổi đã chọn toàn bộ quan hệ của ứng dụng có thay đổi và bỏ qua ứng dụng còn lại. Trong 8.640 lượt quan hệ, 4.320 lượt chưa thử được ghi riêng. 4.320 lượt đã thử gồm 4.160 lượt khớp và đủ 160 lượt sai lệch. Chưa quan sát mất khả năng phát hiện trong phạm vi này. Chưa đánh giá được mức tiết kiệm khi thu hẹp tới từng quan hệ bên trong một ứng dụng.

| Quy mô | Ứng dụng thay đổi | Cặp | Trung vị toàn bộ (giây) | Trung vị chọn lọc (giây) | Trung vị giảm theo cặp |
|---|---|---:|---:|---:|---:|
| Nhỏ | TeaStore | 45 | 191,86 | 183,68 | 3,96% |
| Nhỏ | Online Boutique | 45 | 188,20 | 107,29 | 43,17% |
| Vừa | TeaStore | 45 | 915,54 | 904,08 | 1,14% |
| Vừa | Online Boutique | 45 | 878,74 | 335,60 | 61,75% |

Tính 100 × (1 − thời gian chọn lọc / thời gian toàn bộ) trong từng cặp rồi lấy trung vị. Thời gian tính từ khi bắt đầu chạy chiến lược đến khi cả hai tác vụ ứng dụng kết thúc, loại trừ dựng cụm, kiểm tra nền và khôi phục. Hai ứng dụng chạy song song. Ở quy mô vừa, giữ lại TeaStore vẫn cần 356/473 lần thử, còn giữ lại Online Boutique chỉ cần 117/473. Vì vậy mức giảm trung vị gộp không đại diện cho từng ứng dụng. [Bảng chi phí](matched-costs.md) tách thời gian thăm dò và thời gian chạy chiến lược. Mức 2,06% trong báo cáo tạm 172 cặp bị ảnh hưởng bởi số ca chưa cân bằng. Hai quy mô dùng máy khác nhau nên chưa tách được tác động riêng của số bản sao.


## 4. Kiểm tra bản bàn giao

Tại thư mục gốc kho mã, chạy bằng Python 3.12 với thư viện chuẩn.

~~~text
python docs/experiments/ec2-180/verify.py
~~~

Công cụ kiểm tra mã SHA-256, độ phủ 18 ca × 5 vòng × 2 quy mô, số lần đối chứng, các tỷ lệ giảm theo cặp và thống kê theo ứng dụng. Mỗi dòng đầu ra gồm quy mô, ứng dụng, số cặp, trung vị giảm thời gian, tổng số lần thử toàn ma trận và tổng số lần thử chọn lọc.

Gói này chứa số liệu đã tổng hợp. Muốn kiểm tra lại từng kết nối cần dữ liệu gốc do nhóm lưu riêng. Mã băm hỗ trợ phát hiện thay đổi tệp trong quá trình chuyển giao. [Bảng kê nhỏ](small-archives.json) và [bảng kê vừa](medium-archives.json) liệt kê 228 gói gốc. [Lần đo lại](retry.json) thay trọn cặp TeaStore port-mismatch bị gián đoạn. [Phân tích thời gian](stage-costs.json) tách các bước đối chứng và thăm dò.

## 5. Tái lập từ dữ liệu gốc của nhóm

[Bộ đầu vào](../../../benchmarks/extended-candidates-v2) giữ nguyên 12 tệp của hai ứng dụng trong gói đo. Tệp candidate-provenance.json mô tả trạng thái lúc chuẩn bị ca. Nhãn vẫn chờ rà soát độc lập.

Khi có bản lưu riêng trên Windows, đặt thư mục rq-scale-verified-180 đầy đủ và 24 thư mục đợt đo cùng cấp trong results. Bản lưu cần có cả pairs.json, policies.json và các gói thô. Cài phụ thuộc theo requirements.lock, đặt PYTHONPATH trỏ đến src và chọn thư mục đầu ra chưa tồn tại.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.reproduce_scale_180 results/rq-scale-verified-180 results/rq-scale-replay-180
~~~

Lệnh kiểm tra bằng chứng gốc, tính lại 180 cặp và đối chiếu 12 đầu ra. Không cần kết nối AWS. Bảng tổng hợp trong kho mã không chứa địa chỉ Pod, thông tin đăng nhập hoặc nhật ký thô.

## Đối chiếu cấu hình khi đo lại trên nhánh hiện tại

Các tùy chọn sau là phần cấu hình chung cho hai nhánh đo của lệnh `probe`. Cần cung cấp riêng TAM, tệp đối chứng, ngữ cảnh cụm, chiến lược và thư mục đầu ra mới cho từng lần chạy. Khi tái lập S1, chọn `--strategy change-aware --selection-rule namespace-endpoints-v1`. Đối chứng dùng `--strategy full-matrix`.

```text
--attempts 1 --timeout 1 --trial-interval 0.2 --wait-timeout 240 --interval 2 --probe-cpu-limit 1000m
```

Lệnh `probe` mặc định giới hạn CPU ở 100m. Kiểm tra `effectiveConfig.probeCpuLimit` và `probeResources.cpuLimit` trong `evidence.json` trước khi ghép cặp. Nếu dùng `--allowed-namespaces`, liệt kê cả không gian tên trong TAM và nơi đặt đích đối chứng. Tùy chọn này giới hạn phạm vi đo, không thay thế phân quyền truy cập cụm.

Trước khi tạo Pod, chương trình tính giới hạn trên từ số bản sao thực tế. Ví dụ, một quan hệ có hai Pod nguồn và ba Pod đích với một lần thử cần sáu phép đo chính. Với ba đối chứng trước và hai sau mỗi lần thử, kế hoạch có tối đa 36 lần kết nối, chưa tính thao tác quản trị. `safetyBudget` ghi dự toán, còn số lần đo thực hiện lấy từ dữ liệu quan sát. Mặc định giới hạn 100 Pod thăm dò, 10.000 lần đo chính và 60.000 lần tính cả đối chứng.

`totalDurationSeconds` đo từ khi vào phần thăm dò chuyên dụng đến hết dọn dẹp. Thời gian tạo OAM và so sánh được ghi riêng ở `stageSeconds.oamAndDiff`. Giữ nguyên định nghĩa thời gian của bộ 180 cặp khi đối chiếu. Mọi phép đo mới dùng quy tắc S2 phải được lưu riêng.
