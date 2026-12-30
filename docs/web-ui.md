# NetPolGuard Workbench

Giao diện cục bộ cho người quản lý chính sách và người duyệt kết quả. Giao diện gọi lệnh của NetPolGuard, giữ nguyên mã thoát từ CLI. Các thao tác Web UI lưu vào thư mục riêng, mặc định ở `~/.netpolguard/ui`. Chưa có cơ chế phân quyền nhiều người dùng.

## Mở giao diện

Bản Windows x64 đi kèm bộ cài ngoại tuyến cần CPython 3.12 có venv và pip. Giải nén vào thư mục có quyền ghi rồi mở `Mo-Web-UI.cmd`. Lần đầu, chương trình tạo môi trường riêng, kiểm tra mã băm các gói phụ thuộc và cài đặt. Giữ cửa sổ lệnh trong lúc sử dụng. Dừng bằng Ctrl+C khi đã kết thúc kiểm thử. Để chạy từ kho mã, dùng môi trường Python riêng đã cài đặt dự án theo [hướng dẫn CLI](install-cli.md).

~~~powershell
netpolguard ui
~~~

Mặc định trình duyệt mở http://127.0.0.1:8080. Có thể dùng `--port 8741` để đổi cổng, `--no-browser` để không tự mở hoặc `--data-dir` để chọn thư mục lưu riêng. Không dùng thư mục của thí nghiệm gốc.

## Demo ba phút

1. Mở **Shop Demo**. Khi chưa có lịch sử, giao diện chạy một lượt ngoại tuyến bằng ví dụ tổng hợp. Có tám quan hệ, sáu khớp, một thừa và một thiếu quyền. Đây là ví dụ giao diện, không thuộc bộ đo của khóa luận.
2. Chọn đường màu cam từ frontend đến payments qua TCP 8081. TAM yêu cầu từ chối nhưng OAM ghi nhận kết nối thành công. Mở **Bằng chứng** để xem từng lần thử. Chọn đường màu đỏ từ checkout đến payments để xem chiều sai lệch ngược lại.
3. Chọn **Khắc phục**, xem chính sách Ingress, bấm **Đề xuất bản vá**. Xem phần YAML thêm hoặc xóa và tải bản nháp. Mỗi đề xuất xử lý một quan hệ, có thể còn lỗi ở quan hệ khác. Cần thử lại toàn TAM trong môi trường cô lập và được người phụ trách phê duyệt.
4. Trong **Kiểm thử**, chọn S2, lập kế hoạch rồi phát lại OAM. Chỉ hai quan hệ được chọn trong ví dụ. Sáu quan hệ chưa đo được ghi riêng. So sánh phân loại với lượt toàn ma trận trong **Lịch sử**. Mỗi chiến lược của Shop Demo có OAM minh họa riêng.

## Dùng với ứng dụng khác

### Tạo dự án trong năm bước

1. Mở **Dự án**. Chọn **Thư viện mẫu** để chạy ngoại tuyến, tải TAM và OAM hoặc sao chép TAM. Nếu đã có tệp riêng, chọn **Nhập TAM / OAM**. Nếu mới có cấu hình ứng dụng, chọn **Từ manifest** và tải lên các Deployment, Service hoặc NetworkPolicy. Chỉ dùng tệp đã loại bỏ thông tin nhạy cảm.
2. Xem lại namespace, nhãn và cổng đích. Bộ đọc hỗ trợ Deployment có bộ chọn matchLabels đơn giản. Deployment dùng matchExpressions bị bỏ qua. Service được ghép theo nhãn Pod trong cùng namespace. Nếu Service mở cổng 80 và chuyển đến cổng 8080 trên Pod, hãy kiểm tra cổng 8080.
3. Chọn **Khai báo quyền → Thêm quan hệ**. Chọn nguồn, đích, giao thức, cổng và quyền. Nếu có đúng một cổng gợi ý cho giao thức đó, bảng điền sẵn cổng. Khi đổi đích hoặc giao thức, kiểm tra lại cổng. Người dùng quyết định quyền theo yêu cầu nghiệp vụ.
4. Chọn **Kiểm tra**. Sửa ô báo lỗi, xuất YAML hoặc lưu bản mới. Nếu cần phát lại, gắn OAM tương ứng. Việc sao chép TAM không mang theo OAM hay chính sách cũ.
5. Chọn **Lập kế hoạch** nếu mới có TAM. Chọn **Phát lại OAM** nếu đã có dữ liệu đo. Để đo thật, trỏ trường tam trong cấu hình cụm tới tệp đã xuất rồi mở lại với `--live-config`. Khi đó công cụ tự tạo OAM.

