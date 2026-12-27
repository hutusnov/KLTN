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

## Đối chiếu sáu cặp Train Ticket

Mục `ticketScale` tách ba quy mô 10, 25 và 50 Pod ứng dụng. Ở mỗi quy mô, `reference` là lượt chạy toàn ma trận trước, `selected` là lượt chạy S2 trước. Mỗi thứ tự chỉ có một cặp. Cả sáu cặp đều kiểm tra cùng lỗi thiếu quyền r110 trên một phần ứng dụng Train Ticket.

- `commandPct` bằng 100 × (1 − thời gian lệnh S2 / thời gian lệnh toàn ma trận).
- `estimatedWithSharedStagesPct` cộng thời gian mở kết nối, kiểm tra cấu hình nền và khôi phục vào cả hai vế trước khi tính. Đây là ước lượng, chưa tính thời gian tạo cụm.
- `fullAttempts` và `selectedAttempts` đếm lần thử kết nối. Khi tăng số bản sao, mỗi quan hệ có thể cần nhiều lần thử.

Tệp `ticket-balanced-manifest.json` ghi mã băm sáu kho dữ liệu gốc. Lệnh trên kiểm tra sự nhất quán giữa các bảng đã xử lý. Muốn xác minh trực tiếp từng kho gốc, cần dùng thêm gói Train Ticket của phiên 51576627843.

## Thời gian thực hiện trên GitHub Actions

Mục `ticketCI` dùng hai phiên 50651637186 và 50652978078, gồm ba ca chạy theo hai thứ tự. Lần đầu của price-equivalent ở phiên sau lỗi trước khi đo và được ghi riêng. Đây là thí nghiệm xác nhận trên một phần Train Ticket, tách biệt với sáu cặp tăng quy mô ở trên.

| Khoảng đo | Trung vị (giây) |
|---|---:|
| Toàn bộ công việc từ lúc bắt đầu đến lúc kết thúc, không gồm chờ hàng đợi | 573 |
| Dựng cụm tạm | 81 |
| Thực nghiệm | 469 |
| Từ khi tạo namespace đến lúc bắt đầu lệnh kiểm tra mở kết nối | 11,996 |
| Chờ ứng dụng sẵn sàng trong lượt mở kết nối | 80,757 |
| Lệnh kiểm tra có bước xác nhận khi cần | 88,702 |
| Thời gian thăm dò trong lệnh trên | 43,737 |
| Lệnh toàn ma trận đối chiếu | 69,424 |
| Thời gian thăm dò trong lệnh đối chiếu | 39,845 |
| Ghi trạng thái và dọn cụm | 8 |

Các khoảng thăm dò nằm trong thời gian lệnh. Cả hai lệnh đều thuộc bước thực nghiệm. Không cộng các trung vị để suy ra tổng thời gian và không diễn giải 573 giây thành chi phí của riêng một chiến lược.

Chương trình đối chiếu mốc đầu và cuối từng bước với ticket-ci-jobs.json, kiểm tra các khoảng con trong ticket-ci-stages.json và tính trung vị trên sáu công việc thành công. Trong kho mã, có thể dựng lại bảng từ bảy tệp ZIP bằng lệnh `python -m scripts.ticket_ci_stages raw stages-new.json` với raw là thư mục chứa các tệp gốc.

## Đối chiếu phụ lục E, F và G

Mục `synthetic` tách các ca bổ sung khỏi số liệu chính. Với Ledger, mỗi phương án có hai đề xuất. `cleanStatic` đếm số đề xuất qua sàng lọc. `verifiedRuns` đếm số lượt đã kiểm chứng trên cụm. Với Relay, ba phương án ở extra-peer và bốn phương án ở lost-port cho cùng nội dung chính sách trong từng ca. Chỉ có hai lượt triển khai. Chương trình đối chiếu mã băm của bản vá và kiểm tra từng quan hệ qua sáu bước, kể cả khi hoàn tác. Hai chiến lược đều thử chín kết nối mỗi ca Relay.

Với Qwen2.5-Coder, `coderStaticOnly` chỉ ghi dự đoán tĩnh. Hai đề xuất xử lý được sai lệch ban đầu nhưng cả bốn đều tạo thêm sai lệch. Không đề xuất nào được gửi đến Kubernetes.

Gói sử dụng dữ liệu đã xử lý. Chạy lại chương trình chỉ tính và kiểm tra số liệu, không tạo cụm hay gọi mô hình. Để đóng gói từ thư mục gốc của kho mã, chạy `python -m scripts.package_replay replay.zip` với tên tệp mới.
