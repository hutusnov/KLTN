# RQ3 – Kiểm chứng bản vá trên ứng dụng nhiều dịch vụ

Trong 16 ca có sai lệch của vòng nhỏ đầu tiên, phương pháp theo quy tắc tạo được 10 đề xuất. Sáu ca còn lại được giữ trong [bảng kết quả gốc](rq3-rule-replay.json). Mỗi ứng dụng có bốn ca thiếu quyền và một ca thừa quyền có đề xuất. Bộ này dùng lại các ca phát triển, chưa phải tập đánh giá độc lập.

## Đã kiểm tra ngoại tuyến

Nhóm tách từng ứng dụng vào một không gian tên mới có nhãn netpolguard.io/purpose=remediation-sandbox. Mỗi ca giữ nguyên cấu hình dịch vụ, nhãn và số bản sao của ứng dụng quy mô nhỏ. Chỉ chuyển không gian tên trong tài nguyên, TAM và cấu hình đối chứng. Tập lệnh từ chối trường hợp có namespaceSelector hoặc còn tham chiếu tên cũ trong tài nguyên. Cụm ban đầu chạy đồng thời hai ứng dụng. Mỗi ca ở đây chỉ triển khai một ứng dụng, nên không dùng thời gian của bộ này để so sánh RQ2.

NP-Guard đọc 10 cấu hình nền, 10 cấu hình lỗi và 10 cấu hình sau sửa. Trên 20/21 quan hệ TeaStore và 27/27 quan hệ Online Boutique, cấu hình nền và cấu hình sau sửa đều khớp kỳ vọng. Mỗi cấu hình lỗi tái hiện đúng quan hệ và chiều sai lệch theo phân tích tĩnh. Quan hệ tự kết nối r008 của TeaStore cần kiểm tra trên cụm. [Bảng kê](rq3-sandbox.json) ghi mã băm đầu vào và đích sai lệch. Phần phân tích tĩnh này chưa kiểm chứng bản vá trên cụm.

## Tạo lại bộ đầu vào

Từ thư mục gốc, đặt PYTHONPATH gồm src và thư mục hiện tại. Dùng gói gốc và tệp netpolicy khớp mã băm trong bảng kê. Thư mục đích phải mới.

~~~sh
python -m scripts.rq3_sandbox NetPolGuard-RQ3-rule-baseline-1812.zip /path/to/netpolicy sandbox
~~~

## Tạo đầu vào cho lượt đo mới

Khi chỉ cần triển khai và đo, chạy từ mã nguồn với thư mục đích mới. Ví dụ sau tạo ca mất quy tắc của TeaStore và ca thêm nguồn của Online Boutique.

~~~sh
python -m scripts.prepare_rq3_trial sandbox case00 case06
~~~

Mỗi thư mục gồm namespace.json, base.json, controls.json, tam.json, fault.json và restore.json. Chương trình kiểm tra mã băm TAM, chính sách lỗi, tài nguyên nền và cấu hình đối chứng trước khi ghi. Chính sách khôi phục lấy từ bộ nền. Không cung cấp bản vá tham chiếu hoặc OAM cũ cho bước tạo đề xuất. Bước bind bên dưới vẫn yêu cầu đo lại trên cụm và kiểm tra đề xuất với mã băm đã chốt. Việc dựng lại đầu vào chưa xác minh hiệu quả sửa lỗi.

## Trình tự trên cụm thử nghiệm khi được cấp quyền

1. Chọn một ca, ví dụ sandbox/case00. Tạo mới namespace.json bằng kubectl create trên cụm dùng riêng. Dừng nếu không gian tên đã tồn tại. Triển khai base.json, chờ các Deployment sẵn sàng. Giữ lại phiên bản Kubernetes, CNI, cấu hình cụm, thời điểm và mã Git.
2. Dùng netpolguard probe với tam.json, controls.json, context và kubeconfig tường minh, --strategy full-matrix --attempts 3. Lưu vào measured/base. Chỉ tiếp tục nếu đủ mọi quan hệ, mã 0.
3. Áp dụng fault.json trong đúng không gian tên, lặp phép đo vào measured/fault. Yêu cầu mã 1 và đúng sai lệch trong bảng kê. Tạo đề xuất mới từ bằng chứng của cụm này bằng lệnh dưới đây. Không sửa tên không gian trong OAM cũ.

~~~sh
python -m scripts.bind_rq3_sandbox sandbox/case00 measured/base measured/fault proposal.json
~~~

4. Dùng netpolguard.remediation verify với proposal.json, tam.json, controls.json và thư mục kết quả mới. Bộ kiểm chứng đo lại lỗi, kiểm tra API, thay chính sách trong môi trường cô lập, đo toàn ma trận và hoàn tác về chính sách lỗi. Tệp candidate-reference.json chỉ dùng để đối chiếu. Không áp dụng trực tiếp.
5. Sau khi xác nhận hoàn tác, dùng restore.json để trả về chính sách nền ban đầu và thăm dò lại. Lưu riêng kết quả từng bước, kể cả khi có lỗi. Chỉ thu hồi không gian tên do chính lượt thử tạo sau khi xuất bằng chứng và kiểm tra lại UID. Không tính ca thiếu bằng chứng là thành công. Mọi đề xuất đều cần người phát triển xem xét.

