# E3 – Phạm vi kiểm chứng cổng hồi quy

Hai phiên GitHub Actions đã lưu đều do người dùng khởi chạy. Chương trình [đối chiếu](../../scripts/audit_ci_history.py) kiểm tra SHA-256 gói mã và gói bằng chứng rồi tính lại phân loại từ TAM và OAM trong từng gói. [Kết quả](ci-history.json) ghi theo phiên, tách khỏi 180 cặp EC2.

| Phiên | Phạm vi | Thời gian bộ kiểm tra | Từ lúc chạy tới lần cập nhật cuối |
|---|---|---:|---:|
| [43217015148](https://github.com/hutusnov/KLTN/actions/runs/43217015148) | Kiểm tra tích hợp | 616,869 giây | 945 giây |
| [43598058782](https://github.com/hutusnov/KLTN/actions/runs/43598058782) | PR số 2, mã 95da5c7f | 628,470 giây | 907 giây |

Cột cuối lấy updated_at trừ run_started_at trên GitHub, chỉ là số đo gần đúng thời lượng quy trình. Hai lượt chưa đủ để ước lượng hiệu năng CI. Hồ sơ [43597964257](https://github.com/hutusnov/KLTN/actions/runs/43597964257) cho thấy bước kiểm tra mã PR thất bại và bước tạo môi trường được bỏ qua. Không tính đây là lỗi kết nối.

## Vì sao kiểm thử có mã 1 nhưng bộ kiểm tra đạt?

Mỗi phiên có ba cấu hình cố định. Từng cấu hình đo ba quan hệ với 18 lần thử chính. Trạng thái nền phải khớp cả ba quan hệ và trả mã 0. Ca blocked phải phát hiện thiếu quyền frontend tới api. Ca open phải phát hiện thừa quyền outsider tới api. Cả hai ca gây lỗi phải trả mã 1 và hai quan hệ còn lại phải khớp.

Trong bộ kiểm tra chức năng, phát hiện đúng hai lỗi cố ý là hành vi mong đợi. Kết quả đạt chỉ xác nhận phiên bản NetPolGuard đã xử lý đúng các mẫu. Nó không xác nhận mọi chính sách do PR thay đổi đều đạt. Với một cấu hình ứng dụng được kiểm tra trực tiếp, mã 1 vẫn báo sai lệch, mã 2 báo đầu vào không hợp lệ, mã 3 báo thiếu bằng chứng. Kế hoạch rỗng hoặc chỉ khớp một phần TAM không được báo đạt toàn bộ.

## Tách kết quả khắc phục

Hai phiên trên diễn ra trước thay đổi cổng PR. Từ phiên bản sửa trong nhánh này, bước chuẩn bị kiểm tra mã nguồn cho cả ba bộ nhưng chỉ bộ regression ghi trạng thái chờ và kết quả cổng hồi quy. Khi công bố kết quả, mã nguồn đã chạy phải trùng mã PR đang xét. Hai bộ remediation và remediation-model giữ bằng chứng riêng. Bản vá được xác minh không thể thay cho kết quả hồi quy. Việc kiểm tra ngoại tuyến dùng cùng tùy chọn --selection-rule để tái tạo kế hoạch S1 hoặc S2. OAM hiện chưa tự ràng buộc với mã băm cấu hình nên phải giữ kế hoạch và dữ liệu gốc.

Đã kiểm tra cục bộ logic công bố, các nhánh từ chối và cấu hình quy trình. Chưa chạy phiên GitHub Actions mới cho bản sửa. Đánh giá E3 còn cần ít nhất ba lần cho từng mẫu PR theo thiết kế, bao gồm lỗi đầu vào và lỗi hạ tầng. Phải báo riêng thời gian từng bước và trạng thái cuối. Không suy ra số đo trên cụm từ kiểm thử mô phỏng.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.audit_ci_history ../../KLTN/results ci-local.json
Compare-Object (Get-Content docs/experiments/ci-history.json) (Get-Content ci-local.json) -SyncWindow 0
python -m unittest discover -s tests -p test_pr_gate.py
python -m unittest discover -s tests -p test_ci_history.py
python -m unittest discover -s tests -p test_selector_cli.py
~~~

Lệnh đối chiếu cần thư mục cục bộ chứa hai phiên đã tải. Các bài kiểm thử dùng tệp trong kho và không gửi trạng thái lên GitHub.
