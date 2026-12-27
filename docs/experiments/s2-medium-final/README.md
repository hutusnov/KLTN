# RQ2 – Kết quả đo đơn nút trên EC2

Đã thu đủ 360 cặp so sánh. [S1](../ec2-180/pairs.csv) và S2 mỗi phương pháp có 180 cặp, gồm 18 ca × 5 vòng × 2 quy mô. Một cặp gồm một lần chạy toàn ma trận và một lần chọn quan hệ theo thay đổi trên cùng trạng thái. Đây là các lần đo lặp, không phải 360 lỗi khác nhau.

## Đọc từng cặp đo ở quy mô vừa

Trong [pairs.csv](pairs.csv), `testedRelations` liệt kê các quan hệ có lần thử trong OAM của S2. Mỗi mã gồm tên ứng dụng và mã quan hệ. Nhiều bản sao và lần thử lại có thể cùng thuộc một quan hệ. Cột `selectedDrift` (tên cũ là `selected`) đếm số sai lệch S2 ghi nhận. Một ca đối chứng có thể có hai quan hệ được thử và không có sai lệch. Cột `untested` đếm các quan hệ chưa đo, không tính chúng là khớp.

Ở quy mô vừa, mỗi cặp đo có hai quan hệ được S2 kiểm tra. TeaStore r010, r015 và Online Boutique r008, r017 mỗi quan hệ xuất hiện trong 45 cặp. Đây cũng là [bốn quan hệ ở quy mô nhỏ](../s2-coverage.md). Phép thử tăng số bản sao cho biết chi phí thay đổi ra sao trên cùng nhóm quan hệ. Nó chưa cho biết S2 phát hiện sai lệch tốt đến đâu nếu thay đổi nhắm vào 44 quan hệ còn lại.

## Kết quả S2

| Quy mô | Cặp | Lần thử toàn ma trận | Lần thử S2 | Giảm | Sai lệch cùng chiều / tham chiếu | Đối chứng không cảnh báo |
|---|---:|---:|---:|---:|---:|---:|
| Nhỏ | 90 | 7.470 | 360 | 95,18% | 80/80 | 10 |
| Vừa | 90 | 42.570 | 2.160 | 94,93% | 80/80 | 10 |

Ở quy mô vừa, TeaStore có 32 Pod ứng dụng và Online Boutique có 30 Pod ứng dụng. Mỗi bên có thêm ba Pod hỗ trợ (npg-witness, npg-outsider và một Pod đối chứng mạng), nâng tổng lên lần lượt 35 và 33 trước khi tạo Pod thăm dò. Toàn ma trận thử cả hai ứng dụng, tổng 473 lần thử chính mỗi cặp. S2 chọn 42 lần thử khi TeaStore thay đổi hoặc 6 lần khi Online Boutique thay đổi. Các con số trên không đếm lượt kiểm tra điều kiện sẵn sàng và đối chứng kỹ thuật.

Trong [90 cặp quy mô vừa](pairs.csv), thời gian toàn nhánh S2 ngắn hơn toàn ma trận ở cả 90 cặp. Mức giảm từng cặp bằng 100 × (1 − thời gian S2 / thời gian toàn ma trận). [Trung vị từng đợt](blocks.json) dao động từ 80,20% đến 93,87% qua 12 đợt. Không lấy trung bình các trung vị. Không gộp thời gian do thông số bộ nhớ ghi nhận khác nhau giữa các lần khởi động. Tỷ lệ giảm số lần thử không phải tỷ lệ giảm chi phí hóa đơn AWS.

Cả hai quy mô đều ghi nhận đúng hướng của các sai lệch mà toàn ma trận phát hiện trong mẫu. Mỗi quy mô có 16 ca gây sai lệch và hai ca đối chứng, lặp năm vòng. Ca không có sai lệch tham chiếu không góp vào mẫu số tính khả năng phát hiện. Không có cảnh báo trong phạm vi đã chọn chưa chứng minh tất cả quan hệ đều đúng. Đây là kết quả RQ2 so với toàn ma trận. Đánh giá RQ1 theo nhãn độc lập vẫn ở mức sơ bộ.

## Tái lập

[Kiểm tra lịch](audit.json) xác nhận 90 vị trí và 612 mã lượt chạy riêng biệt, gồm cả kiểm tra nền và khôi phục. Lần đo bị gián đoạn ở vòng 1 được lưu riêng, chỉ tính lần đo lại hoàn chỉnh. Xem [vòng 1](../s2-medium-r1.md) và các bảng quy mô nhỏ [vòng 1](../s2-small-r1/pairs.csv), [vòng 2](../s2-small-r23/pairs-r2.csv), [vòng 3](../s2-small-r23/pairs-r3.csv), [vòng 4](../s2-small-r45/pairs-r4.csv), [vòng 5](../s2-small-r45/pairs-r5.csv).

