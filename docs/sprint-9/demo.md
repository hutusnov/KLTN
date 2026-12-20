# 9.3 · Trình bày kết quả và tái lập

## Câu hỏi nghiên cứu

Làm thế nào phát hiện một thay đổi NetworkPolicy làm mất kết nối cần thiết hoặc mở quyền ngoài ý định? NetPolGuard tách ý định khai báo, quan sát TCP và đề xuất khắc phục. Trong phạm vi đo, egress của nguồn và ingress của đích đều có thể ảnh hưởng đến kết nối.

## Kịch bản minh họa ba phút

1. Mở [ca TeaStore](../experiments/progress-1812.md). Giao diện web cần truy cập dịch vụ xác thực qua TCP 8080. Nguồn ngoài ứng dụng phải bị chặn. Chỉ vào hai dòng r010 và r015 trước khi trình bày số đo.
2. Khi quy tắc cần thiết bị xóa, 36 lần thử của r010 và sáu lần thử của r015 đều bị chặn. Chỉ r010 thiếu quyền. Cùng một quan sát có thể đúng hoặc sai tùy kỳ vọng. Nếu dịch vụ chưa sẵn sàng hoặc đối chứng hỏng, chưa thể quy lỗi cho chính sách.
3. Mở [bảng thời gian](performance.md). S2 kiểm tra 42/473 lần thử chính trong ví dụ này. 46 quan hệ ngoài phạm vi chưa được đo. Cần đo đầy đủ để xác nhận toàn bộ ứng dụng.
4. Mở [bằng chứng bản vá](../sprint-8/grouped/README.md). Phân biệt đề xuất, sàng lọc và xác minh sau áp dụng. Nêu yêu cầu phê duyệt và hoàn tác. Đây là ca khác với r010.

## Thực hành ngoại tuyến

Từ thư mục gốc tại nhánh báo cáo, tạo tệp mới để bảo toàn kết quả cũ.

~~~powershell
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString() + '.json')
python docs/sprint-9/analyze.py $out
if ($LASTEXITCODE -ne 0) { throw 'Dữ liệu chưa đạt kiểm tra' }
$data = Get-Content $out -Raw | ConvertFrom-Json
$data.scores.'full/all'
$data.scores.'S1/all'
$data.S2.medium.decisions
~~~

Hai bảng đầu có cùng số TP. S1 để lại 4.320 lượt chưa đo. S2 quy mô vừa có hai lần kết quả toàn ma trận đạt nhưng nhánh đích chỉ đủ kết luận chưa xác định. Lệnh đọc bảng lịch sử, không gọi AWS hoặc tạo Pod.

## Giới hạn khi bảo vệ

Không đồng nhất 180 cặp với 180 lỗi độc lập. Không suy rộng không có FP sang mọi chính sách. Không gộp [thử nghiệm từng phần Train Ticket](../experiments/train-ticket-pilot.md) vào kết quả hai ứng dụng. Không coi quyền ngoài TAM là bị cấm. Không dùng phiếu có hỗ trợ để xác nhận hai người duyệt độc lập. Số liệu cần cập nhật nếu thay đổi nhãn hoặc phạm vi. Xem [tổng hợp](accuracy.md) và [bằng chứng gốc](../experiments/ec2-180/README.md).
