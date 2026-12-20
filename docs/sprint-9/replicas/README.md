# 9.1 · Khi chỉ một bản sao API thay đổi quyền

## Câu hỏi nghiên cứu

Nếu bộ chọn của NetworkPolicy dùng nhãn gắn trực tiếp trên một Pod, phạm vi lập từ mẫu Deployment có còn bao phủ quan hệ bị lỗi không? Phân biệt ba bước gồm chọn quan hệ logic, xác định các Pod thực tế và đo TCP. Chọn được quan hệ chưa chứng minh rằng mọi bản sao đều tuân thủ TAM.

## Thiết kế

Ngày 20/12/2026, phát lại ba gói bằng chứng kind bằng [bộ kiểm tra](../../../scripts/audit_multinode.py) tại phiên bản 85db3903. Đối chiếu SHA-256 của ZIP, kết quả phát lại, thứ tự giai đoạn, định danh Pod, đối chứng và dọn tài nguyên. Tổng cộng 15 giai đoạn có mã chạy khác nhau, 90 lần thử chính và 450 phép đối chứng. Không tạo cụm mới.

- [Lượt 50627749355](https://github.com/hutusnov/KLTN/actions/runs/50627749355) thay đổi quyền trên cả hai bản sao API.
- [Lượt 50629282661](https://github.com/hutusnov/KLTN/actions/runs/50629282661) chỉ thay đổi quyền của bản sao B. Nhãn phân biệt hai bản sao nằm trên Pod.
- [Lượt 50630682402](https://github.com/hutusnov/KLTN/actions/runs/50630682402) lặp lại cấu hình thứ hai và kiểm tra phạm vi rỗng trước khi đo toàn ma trận.

Mỗi lượt có nền, thu hồi quyền frontend, khôi phục, mở thêm quyền outsider và khôi phục. Nguồn control cần giữ kết nối. Ba nguồn và hai đích tạo sáu cặp TCP mỗi giai đoạn. Trong chín giai đoạn nền hoặc khôi phục, tất cả cặp đều khớp.

## Kết quả phân tích ngoại tuyến

Giữ nguyên TAM và thay đổi chính sách của từng ca. Chỉ thay dữ liệu Pod cung cấp cho [hàm chọn quan hệ S2](../../../src/netpolguard/probe_planner/relation_pilot.py). Bảng ghi số quan hệ được chọn trong ba quan hệ, mỗi dòng cho cùng kết quả ở cả ca thiếu và thừa quyền.

| Bố trí | Chỉ Deployment | Đủ A và B | Chỉ A | Chỉ B | Danh sách API rỗng |
|---|---:|---:|---:|---:|---:|
| Hai bản sao đổi quyền | 3 | 3 | 3 | 3 | 3 |
| Chỉ B đổi quyền, hai lượt | 0 | 3 | 0 | 3 | 3 |

Khi chỉ B bị tác động, cả bốn lượt lỗi đều nằm ngoài kế hoạch chỉ đọc Deployment. Đo đầy đủ cho thấy A vẫn khớp, còn B chặn nhầm frontend hoặc cho phép nhầm outsider. Đây là hai dạng lỗi được lặp lại, không phải bốn lỗi độc lập.

Danh sách API rỗng kích hoạt missing-live-workload và chọn toàn bộ. Danh sách chỉ có A vẫn có phần tử nên riêng hàm lập kế hoạch không kích hoạt điều kiện này. Hai cột chỉ A và chỉ B là biến đổi ngoại tuyến để kiểm tra độ nhạy. [Bộ chạy](../../../src/netpolguard/runtime/runner.py) còn kiểm tra số Pod theo số bản sao yêu cầu. Chưa có bằng chứng hệ thống thật đã chấp nhận danh sách thiếu Pod.

## Điều quan sát được trên cụm

Ở lượt cuối, cờ --check-empty-scope phát hiện thiếu cả ba quan hệ trong hai ca. Mỗi lệnh dừng với mã 3, không phát sinh mẫu thăm dò, ba quan hệ đều chưa kiểm tra. Lệnh toàn ma trận tiếp theo trả mã 1 và phát hiện đúng chiều sai lệch.

| Ca | Kiểm tra phạm vi (giây) | Đo đầy đủ tiếp theo (giây) | Sai lệch ở B |
|---|---:|---:|---|
| blocked | 0,948 | 81,060 | frontend thiếu quyền |
| open | 1,047 | 77,959 | outsider thừa quyền |

Khi nhãn không có trong mẫu Deployment, cần đối chiếu với Pod trước khi sử dụng kế hoạch rỗng. Nếu phạm vi thực tế rộng hơn thì phải đo bổ sung. Hai thời gian kiểm tra chỉ mô tả lượt này. Không suy ra chi phí trung bình của CI, không gộp vào 180 cặp EC2.

## Tái lập và giới hạn

Từ thư mục gốc với Python 3.12 và phụ thuộc của dự án, chạy sáu kiểm thử, trong đó một kiểm thử dựng lại cả 30 kế hoạch từ [nhãn đã lưu](scope.json) và mẫu ứng dụng. Bước này không cần tài khoản AWS, Kubernetes hoặc mô hình ngôn ngữ.

~~~powershell
$env:PYTHONPATH = 'src;.'
python docs/sprint-9/replicas/test_replay.py
~~~

Để kiểm tra cả dữ liệu thô, tải ba ZIP gốc từ các lượt trên vào thư mục artifacts, đặt tên theo mẫu multi-50630682402.zip với đúng mã mỗi lượt. Chọn tệp đầu ra chưa tồn tại.

~~~powershell
python docs/sprint-9/replicas/replay.py artifacts replay-new.json
git diff --no-index --ignore-cr-at-eol docs/sprint-9/replicas/scope.json replay-new.json
~~~

[Mã phân tích](replay.py) yêu cầu đúng mã băm và đủ 15 giai đoạn. Khi artifact hết hạn, chỉ dùng bản lưu có cùng mã băm để phát lại toàn bộ. Kiểm thử ngoại tuyến không thay thế bằng chứng mạng. Xem [mô tả bố trí](../../experiments/multinode.md). Chưa khảo sát Pod thay thế giữa lượt hoặc tần suất xuất hiện nhãn riêng trong ứng dụng thực.
