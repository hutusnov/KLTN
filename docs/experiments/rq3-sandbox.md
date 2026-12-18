# RQ3 – Kiểm chứng bản vá trên ứng dụng nhiều dịch vụ

Trong 16 ca có sai lệch của vòng nhỏ đầu tiên, phương pháp theo quy tắc tạo được 10 đề xuất. Sáu ca còn lại được giữ trong [bảng kết quả gốc](rq3-rule-replay.json). Mỗi ứng dụng có bốn ca thiếu quyền và một ca thừa quyền có đề xuất. Bộ này dùng lại các ca phát triển, chưa phải tập đánh giá độc lập.

## Đã kiểm tra ngoại tuyến

Nhóm tách từng ứng dụng vào một không gian tên mới có nhãn netpolguard.io/purpose=remediation-sandbox. Mỗi ca giữ nguyên cấu hình dịch vụ, nhãn và số bản sao của ứng dụng quy mô nhỏ. Chỉ chuyển không gian tên trong tài nguyên, TAM và cấu hình đối chứng. Tập lệnh từ chối trường hợp có namespaceSelector hoặc còn tham chiếu tên cũ trong tài nguyên. Cụm ban đầu chạy đồng thời hai ứng dụng. Mỗi ca ở đây chỉ triển khai một ứng dụng, nên không dùng thời gian của bộ này để so sánh RQ2.

NP-Guard đọc 10 cấu hình nền, 10 cấu hình lỗi và 10 cấu hình sau sửa. Trên 20/21 quan hệ TeaStore và 27/27 quan hệ Online Boutique, cấu hình nền và cấu hình sau sửa đều khớp kỳ vọng. Mỗi cấu hình lỗi tái hiện đúng quan hệ và chiều sai lệch theo phân tích tĩnh. Quan hệ tự kết nối r008 của TeaStore cần kiểm tra trên cụm. [Bảng kê](rq3-sandbox.json) ghi mã băm đầu vào và đích sai lệch. Chưa có kết quả Kubernetes API hoặc thăm dò mới.

## Tạo lại bộ đầu vào

Từ thư mục gốc, đặt PYTHONPATH gồm src và thư mục hiện tại. Dùng gói gốc và tệp netpolicy khớp mã băm trong bảng kê. Thư mục đích phải mới.

~~~sh
python -m scripts.rq3_sandbox NetPolGuard-RQ3-rule-baseline-1812.zip /path/to/netpolicy sandbox
~~~

## Trình tự trên cụm thử nghiệm khi được cấp quyền

1. Chọn một ca, ví dụ sandbox/case00. Tạo mới namespace.json bằng kubectl create trên cụm dùng riêng. Dừng nếu không gian tên đã tồn tại. Triển khai base.json, chờ các Deployment sẵn sàng. Giữ lại phiên bản Kubernetes, CNI, cấu hình cụm, thời điểm và mã Git.
2. Dùng netpolguard probe với tam.json, controls.json, context và kubeconfig tường minh, --strategy full-matrix --attempts 3. Lưu vào measured/base. Chỉ tiếp tục nếu đủ mọi quan hệ, mã 0.
3. Áp dụng fault.json trong đúng không gian tên, lặp phép đo vào measured/fault. Yêu cầu mã 1 và đúng sai lệch trong bảng kê. Tạo đề xuất mới từ bằng chứng của cụm này bằng lệnh dưới đây. Không sửa tên không gian trong OAM cũ.

~~~sh
python -m scripts.bind_rq3_sandbox sandbox/case00 measured/base measured/fault proposal.json
~~~

4. Dùng netpolguard.remediation verify với proposal.json, tam.json, controls.json và thư mục kết quả mới. Bộ kiểm chứng đo lại lỗi, kiểm tra API, thay chính sách trong môi trường cô lập, đo toàn ma trận và hoàn tác về chính sách lỗi. Tệp candidate-reference.json chỉ dùng để đối chiếu. Không áp dụng trực tiếp.
5. Sau khi xác nhận hoàn tác, dùng restore.json để trả về chính sách nền ban đầu và thăm dò lại. Lưu riêng kết quả từng bước, kể cả khi có lỗi. Chỉ thu hồi không gian tên do chính lượt thử tạo sau khi xuất bằng chứng và kiểm tra lại UID. Không tính ca thiếu bằng chứng là thành công. Mọi đề xuất đều cần người phát triển xem xét.