### Đọc cấu hình từ cụm

Chạy `netpolguard ui --discover-context ten-cum --namespace ten-ung-dung`. Với bản Windows, thay `netpolguard ui` bằng `.\Mo-Web-UI.cmd`. Có thể lặp `--namespace`. Trong **Đọc từ cụm**, nhập lại context để xác nhận. Chế độ này cần kubectl và quyền liệt kê Deployment, Service, NetworkPolicy trong từng namespace. Công cụ chỉ lấy thông tin phục vụ khai báo, không tạo Pod và không tự quyết định quyền. Dùng riêng `--live-config` khi đo.

### Phạm vi dữ liệu mẫu

Minimal (2 quan hệ) và Shop Demo (8) minh họa cách đọc kết quả. TeaStore (21) và Online Boutique (27) sử dụng các bản phát lại từ lượt nền S4. AWS Runtime Lab (3) và Amazon EKS (4) minh họa thiếu quyền. Các bản phát lại đã thay thông tin nhận dạng hạ tầng và chỉ dùng cho hướng dẫn. Mẫu kết hợp hai ứng dụng (48) chỉ cung cấp TAM để lập kế hoạch. Hai lượt đo riêng không chứng minh hai ứng dụng đã được đo đồng thời.

### Đọc kết quả

- Khi dùng S1 hoặc S2 ngoại tuyến, cung cấp TAM gốc, hai ảnh cấu hình trước và sau cùng OAM có chiến lược và phạm vi tương thích. Biểu mẫu nhận một tài nguyên hoặc danh sách tài nguyên mỗi ảnh. Chỉ dùng dữ liệu tin cậy. Kiểm tra nguồn OAM vì mã băm TAM không ràng buộc toàn bộ lịch sử thay đổi manifest.
- S1 chọn theo không gian tên. S2 xét phạm vi các quan hệ có thể bị ảnh hưởng. Cả hai là phương pháp ước lượng. Số quan hệ chưa đo và chưa kết luận cần được đọc cùng mã thoát. Khi nghi ngờ thiếu đầu vào, kiểm tra toàn ma trận.
- **Kết quả** cho phép tìm theo nguồn, đích, cổng và lọc theo kết luận. Chọn dòng để xem các lần thử và tải dữ liệu. Mã 0 là đạt, 1 có sai lệch, 2 lỗi đầu vào, 3 chưa đủ bằng chứng hoặc lỗi điều phối. Mã 1 vẫn có thể đi kèm quan hệ chưa đo.
- **Khắc phục** gọi propose_rule trên TAM và OAM của lượt đang xem. Nhập đúng chính sách tại thời điểm đo. Cần đủ bằng chứng trên toàn TAM. Chỉ hỗ trợ tập con chính sách Ingress cùng namespace với bộ chọn phù hợp. Mặc định chỉ dùng quy tắc. Có thể bật mô hình cục bộ theo hướng dẫn phía dưới. Web UI không áp dụng bản vá hoặc thay đổi quyết định CI.

## Cụm thử nghiệm được phép sử dụng

Cài kubectl và chuẩn bị ứng dụng, chính sách, điểm đối chứng cùng quyền cần thiết theo [quy trình dự án](workspace-cli.md). Tạo bản sao cấu hình runtime.yaml, khai báo context, danh sách namespace, giới hạn thăm dò và đường dẫn tuyệt đối hoặc tương đối theo tệp cấu hình. Không gửi kubeconfig, khóa hoặc token qua biểu mẫu.

