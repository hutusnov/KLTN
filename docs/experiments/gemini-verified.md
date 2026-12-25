# RQ3 – kiểm chứng bốn đề xuất Gemini trên WSL2

Ngày 25/12/2026, Gemini 3.1 Flash-Lite tạo bốn đề xuất cho hai ca Ledger và hai ca Relay. Cả bốn qua sàng lọc tĩnh, được Kubernetes chấp nhận, sửa đúng quan hệ mục tiêu và không làm phát sinh sai lệch khác trong TAM. Mỗi ca chỉ có một phản hồi hoàn tất. Hai ca Relay có cùng chính sách sau sửa nhưng được đo riêng vì trạng thái lỗi ban đầu khác nhau. Tổng cộng có ba chính sách sau sửa khác nhau và bốn lượt triển khai.

| Ca | Quan hệ bị lỗi | Lỗi trước khi sửa | Khớp sau sửa | Token vào / ra |
|---|---|---|---:|---:|
| Ledger – port-union | reader-journal-8112 | Thừa quyền | 12/12 | 2.194 / 408 |
| Ledger – peer-intersection | publisher-vault-8112 | Thiếu quyền | 12/12 | 2.223 / 455 |
| Relay – extra-peer | link-08 | Thừa quyền | 9/9 | 1.845 / 536 |
| Relay – lost-port | link-06 | Thiếu quyền | 9/9 | 1.817 / 554 |

Mỗi ca dùng cụm kind một nút riêng trên WSL2, Kubernetes 1.33.0 và Cilium 1.18.3. Sáu bước lần lượt kiểm tra kết nối mở, chính sách nền, chính sách lỗi, bản vá, hoàn tác về lỗi rồi khôi phục nền. Mỗi quan hệ thử một lần, thời hạn 1 giây, chờ sẵn sàng tối đa 240 giây. Cả bốn lần hoàn tác đều tái hiện đúng lỗi và cả bốn lần khôi phục đều khớp nền. 24 lượt thăm dò gồm cả các bước đối chứng, tương ứng 252 phép thử chính. Không tính các lượt này thành các lỗi độc lập.

## Điều kiện và giới hạn

[Đầu vào cố định](paired-prompts.md) dùng cùng nội dung thông điệp với Qwen2.5-Coder. Người vận hành xác nhận dùng Free tier. Tổng 10.032 token theo bốn phản hồi thành công, không suy ra chi phí từ số token. Lần gửi đầu bị HTTP 400, không lưu được lý do cụ thể. Đợt thành công đã bỏ giới hạn độ dài chuỗi lồng nhau và giới hạn 16 phần tử khi sinh, vẫn chấm với lược đồ gốc. Không thay đổi nội dung thông điệp. Việc dựng cụm đầu tiên từng quá thời gian chờ Cilium trước khi thử chính sách. Đã dùng lại cụm trống đó và tăng thời gian chờ Cilium và Hubble lên 900 giây, giữ nguyên thời hạn thăm dò.

Trên cùng bốn ca, quy tắc cũng đạt 4/4, Qwen2.5-Coder bị loại cả bốn ở bước tĩnh và Qwen3 kèm truy xuất đạt 2/4. Đầu vào có truy xuất bổ sung ngữ cảnh. Mẫu nhỏ, chủ yếu xét bộ chọn nguồn và cổng trong chính sách chiều vào. Kết quả chưa cho phép xếp hạng tổng quát các mô hình, đánh giá chất lượng diễn giải hoặc khẳng định an toàn ngoài TAM. Không gộp với các cặp RQ3 trên ứng dụng mẫu.

## Phát lại

Giải nén gói bằng chứng. Đặt biến PowerShell $data trỏ tới thư mục giải nén rồi chạy từ kho mã tại phiên bản ghi trong gemini25-revision với các phụ thuộc của dự án. Lệnh chỉ kiểm tra bằng chứng, không gọi API.

~~~powershell
$env:PYTHONPATH = "src;."
$rev = (Get-Content "$data/gemini25-revision" -Raw).Trim()
$pins = Get-Content "$data/gemini-pins.json" -Raw | ConvertFrom-Json
foreach ($case in $pins.PSObject.Properties) {
    $folder = "$data/gemini25-check-20261225-024433/$($case.Name)-$($case.Value.patch)"
    python -m scripts.verify_gemini audit $case.Name $folder $rev
    if ($LASTEXITCODE) { throw $case.Name }
}
~~~

[Mã băm phản hồi và chính sách](gemini-pins.json) và [kết quả từng giai đoạn](gemini-verified.json) cho phép đối chiếu với tệp gốc. Lệnh dựng cụm thành công nằm trong gemini25b.sh trong thư mục kết quả. Không chạy lại lệnh dựng cụm để phát lại số liệu.
