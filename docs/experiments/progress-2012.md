# NetPolGuard – báo cáo tiến độ ngày 20/12/2026

## Nội dung trình bày trong ba phút

NetPolGuard kiểm tra kết nối sau khi sửa chính sách mạng Kubernetes. Nhóm dùng ma trận TAM để khai báo quyền mong muốn, tạo Pod thăm dò TCP và so sánh kết quả thực tế trong OAM với TAM.

Khi nhóm xóa một quy tắc của TeaStore, cả 36 lần thử từ giao diện web đến dịch vụ xác thực đều bị chặn. Pod ngoài ứng dụng cũng bị chặn. Chỉ giao diện web bị báo thiếu quyền vì Pod ngoài vốn không được phép truy cập. [Ca thử](progress-1812.md)

**RQ1 – Phát hiện có đúng không?** TeaStore và Online Boutique có tổng cộng 16 ca gây lỗi và hai ca đối chứng. Lặp năm vòng ở hai quy mô cho 180 lượt toàn ma trận, gồm 40 lượt thừa quyền, 120 lượt thiếu quyền và 20 lượt không có sai lệch. Theo nhãn sơ bộ, Precision, Recall và F1 đều đạt 100%, tỷ lệ dương tính giả bằng 0%. Sai lệch chỉ tập trung ở bốn trong 48 quan hệ. [Phân tích tĩnh](rq1-replay.md#chính-sách-đối-chứng-có-ảnh-hưởng-đến-nhãn-rq1-không) dự đoán 4/18 ca đổi từ thiếu quyền sang thừa quyền nếu bỏ chính sách cho nguồn đối chứng. [Cách tính](rq1-replay.md) · [Kết quả theo ca](rq1-cases.json)

**RQ2 – Có thể giảm số lần thử đến đâu?** Nhóm so sánh toàn ma trận với hai cách thu hẹp phạm vi. S1 xét không gian tên bị ảnh hưởng. S2 xét cụ thể nguồn và đích. Các lượt S2 được đo riêng trên EC2 đơn nút.

| Quy mô | Pod TeaStore / Online Boutique | Cặp S2 đã đo | Số lượt S2 phát hiện sai lệch trên số lượt toàn ma trận phát hiện |
|---|---:|---:|---:|
| Nhỏ | 12 / 12 | 90/90 | 80/80 |
| Vừa | 32 / 30 | 18/90 | 16/16 |

Ở quy mô vừa, S2 giảm từ 8.514 xuống 432 phép thử chính. Tuy nhiên, cả 12 lượt đối chứng ở hai quy mô đều cần kiểm tra thêm vì S2 bỏ qua một số quan hệ. Nếu 10% lượt phát hiện lỗi ngay và 90% phải đo lại toàn ma trận, nhóm ước tính mỗi lượt quy mô vừa chậm hơn 54,51 giây trên TeaStore nhưng nhanh hơn 38,72 giây trên Online Boutique. Đây là giả định dựa trên một vòng đo. [Số liệu quan sát](s2-decisions.json) · [Phân tích chi phí](s2-coverage.md)

**Train Ticket trên kind.** Trong 16 cặp đo riêng, cả hai chiến lược ghi nhận cùng 14 lượt sai lệch trên bảy quan hệ. S2 giảm từ 202 xuống 42 lần thử. Trung vị mức giảm thời gian chạy lệnh là 52,42%. Bốn cặp đối chứng chưa đủ bằng chứng với S2. Nếu xác nhận lại bằng toàn ma trận, mức giảm tổng thời gian ước tính còn 27,74%. [Kết quả và cách tái lập](train-ticket-pilot.md#tái-lập-16-cặp-đo)

**Đo xác nhận tự động trên Train Ticket.** [Ba ca đo ở hai thứ tự](train-ticket-pilot.md#đảo-thứ-tự-kiểm-thử-có-xác-nhận-tự-động) cho cùng quyết định với toàn ma trận ở cả sáu cặp. Ca gây lỗi nhanh hơn 49–51%. Hai ca đối chứng phải đo lại toàn ma trận nên tổng thời gian sáu cặp tăng 5,31% dù số phép thử chính giảm từ 86 xuống 70. Một lượt lỗi tải ảnh trước khi đo được lưu riêng.

**RQ3 – Bản vá có sửa đúng lỗi không?** Trên hai ca có nhiều cảnh báo, Qwen3 và phương pháp dựa trên luật đều dự kiến giải quyết được năm cảnh báo trong TAM. Qwen3 gộp các nguồn vào một quy tắc, còn cách theo luật tách từng nguồn. [Tập quyền khai báo](rq3-group-grants.json) giống nhau ở cả hai ca. Nhóm đã cố định bốn đề xuất để thử riêng trên cụm cô lập. Chưa tính các đề xuất này là bản vá thành công. [Kiểm tra trước khi áp dụng](rq3-history.md)

## Đối chiếu với đề cương, mục 2, 3, 5, 8 và 9

| Mục tiêu | Bằng chứng hiện tại và việc còn lại |
|---|---|
| Biểu diễn yêu cầu và quan sát kết nối | Đã đo TeaStore, Online Boutique và bốn cấu hình rút gọn của [Train Ticket](train-ticket-pilot.md). Train Ticket bao phủ 27/216 quan hệ sau khi loại trùng. |
| Phát hiện hồi quy và tích hợp CI/CD | Đã chạy trên EC2 và kiểm tra [bố trí nhiều nút bằng kind](multinode.md). Còn [72 cặp S2 quy mô vừa](s2-medium-completion.json). Cần tách thời gian triển khai ứng dụng, thăm dò và toàn quy trình khi so sánh. |
| Bộ chuẩn có nhãn | Đã [đối chiếu nguồn gốc các dạng lỗi](rq1-selector-transfer.md). Hai thành viên cần rà soát nhãn độc lập và xử lý bất đồng trước khi chốt RQ1. |
| Giải thích và đề xuất bản vá | Cần đánh giá riêng chất lượng giải thích, kiểm tra Kubernetes chấp nhận bản vá, đo lại lỗi mục tiêu, tìm sai lệch mới và hoàn tác. Quyết định CI vẫn dựa trên kết quả thăm dò. |

**Cần trao đổi với giảng viên.** Đề cương dự kiến cụm NC Cloud gồm một nút điều khiển và ba nút làm việc, với quy mô lớn từ 50 đến 80 Pod ứng dụng. Các nút kind trên cùng máy dùng chung tài nguyên. Nếu NC Cloud tiếp tục chưa khả dụng, nhóm có thể dùng hạ tầng thay thế nào cho phép đo chính thức và cần giữ cố định các thông số nào để kết quả có thể so sánh?

**Kiểm tra khả năng tái lập.** Tại phiên bản `2673d30e`, lệnh `python -m unittest discover -s tests` trên bản Git sạch chạy thành công 721 kiểm thử trong 323,909 giây. Phân tích lại 16 thư mục trial sau giải nén cho kết quả trùng tệp tổng hợp. Số kiểm thử phần mềm được tính riêng với số ca thực nghiệm.

### RQ1 bổ sung · Ảnh hưởng của chính sách đối chứng

Khi chuyển quy tắc đối chứng vào chính sách ứng dụng, bốn ca trên TeaStore và Online Boutique đều ghi nhận thừa quyền đúng dự đoán của biến thể. Cả hai chiến lược tìm thấy cùng sai lệch. Một lần gián đoạn trước thăm dò được lưu riêng. Đây là kết quả đơn nút trên kind, tách khỏi 180 cặp EC2. [Bảng kết quả và cách tái lập](rq1-replay.md#kiểm-chứng-ảnh-hưởng-của-chính-sách-đối-chứng-trên-cụm-đơn-nút).

**Đo ghép cặp bổ sung.** Khi giữ nguyên các Pod trong từng ca, cả bốn ca đã chọn đều chuyển từ thiếu quyền sang thừa quyền theo cách bố trí quy tắc đối chứng. Nhãn cần gắn với bộ chính sách đầy đủ, kể cả chính sách phụ trợ. [Bảng 4 cặp và 28 giai đoạn](rq1-replay.md#so-sánh-ghép-cặp-trên-cùng-các-pod).

**RQ2 khi cần xác nhận.** Ước tính từ 90 cặp nhỏ và 18 cặp vừa, trung vị mức giảm thời gian chạy lệnh lần lượt là 78,78% và 84,49%. Riêng 12 ca đối chứng đều chậm hơn do phải kiểm tra toàn ma trận. Đây là mô hình từ hai lệnh đo riêng trên EC2. [Cách tính và giới hạn](s2-coverage.md#chi-phí-xác-nhận-theo-từng-cặp).

**RQ3, đối chiếu bằng NP-Guard.** Trên bốn bản vá, cả hai cách sửa đều được dự đoán khôi phục 4/4 sai lệch mục tiêu có thể đối chiếu, nhưng vẫn chặn 13/13 kết nối bổ sung cùng phạm vi. Hai quan hệ cùng Deployment bị loại khỏi so sánh. [Kết quả phân tích tĩnh và giới hạn](rq3-sandbox.md#đối-chiếu-tĩnh-bốn-bản-vá-theo-nhóm-sai-lệch).

**Xác nhận toàn ma trận trên kind.** [Bốn lượt trên một hoặc hai không gian tên](rq2-synthetic.md#xác-nhận-khi-danh-tính-cilium-ổn-định) cho hai kết quả đạt và hai lần phát hiện sai lệch ngoài phần S2 đã đo. Kiểm tra danh tính Cilium giữa hai lượt từ chối cả tám trường hợp thay đổi giả lập ngoại tuyến.

**E3 trên ba cụm kind.** Cả ba lượt đều phân biệt đúng cấu hình nền, thừa quyền, thiếu quyền, TAM sai và ứng dụng chưa sẵn sàng. Sau khôi phục, cả ba quan hệ đều khớp. [216 lần thử và thời gian từng bước](ci-history.md#năm-tình-huống-trên-ba-cụm-tạm) thuộc kiểm tra lệnh trên GitHub Actions. Loạt này chưa gửi trạng thái lên PR.