~~~powershell
netpolguard ui --live-config lab.yaml --port 8741
~~~

Chọn dự án Kubernetes trên thanh trái. Chiến lược và phạm vi được đọc từ cấu hình được chỉ định khi khởi động. Để thay đổi, dừng máy chủ khi lượt đo đã hoàn tất và khởi động lại với tệp mới. Chọn **Chẩn đoán** và **Lập kế hoạch**, kiểm tra đúng cụm và nhập lại context trước khi đo. Thao tác đo tạo Pod tạm và phát sinh lưu lượng thực. Không đóng máy chủ giữa lượt. Kiểm tra báo cáo thu hồi nếu quy trình không hoàn tất.

Máy chủ chỉ lắng nghe trên 127.0.0.1. Không chuyển tiếp cổng ra mạng hoặc đặt sau proxy. Dữ liệu lưu cục bộ có thể chứa IP, tên Pod và nhật ký. Chỉ chia sẻ bản đã rà soát. Giao diện dùng cổng nội bộ, kiểm tra Host, Origin và mã phiên, không cách ly được tiến trình độc hại chạy cùng người dùng trên máy.

## Đối chiếu

Chạy `python -m unittest discover -s tests -p "test_web_ui*.py" -v`. Bộ thử kiểm tra hợp đồng HTTP, ba chiến lược ngoại tuyến, mã thoát 0/1/2/3, tải bằng chứng, chặn đề xuất thiếu dữ liệu và xác nhận chạy thật. Xem [kết quả thử nghiệm](experiments/web-ui-parity.md).


## Đo từ TAM vừa khai báo trên giao diện

Tính năng này dành cho cụm thử nghiệm cô lập có sẵn đối chứng. Người vận hành khởi động giao diện với cấu hình đọc và thêm `--probe-profile`. Tệp sau minh họa một namespace. Các đường dẫn được tính từ thư mục chứa tệp cấu hình.

~~~yaml
context: kind-netpolguard-aws
kubeconfig: probe-kube
targets:
  kltn-s4-teastore:
    tam: teastore/tam.json
    controls: teastore/controls.json
    manifest: teastore/app.json
~~~

~~~sh
netpolguard ui --port 8744 --probe-profile profile.yaml
~~~

Khai báo một mục trong targets cho mỗi namespace được phép. Khi chỉ truyền `--probe-profile`, máy chủ lấy context và danh sách namespace từ tệp này. Nếu truyền thêm các cờ đọc cụm thì hai cấu hình phải khớp. Biến KUBECONFIG của máy chủ dùng cho bước đọc. Tệp probe-kube dùng riêng cho CLI đo và phải trỏ đúng cụm. Chỉ sử dụng cấu hình do người vận hành kiểm soát. Không tải kubeconfig qua trình duyệt.

1. Trong **Dự án → Đọc từ cụm**, chọn context, đánh dấu namespace cần đọc rồi chọn **Đọc thành phần**.
2. Chọn **Khai báo quyền → Thêm quan hệ**. Xác nhận nguồn, đích, cổng, giao thức và quyền mong muốn.
3. Chọn **Kiểm tra → Lưu và chuẩn bị đo trên cụm**. Để trống OAM. Bước này chưa tạo Pod. Bản đo chỉ giữ thành phần liên quan và nguồn đối chứng của namespace đích. Tệp TAM trong kết quả là bản tương ứng với OAM mới.
4. Xem lại danh sách quan hệ, chọn **Lập kế hoạch** nếu cần ước lượng số Pod. Nhập lại context rồi chọn **Đo trên cụm**. Đợi kết quả và tải OAM trong **Kết quả**. Khi gặp lỗi, xem nhật ký CLI trước khi chạy lại.

