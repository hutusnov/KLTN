# Sử dụng NetPolGuard theo dự án

## Chạy thử ngoại tuyến

Dùng CPython 3.12 x64 trên Windows. Với gói ZIP, giải nén vào thư mục mới, mở PowerShell tại đó và chạy các lệnh sau.

~~~powershell
.\Install-Offline.cmd
.\.venv\Scripts\netpolguard.exe doctor
.\.venv\Scripts\netpolguard.exe test
Get-ChildItem reports -Recurse -Filter report.html
~~~

Mở report.html bằng trình duyệt. Tìm theo tên nguồn, đích, cổng và lọc theo phân loại. Bấm “Sơ đồ kết nối” để xem từng đường đi. Đây là hai quan hệ minh họa trong dữ liệu có sẵn. Không tạo Pod.

Khi chạy từ kho mã, cài phiên bản hiện tại bằng python -m pip install . trong môi trường riêng. Dùng netpolguard test -c examples/workspace/offline.yaml hoặc tạo cấu hình trong thư mục chưa có netpolguard.yaml.

~~~powershell
netpolguard init --tam examples/tam/minimal.yaml --oam examples/oam/match.json
netpolguard validate
netpolguard plan
netpolguard test
~~~

Các đường dẫn trong YAML được tính từ thư mục chứa cấu hình. Mỗi lần chạy tạo thư mục mới. Lệnh report nhận đường dẫn tới report.json và tạo report.html cạnh đó nếu chưa tồn tại. Khi đọc kết quả cũ, nên sao chép report.json sang thư mục khác trước khi dựng HTML.

## Khởi tạo cho ứng dụng mới

~~~powershell
netpolguard init -c lab.yaml --manifests examples/runtime/app.yaml --interactive
~~~

Chọn quan hệ dựa trên yêu cầu nghiệp vụ. Ví dụ với manifest trên, nhập w1 w4 8080 TCP allow rồi Enter hai lần để lưu. Đối chiếu lại tên workload trước khi xác nhận. Công cụ đọc Deployment dùng matchLabels và liệt kê các containerPort. Không có --interactive thì bản nháp chưa có quan hệ và cần bổ sung trước khi kiểm tra. Công cụ không sinh chính sách nền. Khi đã có TAM, dùng cấu hình mẫu runtime.yaml và sửa các đường dẫn.

## Kiểm tra cụm

~~~powershell
netpolguard plan -c examples/workspace/runtime.yaml
~~~

Ví dụ dự kiến ba Pod thăm dò và 18 lần thử chính theo số bản sao khai báo, chưa tính lưu lượng đối chứng. Để chạy thật cần ứng dụng, chính sách nền, dịch vụ đối chứng đã triển khai và cụm Cilium được phép thử nghiệm. Chỉ dùng cấu hình tin cậy. Trong bản sao runtime.yaml, đặt context chính xác, giới hạn namespaces và trỏ tới đúng controls, TAM, manifests. Tệp controls phải dùng đúng định danh của TAM. Bổ sung manifest đối chứng vào manifests để kiểm tra phạm vi, tránh dùng Pod đối chứng làm workload ứng dụng.

~~~powershell
netpolguard doctor --live -c lab.yaml
netpolguard test --live -c lab.yaml
~~~

Doctor kiểm tra API, số Pod Cilium sẵn sàng qua DaemonSet cilium trong kube-system và quyền get/list/create/delete Pod. Các kiểm tra này chưa xác nhận mọi điều kiện chạy. Test --live tạo tài nguyên thăm dò qua lệnh probe gốc. Thiếu --live thì chỉ đọc OAM đã lưu. Dùng validate hoặc plan để kiểm tra cấu hình cụm khi chưa có OAM.

Với chiến lược change-aware, đặt strategy, before, after và baseline-tam theo đầu vào của plan-probes. Giá trị selectionRule là namespace-endpoints-v1 cho S1 hoặc relation-endpoints-v1 cho S2. Mỗi trường before và after nhận một đường dẫn tới ảnh chụp cấu hình. Lệnh gốc vẫn hỗ trợ nhiều tệp và các tùy chọn nâng cao.

## Đọc kết quả và tích hợp CI

Mã thoát của test giữ nguyên quy ước của lệnh gốc. Mã 0 là đạt, 1 có sai lệch, 2 lỗi đầu vào, 3 chưa đủ bằng chứng hoặc quy trình chưa hoàn tất. Lệnh report chỉ cho biết việc xuất HTML có thành công hay không. Xem report.json, report.md và bằng chứng gốc để phân tích. Không lấy thời gian của lệnh test làm thời gian thăm dò RQ2 vì có thêm bước kiểm tra và hiển thị.

Sao chép examples/workspace/github-actions.yml vào .github/workflows trong kho nguồn đã cài đặt đầy đủ. Mẫu chỉ dùng dữ liệu minh họa ngoại tuyến. Muốn đánh giá ứng dụng thực, cần cung cấp OAM tương ứng hoặc dùng quy trình kiểm thử cụm đã được duyệt. Không đặt khóa truy cập trong YAML.
