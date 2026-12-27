# Relay – thử nghiệm trên cấu hình một đích

[Thiết kế và nhãn đã cố định](../../research-design/relay-holdout.md) ở fcc72bd0 trước khi chạy. Không dùng tên dịch vụ hoặc chính sách từ TeaStore, Online Boutique, Train Ticket hay Ledger. Relay là cấu hình tổng hợp có ba nguồn, một đích, một nguồn đối chứng và một đích đối chứng, mỗi Deployment có một bản sao. Sáu Pod ứng dụng và đối chứng chưa tính Pod thăm dò và thành phần hệ thống. Các quan hệ dùng mã link-01 đến link-09, bộ chọn role và TCP 7311–7313. Kết quả chỉ áp dụng cho cấu hình được đo.

## RQ1 và RQ2

Ngày 25/12/2026 theo giờ Việt Nam, hai cụm kind một nút riêng trên WSL2 chạy Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi quan hệ được thử một lần, thời hạn một giây. Mỗi ca qua năm bước gồm mở kết nối, áp chính sách nền, thử hai chiến lược trên cùng chính sách lỗi và khôi phục nền. Mỗi bước mở, nền và khôi phục đều khớp 9/9. Cả hai chiến lược phát hiện đúng hướng của sai lệch duy nhất trong từng ca, không báo sai trên 16 lượt quan hệ còn lại của mỗi chiến lược.

| Ca | Sai lệch thực tế | Đo trước | Toàn ma trận (giây) | S2 (giây) |
|---|---|---|---:|---:|
| extra-peer | viewer được phép vào 7312 ngoài dự kiến | Toàn ma trận | 108,51 | 109,92 |
| lost-port | indexer không vào được 7313 | S2 | 104,82 | 101,36 |

S2 chọn 9/9 quan hệ trong cả hai ca vì chính sách thay đổi áp dụng cho đích duy nhất. Số lần thử chính giảm 0%. Thời gian là thời gian lệnh thăm dò, chưa tính dựng cụm. Mỗi ca chỉ có một cặp, thứ tự đo gắn với ca nên chưa thể suy ra tác động riêng của thứ tự hoặc kết luận về tốc độ. Không gộp với số liệu EC2.

## RQ3 – sàng lọc trước khi triển khai

Dùng OAM toàn ma trận của từng ca để tạo đầu vào. Qwen3 4B chạy cục bộ qua Ollama 0.40.16, nhiệt độ 0, seed 42, cửa sổ 4.096 token, giới hạn sinh 2.048 token, tắt chế độ suy luận dài. Mỗi đầu vào khác nhau chỉ sinh một lần. Cột số token ghi kích thước đầu vào của hai ca theo thứ tự bảng trên.

| Điều kiện | extra-peer | lost-port | Số token đầu vào |
|---|---|---|---|
| Quy tắc | Đạt | Đạt | Không dùng mô hình |
| Qwen3 nguyên bản | Đạt | Đạt | 1.872 / 1.845 |
| Nhắc lại yêu cầu đích | Đạt | Đạt | 1.918 / 1.892 |
| Nhắc lại và hai ghi chú cố định | Loại | Loại | 2.001 / 1.975 |
| Nhắc lại và truy xuất hai ghi chú | Loại | Đạt | 2.001 / 1.975 |

Ở extra-peer, truy xuất chọn đúng hai trường from và ports như đối chứng cố định, theo cùng thứ tự. Hai đầu vào dùng chung một phản hồi. Bản vá sửa link-08 nhưng dự kiến cấp thêm cho viewer quyền vào 7313 (link-09). Ở lost-port, hai ghi chú cố định dẫn tới đề xuất cho phép thêm ba quan hệ link-03, link-08 và link-09. Khi truy xuất, ghi chú ingress thay cho ports và bản vá qua sàng lọc. Chỉ một ca phân biệt được cách chọn tài liệu và Qwen3 nguyên bản đã đạt ở cả hai ca. Chưa có căn cứ khuyến nghị bật truy xuất mặc định.

## Tái lập ngoại tuyến

Từ gốc kho mã, đặt PYTHONPATH gồm src và thư mục hiện hành. Hai thư mục inputs-new và summary-new.json phải chưa tồn tại. Dùng đường dẫn tương ứng với gói dữ liệu đã giải nén.

~~~powershell
python -m scripts.replay_relay relay-20261224-233806 inputs-new
python -m scripts.audit_relay_local relay-20261224-233806 relay-local-01 summary-new.json
python -m scripts.verify_relay list
~~~

Đối chiếu [mười lượt thăm dò](relay-observations.json) và [bảng sàng lọc](relay-local.json). Các giá trị runtimeVerified trong bảng sàng lọc được giữ ở trạng thái chưa đo tại thời điểm sinh. Mã phiên bản sinh là f3bf0650. Bảy lần sinh cho tám điều kiện mô hình trên hai ca vì có một đầu vào trùng.

## RQ3 – kiểm chứng trên cụm

Có hai chính sách khác nhau vượt qua sàng lọc, mỗi ca một chính sách. Trong cùng ca, các phương pháp đạt tạo cùng đối tượng NetworkPolicy sau khi chuẩn hóa. Mỗi chính sách được thử một lần trên cụm kind mới với cùng cấu hình như lúc lấy OAM. Kiểm tra lại tất cả nguồn tạo bản vá bằng mã băm và so sánh nội dung chính sách trước khi áp dụng.

| Ca | Phương pháp cùng tạo chính sách đạt | Mở | Nền | Lỗi | Vá | Hoàn tác | Khôi phục |
|---|---|---:|---:|---:|---:|---:|---:|
| extra-peer | Quy tắc, nguyên bản, nhắc lại | 9/9 | 9/9 | 8/9 | 9/9 | 8/9 | 9/9 |
| lost-port | Quy tắc, nguyên bản, nhắc lại, truy xuất | 9/9 | 9/9 | 8/9 | 9/9 | 8/9 | 9/9 |

Kubernetes tiếp nhận cả hai chính sách. Hoàn tác tái hiện đúng lỗi ban đầu. Trong hai ca này, quy tắc, mô hình nguyên bản và nhắc lại đích đều có 2/2 đề xuất được kiểm chứng, ghi chú cố định 0/2, truy xuất 1/2. Ba trường hợp bị loại chỉ được đánh giá tĩnh. Không tính kết quả dùng chung thành nhiều lần đo độc lập. Chưa đánh giá quyền ngoài TAM, độ đúng của lời giải thích hoặc khả năng áp dụng trên ứng dụng bất kỳ. Không gộp với các ca Ledger dùng khi phát triển.

[Nhật ký tổng hợp](relay-verified.json) gồm 12 lượt, mỗi lượt chín phép thử chính. Đối chiếu bản ghi từ thư mục giải nén bằng lệnh dưới đây với mã nguồn 0dc080ea. Lệnh chỉ đọc dữ liệu.

~~~powershell
$d = "verification-20261225-010125"
foreach ($line in Get-Content "$d/candidates.txt") {
    $case, $hash = $line.Split(" ")
    $trial = "$d/$case-$hash"
    $revision = (Get-Content "$trial/run.json" -Raw | ConvertFrom-Json).commit
    python -m scripts.verify_relay audit $case $hash $trial $revision
    if ($LASTEXITCODE) { throw "Kiểm tra thất bại" }
}
~~~