Luồng tạo dự án đo từ giao diện dùng Cilium, một namespace đích cho mỗi lượt con, ba lần thử với thời gian chờ hai giây mỗi lần. Ngân sách tối đa 20 Pod thăm dò, 150 lần thử chính, 900 lần kể cả đối chứng. Nguồn phải xuất hiện ở vai trò nguồn trong TAM cấu hình. Bộ ba đích, cổng và giao thức phải xuất hiện ở vai trò đích. Có thể ghép nguồn và đích giữa hai namespace được cấu hình. Quyền mong muốn do người dùng chọn. Mỗi lần đo kiểm tra lại nhãn và cấu hình.

Tài khoản đo cần đọc thông tin cụm, tạo và xóa Pod, thực thi lệnh trong Pod thăm dò và đọc trạng thái Cilium qua exec. Quyền Kubernetes trong namespace ứng dụng có thể vượt phạm vi các thao tác mà giao diện cung cấp. Chỉ vận hành trên lab cô lập, giới hạn quyền ở từng namespace và các Pod Cilium cần thiết. Giữ giao diện trên loopback. Cấu hình chỉ đọc ban đầu không tự có quyền đo.


## Quản lý TAM và theo dõi lượt đo

Trong **Dự án**, chọn **Sao chép TAM** cạnh dự án đã lưu. Thay đổi quyền rồi lưu với tên khác. Dự án gốc và các OAM cũ vẫn giữ nguyên. Để thêm thành phần chưa xuất hiện trong bản đo đã rút gọn, đọc lại cụm. Khi bật chế độ đo, quyền truy cập cụm được xác định bởi cấu hình phía máy chủ.

**Chẩn đoán** giúp kiểm tra trước context, Cilium và quyền trên Pod. Khi chạy thật, CLI kiểm tra lại điều kiện và phạm vi đo. Trạng thái hiển thị theo giai đoạn, thời gian và số quan hệ đã đo trong nhóm hiện tại. Chọn **Dừng và dọn Pod** để yêu cầu dừng ở điểm kiểm tra kế tiếp. Chờ thu hồi xong. Đóng tab không hủy lệnh đã gửi. Nếu mất kết nối, mở lại dự án và xem lịch sử trước khi chạy lại. Máy chủ bị tắt đột ngột hoặc mất quyền API có thể khiến Pod chưa được dọn. Kiểm tra trường cleanup trong evidence.json, không xóa theo nhãn chung.

### Đo nhiều namespace đích trong một lần xác nhận

Sau khi đọc cụm, chọn các Deployment thuộc những namespace đã được cấp phép và điền các quan hệ vào cùng một TAM. Ví dụ, nếu cấu hình đo cho phép các nguồn và đích này, có thể dùng bảng sau trên lab mẫu.

| Nguồn | Đích | TCP | Kỳ vọng mẫu |
|---|---|---:|---|
| TeaStore / teastore-webui | TeaStore / teastore-auth | 8080 | Cho phép |
| Online Boutique / frontend | TeaStore / teastore-auth | 8080 | Từ chối |
| Online Boutique / frontend | Online Boutique / cartservice | 7070 | Cho phép |
| TeaStore / teastore-webui | Online Boutique / cartservice | 7070 | Từ chối |

1. Chọn **Lưu và chuẩn bị đo trên cụm**. Kiểm tra tên từng namespace đích và số quan hệ. Chọn **Lập kế hoạch** để xem số Pod và số lần thử dự kiến của từng nhóm.
2. Nhập context một lần và chọn **Đo trên cụm**. Hệ thống chạy tuần tự theo thứ tự xuất hiện của đích trong TAM. Mỗi nhóm dùng chiến lược toàn ma trận, bộ đối chứng, giới hạn tài nguyên và OAM riêng. Các phép đo diễn ra ở các thời điểm khác nhau. Tránh triển khai thay đổi giữa các nhóm.
3. Xem **Kết quả theo namespace đích** và chọn **Tải báo cáo tổng hợp JSON**. Mở từng dự án con để xem OAM và bằng chứng của đúng mã lượt đo. S1 và S2 chỉ dùng riêng trong từng dự án con.

