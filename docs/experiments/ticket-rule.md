# Train Ticket – kiểm chứng bản vá theo quy tắc

[Lượt 50491173750](https://github.com/hutusnov/KLTN/actions/runs/50491173750), phiên bản `ffdd0d89`. Phép thử phương pháp đối chứng của RQ3 sử dụng chính sách lỗi đã biết qua phần thay đổi giữa hai cấu hình. Không đánh giá khả năng tự tìm nguyên nhân.

| Ca | Lỗi trước sửa và sau hoàn tác | Khớp sau sửa | Thời gian thăm dò sau sửa |
|---|---|---:|---:|
| config | r023 thiếu quyền | 6/6 | 38,12 giây |
| station | r199 thừa quyền | 6/6 | 48,60 giây |
| peer-mismatch | r110 thiếu quyền | 13/13 | 82,23 giây |
| extra-peer | r150 thừa quyền | 13/13 | 75,48 giây |

Mỗi ca chạy một lần trên một cụm kind một nút riêng với Kubernetes 1.33.0 và Cilium 1.18.3. Hai ca cơ sở dữ liệu dùng bốn Pod ứng dụng, hai ca dịch vụ dùng sáu Pod ứng dụng. Mỗi thành phần có một bản sao. Mỗi cụm có thêm ba Pod hỗ trợ. Mỗi quan hệ thử TCP một lần, thời hạn một giây, chờ sẵn sàng tối đa 240 giây và kiểm tra mỗi hai giây. Giới hạn CPU mỗi Pod thăm dò là 1000m.

Nhóm đo toàn ma trận trước chính sách, ở cấu hình cơ sở, khi gây lỗi, sau sửa, sau hoàn tác và khi trả về cấu hình cơ sở. Tổng cộng có 24 lượt đo với 228 lần thử chính, chưa tính lưu lượng đối chứng. Thời gian trong bảng chỉ gồm lệnh thăm dò sau sửa.

Từ tám OAM toàn ma trận của [các lượt đo trước](train-ticket-pilot.md), sáu lượt có sai lệch tạo ra bốn bản vá phân biệt. Hai lượt đối chứng không tạo đề xuất. Trên cụm mới, bộ quy tắc tạo lại bản vá từ OAM mới và chỉ thực hiện nếu mã băm nội dung trùng với đề xuất đã lưu. Cả bốn tệp YAML đọc lại đúng nội dung, Kubernetes chấp nhận chính sách, lỗi đích biến mất và không phát sinh sai lệch trong TAM con. Hoàn tác tái hiện đúng lỗi ban đầu. Khi trả về cấu hình cơ sở, mọi quan hệ đã khai báo đều khớp.

## Giới hạn

Hai bản vá thu hồi quyền của nguồn ngoài trùng với chính sách cơ sở. Hai bản vá cấp lại quyền chỉ khôi phục quan hệ đích. Trên cấu hình đủ 68 thành phần, NP-Guard dự đoán cả bốn bản vá khớp 216 quan hệ. Tuy nhiên, so với cấu hình cơ sở, ca config còn thiếu 65 quyền ngoài TAM và peer-mismatch còn thiếu 66 quyền ngoài TAM. Các quyền này đã mất khi gây lỗi. Không phát hiện quyền bị mất thêm hoặc cấp thêm do bản vá trong đối chiếu tĩnh. Chưa xác định các quyền ngoài TAM có cần thiết cho nghiệp vụ hay không.

Kết quả trên cụm chỉ áp dụng cho hai tập 6 và 13 quan hệ. Bốn ca đã chọn trước đều nằm trong phạm vi bộ quy tắc hỗ trợ. Không dùng kết quả này làm tỷ lệ thành công của mô hình hoặc tỷ lệ khắc phục chung.

## Tái lập

- [Phân tích ngoại tuyến](ticket-rule-replay.json) dùng `python -m scripts.ticket_rule_replay` với các đối số như lệnh `scripts.ticket_projection` trong [hướng dẫn Train Ticket](train-ticket-pilot.md), chọn thư mục đầu ra mới.
- [Kết quả trên cụm](ticket-rule-runtime.json) được dựng lại từ gói bằng chứng. Chạy từ gốc kho mã với PYTHONPATH gồm src và thư mục gốc. Thay các đường dẫn bằng vị trí giải nén tương ứng.

```sh
python -m scripts.audit_ticket_rule config/trial station/trial peer-mismatch/trial extra-peer/trial replay.json
```

SHA-256 của các gói gốc

- config `c1908a65a2f19d3a39e3a4b80b4cf73bdc59584d75b210200f9b85fd2bb69c82`
- station `01b46749306ba863e6697325020f8ad6f48bf9a677962d75ef058676429562aa`
- peer-mismatch `c747dfea3f3adb4f7ef7514081725a1b86f0cb57da966692b7b856cbcd4376a7`
- extra-peer `f6f62731cd4c583f04be4095167503e076c3fdd56069d37cd4043ed3f8e0cd72`

## Kiểm tra ngoại tuyến trước khi thử bản vá

Bốn đầu vào lấy từ lần chạy 50491173750. Mỗi ca dùng cùng TAM, OAM trước sửa, chính sách lỗi và quan hệ đích như khi thử bản vá theo quy tắc. Chưa chạy mô hình trên bộ này. Chỉ dùng tệp trong `requests/` làm đầu vào.

Đối chứng âm được tạo thủ công bằng cách đặt `spec.ingress: []` trên chính sách lỗi. Cả bốn đều qua kiểm tra ban đầu dựa trên nhãn khai báo. Khi xét nhãn Pod trong bằng chứng, bộ lọc bổ sung loại cả bốn. NP-Guard dự đoán cùng các quan hệ thiếu quyền trên phần ứng dụng đã thử.

| Ca | Quan hệ ban đầu | Dự đoán sau khi bỏ các quy tắc cho phép |
|---|---|---|
| config | r023 thiếu quyền | Vẫn thiếu quyền r023 |
| peer-mismatch | r110 thiếu quyền | Vẫn thiếu quyền r110 |
| station | r199 thừa quyền | Hết thừa quyền nhưng mất kết nối r089 |
| extra-peer | r150 thừa quyền | Hết thừa quyền nhưng mất kết nối r110 |

Bốn bản vá theo quy tắc đều qua bộ lọc. Kết quả chạy thật của chúng được ghi riêng trong `ticket-rule-runtime.json`. Các đối chứng âm chưa được áp dụng lên cụm. Sự thống nhất giữa hai phép phân tích chỉ là kiểm tra chéo trong phạm vi TAM, chưa chứng minh độ chính xác trên các bản vá khác.

Tái lập từ thư mục giải nén chứa bốn thư mục ca thử, với `PYTHONPATH` gồm `src` và thư mục gốc kho mã. Dùng thư mục đầu ra mới và tệp thực thi đúng SHA-256 trong `npguard-ticket.json`.

```text
python -m scripts.ticket_model_inputs <thu-muc-50491173750> <dau-ra-moi> --npguard <netpolicy.exe>
```

Đối chiếu `checks.json` và `negative-controls.json` với `ticket-model-checks.json` và `ticket-negative-controls.json`. Lệnh trên không gọi mô hình hay thay đổi cụm.

### Sàng lọc một đề xuất bằng dữ liệu quan sát

Lệnh `screen` dùng chung cho đề xuất theo quy tắc và đề xuất đã nhập từ mô hình. Ví dụ với ca station, đặt thư mục làm việc tại gốc kho mã và thay đường dẫn gói đã giải nén. Dùng thư mục kết quả mới.

```powershell
$env:PYTHONPATH = 'src;.'
$t = 'path/to/50491173750/station/trial'
$r = "$t/reference/synthetic"
python -m netpolguard.remediation screen --tam "$t/tam.json" --oam "$r/oam.json" --evidence "$r/evidence.json" --proposal "$t/proposal.json" --output screen-station
```

Chương trình dựng lại OAM từ dữ liệu thăm dò và đối chiếu với OAM dùng để tạo đề xuất. Tiếp theo, chương trình dùng nhãn Pod và các chính sách tại thời điểm đo để tái hiện sai lệch ban đầu. Bước cuối chỉ thay chính sách đích trong bộ nhớ và kiểm tra lại toàn bộ TAM. Phép kiểm tra yêu cầu mô hình tái hiện đủ các sai lệch của toàn ma trận, các bản sao cùng nhãn và chính sách nằm trong phạm vi bộ phân tích hỗ trợ.

- Mã 0 và `prepared-unverified` cho phép chuyển sang bước thử nghiệm cô lập. Chưa có kết luận bản vá hoạt động trên cụm.
- Mã 2 biểu thị đề xuất bị loại hoặc dữ liệu không đủ điều kiện. Khi có `screen.json`, trường `unresolved` cho biết lỗi đích còn tồn tại hay không. Các trường `remainingAlerts` và `resolvedAlerts` lần lượt liệt kê lỗi cũ còn lại và lỗi dự đoán đã được sửa. Trường `newAlerts` liệt kê các sai lệch mới dự đoán. Nếu đầu vào bị từ chối trước khi tạo tệp, xem thông báo trên đầu ra chuẩn.

Đã chạy lệnh trên bốn bản vá theo quy tắc và bốn đối chứng âm từ cùng dữ liệu. Cả tám kết quả trùng bảng trên. Lệnh tạo bộ đầu vào ở mục trước cũng kiểm tra lại cả tám trường hợp. Đây là phép kiểm tra tính nhất quán, không tăng số ca độc lập. Việc đối chiếu mã băm không xác thực nguồn gốc dữ liệu. Cần dùng gói bằng chứng đáng tin cậy và kiểm chứng lại bằng thăm dò trước khi duyệt bản vá.
