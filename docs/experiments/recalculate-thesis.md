# Đối chiếu số liệu chương 5 và 6

Giải nén toàn bộ gói. Mở PowerShell ở thư mục có recalculate_thesis.py. Dùng Python 3.11 trở lên, không cần thư viện khác hay tài khoản đám mây.

~~~powershell
python -I recalculate_thesis.py
~~~

Trong kho mã nguồn có thể chạy từ thư mục gốc bằng lệnh dưới đây. Lệnh sử dụng các bảng trong kho, không yêu cầu tệp mã băm riêng của gói ZIP.

~~~powershell
python -I scripts/recalculate_thesis.py docs/experiments
~~~

## Cách đọc kết quả

- RQ1 cộng các ô phân loại của toàn ma trận trong ec2-180/pairs.csv rồi tính lại chỉ số. Tệp rq1-reference-confirmed.json là mốc đối chiếu. 160 lượt sai lệch gồm 40 thừa quyền và 120 thiếu quyền. Có 8.480 lượt khớp. Không diễn giải các lượt lặp như các lỗi độc lập.
- S1 tính tỷ lệ giảm ở từng cặp rồi lấy trung vị theo ứng dụng và quy mô. Cả hai trường attempts và seconds là phần trăm giảm.
- S2 dùng năm tệp quy mô nhỏ và một tệp quy mô vừa. Mỗi nhóm có 90 cặp. Tỷ lệ giảm số lần thử và số lượt tạo Pod tính từ tổng. Trung vị mức giảm thời gian tính riêng theo ứng dụng ở quy mô nhỏ và theo đợt ở quy mô vừa. Các nhánh không bao gồm thời gian triển khai cụm.
- sequentialControls gồm 10 lượt đối chứng chạy S2 trước. Đọc trường seconds để biết thời gian từ khi bắt đầu S2 tới lúc toàn ma trận kết thúc. Đây là thứ tự được ấn định trong phép đo.
- RQ3 đối chiếu bốn bản ghi kiểm chứng trên hai ca phát triển. tea là TeaStore, catalog là Online Boutique. verifiedInTam cho biết kết quả trong TAM. persistentOutsideTam đếm các kết nối ngoài TAM đã mất từ khi gây lỗi và vẫn bị chặn sau sửa.
- ticket liên kết bốn bản vá đã thử trên nhóm dịch vụ với sáu bản vá phân tích tĩnh trên cấu hình đầy đủ. staticResidual cho biết sai lệch còn lại theo dự đoán. Không cộng hai nhóm thành mười bản vá.

Gói này kiểm tra tính nhất quán của dữ liệu đã xử lý. Không chứa nhật ký thăm dò gốc, không xác lập lại nhãn, không chạy Kubernetes hay sinh bản vá. Tệp data/sha256.json giúp phát hiện thay đổi nội dung khi sao chép. Khi có lỗi, giữ bản gốc và đối chiếu lại tệp được báo.