Kết luận **Đạt** yêu cầu mọi nhóm hoàn tất và mọi quan hệ khớp. Khi một nhóm phát hiện sai lệch, hệ thống tiếp tục đo các nhóm còn lại. Nếu lệnh lỗi khi điều phối hoặc người dùng dừng, các nhóm chưa chạy được liệt kê riêng. Khi thiếu bằng chứng, kết quả chung là **Chưa đủ bằng chứng**. Báo cáo vẫn giữ chi tiết các nhóm đã đo. Bảng kỳ vọng trên chỉ là ví dụ, cần đối chiếu với nhu cầu thực tế trước khi đo.

## Đo theo thay đổi

1. Chọn dự án đo có một namespace đích. Chọn chiến lược S1 hoặc S2. S1 chọn theo namespace, S2 xét các quan hệ có thể bị ảnh hưởng.
2. Nạp hai ảnh cấu hình trước và sau. Mỗi tệp nên có Deployment và NetworkPolicy tương ứng, ở dạng danh sách Kubernetes hoặc YAML nhiều tài nguyên. Thiếu Deployment có thể khiến hệ thống quay về toàn ma trận. Các tệp chỉ dùng để lập kế hoạch, không được triển khai lên cụm.
3. Đánh dấu **TAM không thay đổi** nếu đúng. Nếu TAM thay đổi, tải TAM gốc tương ứng với cùng phạm vi và định danh. Đối chiếu trạng thái sau thay đổi với cụm thực.
4. Lập kế hoạch, xem số quan hệ được chọn, xác nhận context rồi đo. Mã 3 có thể xuất hiện khi các quan hệ được chọn đều khớp nhưng vẫn còn quan hệ chưa đo. Không kết luận toàn TAM đạt trong trường hợp này.
5. Mở **Lịch sử**. Chọn lượt đang xem và lượt đối chiếu của cùng TAM. So sánh số quan hệ từng loại và các dòng thay đổi. Chỉ xem là so sánh trước và sau bản vá khi hai lượt thực sự tương ứng và không có thay đổi ngoài dự kiến.

## Đề xuất bằng mô hình cục bộ

Chỉ bật khi có Ollama trên cùng máy với máy chủ Web UI, đã cài mô hình cục bộ và được phép xử lý dữ liệu liên quan. Ví dụ cho Windows khi Ollama đang lắng nghe cổng 11439 và đã có đúng thẻ mô hình:

~~~powershell
.\Mo-Web-UI.cmd --local-model qwen2.5-coder:1.5b --local-endpoint http://127.0.0.1:11439
~~~

Chọn một lượt có đủ bằng chứng và sai lệch, mở **Khắc phục**. Nhập NetworkPolicy Ingress đang sử dụng rồi chọn nút mô hình hoặc nút theo quy tắc. Máy chủ chỉ chấp nhận địa chỉ loopback. Phản hồi phải qua kiểm tra cấu trúc và sàng lọc quyền. Với ca thiếu quyền, Web UI còn yêu cầu mô hình bổ sung đúng quyền đang thiếu trong chính sách được sửa. Nếu danh sách Ingress rỗng, hãy kiểm tra các kết nối khác cũng cần đến Pod đích. Giao diện hiển thị các sai lệch khác của lượt đo gốc để người duyệt kiểm tra lại. Bản vá được chấp nhận ở bước này vẫn cần kiểm chứng trong môi trường cô lập, chạy lại toàn ma trận, kiểm tra không phát sinh sai lệch và có người duyệt. Không gửi thông tin đăng nhập. Yêu cầu và kết quả có thể được lưu trên máy chạy Web UI.

Gói Windows không chứa trọng số hoặc dịch vụ mô hình. Đường hầm tới Web UI trên EC2 không làm cho Ollama trên laptop trở thành dịch vụ cục bộ của EC2.