Từ thư mục gốc, dùng bốn thư mục vòng 1 đã xác minh theo hướng dẫn trên. Giải nén tám gói sau bằng scripts.extract_s2 với tệp SHA-256 tương ứng. Dùng thư mục đầu ra mới.

```powershell
$env:PYTHONPATH='src;.'
$roots = @('recovered/out','m06/out','m10/out','m14/out')
foreach ($r in 2..5) {
  foreach ($i in 0,9) {
    $a = '{0:D2}' -f $i
    $b = '{0:D2}' -f ($i+8)
    $k = "s2-med-r$r-$a"
    python -m scripts.extract_s2 "NetPolGuard-S2-medium-R$r-$a-$b.zip" "docs/experiments/s2-medium-final/$k.sha256" $k
    if ($LASTEXITCODE) { throw $k }
    $roots += "$k/out"
  }
}
python -m scripts.export_medium_pairs reproduced @roots
git diff --no-index docs/experiments/s2-medium-final/pairs.csv reproduced/pairs.csv
```

### Danh tính điểm cuối trong 180 cặp S2

Từ thư mục gốc của kho, đặt PYTHONPATH gồm src và thư mục gốc, rồi chạy lệnh sau với thư mục chứa các đợt s2-* và một tệp đầu ra mới.

~~~powershell
python -m scripts.s2_endpoint_identity .. endpoints-local.csv --complete
~~~

[Bảng đầy đủ](../s2-endpoint-identity-180.csv) giữ nguyên 108 dòng dữ liệu của [lần kiểm tra đầu](../s2-endpoint-identity.csv). Với 72 cặp quy mô vừa ở vòng 2–5, chương trình đọc trực tiếp từng gói case trong archives, đối chiếu SHA-256 theo đợt và kiểm tra thứ tự theo [lịch đã ghi nhận](pairs.csv).

| Quy mô | Ứng dụng có thay đổi | Cặp | Điểm cuối đối chiếu giữa hai chiến lược mỗi cặp | Điểm cuối đối chiếu khi khôi phục cả hai ứng dụng |
|---|---|---:|---:|---:|
| Nhỏ | TeaStore hoặc Online Boutique | 90 | 15 | 30 |
| Vừa | TeaStore | 45 | 35 | 68 |
| Vừa | Online Boutique | 45 | 33 | 68 |

Mỗi ứng dụng có thêm ba Pod đối chứng trong số điểm cuối trên. Với từng UID Pod, phép đối chiếu kiểm tra nút, UID của tác nhân Cilium, mã điểm cuối và danh tính mạng. Không phát hiện thay đổi các trường này giữa hai chiến lược trên ứng dụng đích. Ứng dụng còn lại có kế hoạch S2 rỗng, nên chỉ được đối chiếu giữa toàn ma trận và lần xác nhận sau khôi phục. Đây là kiểm tra trên các bản ghi tại thời điểm đo, không theo dõi liên tục giữa hai lần đo.

## Thứ tự chạy có làm thay đổi kết luận về thời gian?

Trong 90 cặp quy mô vừa, mỗi chiến lược chạy trước 45 lần. Đối chiếu `order.json` với thời điểm bắt đầu và kết thúc trong hai tệp `elapsed.json` của từng cặp xác nhận cả 90 cặp chạy đúng thứ tự, hai nhánh không chồng lấn. Mức giảm thời gian của từng cặp bằng 100 × (1 − thời gian S2 / thời gian toàn ma trận). Bảng ghi mức giảm **nhỏ nhất** trong từng nhóm, không phải trung vị hay mức bảo đảm cho lần chạy sau.

| Ứng dụng thay đổi | Toàn ma trận trước | S2 trước |
|---|---:|---:|
| TeaStore | 79,83% (23 cặp) | 80,01% (22 cặp) |
| Online Boutique | 93,78% (22 cặp) | 93,76% (23 cặp) |

S2 có thời gian toàn nhánh ngắn hơn trong cả hai thứ tự trên tập đã đo. [Bảng phân theo đợt và ứng dụng](order.csv) cho thấy 22/24 nhóm có đủ hai thứ tự. TeaStore ở đợt 2 và 10 chỉ chạy toàn ma trận trước, nên để trống ô còn thiếu. Ngay cả khi có cả hai thứ tự, các ca trong một đợt khác nhau. Vì vậy chưa thể tách riêng tác động của thứ tự chạy. Thời gian này chưa bao gồm bước chạy lại toàn ma trận nếu S2 chưa đủ bằng chứng để kết luận đạt.

Để tái lập từ bảng cặp đo, chạy `python -m scripts.s2_medium_order order-local.csv`. Thêm đối số `..` để đối chiếu với đồng hồ gốc trong 12 thư mục đợt đo quy mô vừa. Xem thêm [phân tích theo ca ở quy mô nhỏ](../s2-small-r45/README.md).