## Đối chiếu chính sách thực đo trước khi tạo đề xuất

Cùng một kết quả thiếu quyền có thể xuất hiện khi xóa quy tắc hoặc khai báo sai cổng. Vì vậy, sau khi phát lại hai ma trận, bind_rq3_sandbox kiểm tra thêm mã băm bộ tài nguyên nền và cấu hình đối chứng trong [bảng kê](rq3-sandbox.json). Trong cả hai lượt, toàn bộ NetworkPolicy ghi ở policySnapshot phải khớp cấu hình dự kiến, kể cả các chính sách hỗ trợ. Chỉ thay đúng chính sách trong fault.json ở lượt lỗi. Tập lệnh cho phép Kubernetes lược bỏ danh sách ingress rỗng với chính sách chỉ áp dụng Ingress.

Dùng cụm riêng, không có NetworkPolicy ngoài bộ thử. Mỗi ca TeaStore có chín chính sách, mỗi ca Online Boutique có 13. Hai lượt phải giữ nguyên danh sách Pod ứng dụng, Pod đối chứng, cấu hình đối chứng và thiết lập thăm dò. Không gian tên phải mang nhãn netpolguard.io/purpose=remediation-sandbox. Nếu Pod được tạo lại giữa hai lượt, lưu kết quả gián đoạn riêng và đo lại từ nền.

Ngày 18/12/2026, nhóm đối chiếu hồi cứu baseline2 và full-matrix của mười ca nguồn trong vòng nhỏ đầu tiên. Hai ứng dụng khi đó cùng chạy trên cụm. Cả mười cặp khớp tập chính sách dự kiến và giữ nguyên bốn trường originalInventory, controlInventory, controlConfig, effectiveConfig. Các lượt gốc dùng một lần thử, chưa đáp ứng quy trình ba lần thử trong không gian tên cô lập. Chưa tính thêm bản vá thành công.

Gói NetPolGuard-RQ3-Sandbox-10-bound.zip có SHA-256 `ebea31584f94b894422375980d20e66ef5c05f2d4f761e9608d40f8d42bafaf2`. So với gói trước, bảng kê bổ sung hai mã băm cho mỗi ca. Mười bộ tài nguyên nền, TAM, cấu hình đối chứng, chính sách lỗi và chính sách khôi phục giữ nguyên. Tạo lại theo lệnh ở đầu tài liệu và chạy `python -m unittest discover -s tests -p "test_rq3*.py"`.

## Lượt đo bị gián đoạn trên TeaStore

[Lượt 50306818592](https://github.com/hutusnov/KLTN/actions/runs/50306818592) ngày 18/12/2026, commit 88e93bcd21f5a1d90041b8f2c096ddb5067d05d2, chạy case00 trên GitHub Actions với cụm kind một nút. Đây là phép đo theo quy tắc. Cấu hình gồm 12 Pod TeaStore, ba Pod hỗ trợ, 12 Pod thăm dò tạm, giới hạn CPU 100m cho mỗi Pod thăm dò. Thời hạn kết nối hai giây, khoảng nghỉ một giây, ba lần thử cho mỗi cặp.

Đã dựng lại OAM nền từ dữ liệu thô. Cả 21 quan hệ khớp, 56 cặp điểm cuối tạo 168 lần thử chính. Thời gian ghi trong evidence.json là 1.550,61 giây, trong đó cửa sổ thăm dò chiếm 1.488,07 giây. Workflow bị hủy sau 45 phút khi đo chính sách lỗi. Thư mục fault chỉ có kế hoạch. Nhật ký có lệnh khôi phục nhưng thiếu OAM cuối. Bước dọn cụm thành công. Không tính lượt này vào số bản vá được đề xuất hoặc kiểm chứng.

Tệp NetPolGuard-rq3-50306818592.zip có SHA-256 032d3e10f6f01b4670842fbe0b3149a7c5d0a3b1ab8e12bfbca623ebfc5f0069. Sau khi giải nén vào thư mục trial, đối chiếu riêng bước nền.

~~~sh
python -c "from pathlib import Path; from scripts.bind_rq3_sandbox import read,replay; p=Path('trial'); print(replay(read(p/'input/case00/tam.json'),p/'base'))"
~~~

Workflow thủ công tách bước lưu nền, giữ ba lần thử, tăng thời hạn mỗi lần xác minh lên 2.700 giây vì cấu hình cũ 900 giây ngắn hơn phép đo nền. Giới hạn mới là 210 phút cho cả sáu lần đo và chuẩn bị cụm. Chưa chạy lại với giới hạn mới. Khi có đầy đủ dữ liệu, chạy `python -m scripts.audit_rq3_trial trial case00` để đối chiếu cả sáu giai đoạn. Không ghép kết quả nền này với dữ liệu của cụm khác.
