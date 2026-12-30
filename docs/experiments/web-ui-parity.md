# Kiểm chứng giao diện NetPolGuard trên AWS

## Mục tiêu

Kiểm tra xem việc gọi NetPolGuard qua Web UI có làm thay đổi phạm vi kiểm thử, bằng chứng kết nối hoặc kết luận so với lệnh CLI trực tiếp hay không. Đây là thử nghiệm tích hợp riêng ngày 30/12/2026. Không đưa các lượt này vào bộ số liệu RQ1, RQ2 hoặc RQ3.

## Thiết lập và quy trình

- Mã nền `d2283f45`, nhánh `feature/workbench-ui`. Máy chủ giao diện tại [ui](../../src/netpolguard/ui/__init__.py) gọi `netpolguard test` qua trình thông dịch của môi trường đang chạy. [CLI](../../src/netpolguard/cli.py) chỉ bổ sung lệnh mở giao diện. Lõi so sánh, lập kế hoạch, thăm dò và khắc phục giữ nguyên.
- Một EC2 tạm loại m7i-flex.xlarge, Ubuntu 24.04, ổ gp3 mã hóa 32 GiB, Sydney. Cụm kind v0.28.0 có một nút điều khiển và hai nút thực thi, Kubernetes v1.33.0, Cilium 1.18.3. Hai nút thực thi nằm cùng máy ảo. Không có cổng vào trên nhóm bảo mật, giao diện chỉ lắng nghe trên loopback.
- [Ứng dụng mẫu](../../examples/runtime/app.yaml) ở namespace kltn-s2. Hai Pod api chạy trên hai nút khác nhau. frontend, outsider và control mỗi thành phần có một Pod. Thêm một Pod npg-sentinel làm đối chứng. Tổng cộng sáu Pod trước khi tạo Pod thăm dò. Ba quan hệ trong [TAM](../../examples/runtime/tam.yaml) đều đến api qua TCP 8080. frontend và control cần được phép, outsider cần bị chặn.
- Giữ nguyên số bản sao, TAM và chính sách trong mỗi cặp. Chạy CLI trước rồi gọi HTTP POST /api với dự án live và xác nhận context. Không dùng một OAM cho cả hai lượt đo. Mỗi lượt có báo cáo riêng. Lưu tệp đầu vào, kế hoạch, OAM, kết quả và nhật ký thu hồi.
- Toàn ma trận dùng ba lần thử cho mỗi cặp Pod. Đối chiếu bổ sung S1 và S2 dùng một lần thử cho mỗi cặp Pod trên ca thừa quyền, với ảnh cấu hình trước và sau, kèm TAM gốc. Thời hạn kết nối hai giây, khoảng giữa các lần thử một giây, chờ sẵn sàng tối đa 180 giây, kiểm tra mỗi hai giây, giới hạn CPU Pod thăm dò 100m.
- Trên EC2, bài thử điều khiển máy chủ giao diện qua HTTP. Bài thử toàn ma trận dùng bản máy chủ đầu tiên. Bản tiếp theo bổ sung lưu lịch sử theo cấu hình, tải tệp và đọc manifest. Bài thử S1 và S2 dùng bản này và kiểm tra cả tài nguyên HTML, CSS, JavaScript, bước lập kế hoạch và chẩn đoán. Kiểm thử thao tác trong Chrome được thực hiện trên Windows với dữ liệu đã lưu. Không mở giao diện của EC2 ra Internet.

## Kết quả

Mỗi hàng là một cặp chạy độc lập trên cùng chính sách. Các cột số lần thử và phân loại tính cho **mỗi bên**, không tính lưu lượng đối chứng. Số lần thử là trường attemptCount của báo cáo.

| Chính sách | Cách chọn | CLI | API Web UI | Lần thử | Khớp | Thừa | Thiếu | Chưa đo | Đối chiếu |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Nền | Toàn ma trận | 0 | 0 | 18 | 3 | 0 | 0 | 0 | Khớp |
| Thiếu quyền | Toàn ma trận | 1 | 1 | 18 | 2 | 0 | 1 | 0 | Khớp |
| Thừa quyền | Toàn ma trận | 1 | 1 | 18 | 2 | 1 | 0 | 0 | Khớp |
| Thừa quyền | S1 | 1 | 1 | 6 | 2 | 1 | 0 | 0 | Khớp |
| Thừa quyền | S2 | 1 | 1 | 6 | 2 | 1 | 0 | 0 | Khớp |

Trong ca nền, cả ba quan hệ đều đúng. Khi bỏ nguồn frontend khỏi quy tắc Ingress, cả hai cách gọi đều phát hiện frontend không kết nối được đến api dù TAM cho phép. Khi thêm outsider vào danh sách nguồn, cả hai cùng phát hiện outsider kết nối được dù TAM yêu cầu từ chối.

Kết quả khớp ở 5/5 cặp. Cả S1 và S2 đều chọn ba trong ba quan hệ, không kích hoạt chuyển về toàn ma trận. Các quan hệ cùng hướng tới api trong một namespace. Chênh lệch 18 và 6 lần thử là do đặt số lần thử mỗi cặp Pod khác nhau. Không thể diễn giải đó là mức tiết kiệm của chiến lược.

[Chương trình đối chiếu](../../scripts/check_ui_parity.py) kiểm tra mã băm TAM, ảnh chính sách, cấu hình đo, chiến lược, danh sách quan hệ, mã kết thúc, kết luận và kết quả từng lần thử theo Pod đích. Tên ngẫu nhiên của Pod thăm dò, ID lượt chạy và thời gian không được dùng để so bằng nhau. Kiểm tra thêm điều kiện danh sách Pod ổn định và thu hồi thành công.

## Kiểm thử cục bộ

- Bộ thử trong kho mã chạy thành công 1.040 bài. [Kiểm thử Web UI](../../tests/test_web_ui.py) bao gồm ba chiến lược trên dữ liệu minh họa, kiểm tra mã 0/1/2/3, yêu cầu sai nguồn, cờ chạy thật, đọc bằng chứng và phạm vi khắc phục.
- [Kịch bản trình duyệt](../../scripts/check_web_ui_browser.py) chạy trên Chrome với Playwright, kiểm tra lọc, tra bằng chứng, tạo đề xuất, so sánh lịch sử, nhập Deployment, thêm quan hệ, nhập TAM/OAM, tải tệp và bố cục 390 px.
- Bản cài Windows ngoại tuyến đã phát lại ba OAM từ EKS và hai OAM của bộ thử thừa quyền trong bộ bàn giao, đúng chuỗi mã 0, 1, 0, 1, 0. Ba OAM toàn ma trận mới trên EC2 cũng được phát lại trong Chrome. Báo cáo tải xuống có cùng mã băm TAM, phần tổng hợp, chi tiết quan hệ và mã kết thúc với bản lưu. Đã tạo hai đề xuất YAML bằng quy tắc trên các ca lỗi này. Chưa áp dụng hay kiểm chứng lại hai bản vá trên cụm trong đợt này.

## Cách kiểm tra lại

Dùng [hướng dẫn Web UI](../web-ui.md). Trên cụm thử nghiệm cô lập đã chuẩn bị như trên, triển khai app.yaml và controls-app.yaml. Lần lượt dùng baseline.yaml, blocked.yaml và open.yaml từ thư mục examples/runtime. Với mỗi chính sách, chạy lệnh trực tiếp rồi chạy qua dự án Kubernetes trong UI với cùng cấu hình. Hai tệp report.json cần được giữ cùng thư mục chứa oam.json, evidence.json và logical-plan.json của từng lượt.

~~~text
python -m unittest discover -s tests -v
python scripts/check_web_ui_browser.py
netpolguard test --live -c lab.yaml
netpolguard ui --live-config lab.yaml
python scripts/check_ui_parity.py path/to/cli/report.json path/to/web/report.json
~~~

Kịch bản trình duyệt cần Chrome và gói Python Playwright trong môi trường kiểm thử riêng. Bản ứng dụng không phụ thuộc Playwright. Chỉ chạy các lệnh live với context và namespace đã được phép.

## Phạm vi kết luận

Phép so sánh cho biết hai cách gọi có nhất quán trên các ca đã thử hay không. Cả hai dùng chung lõi nên không cung cấp phép xác nhận độc lập về độ đúng của thuật toán. Một lượt mỗi cấu hình, thứ tự cố định và số lần thử khác nhau giữa các nhóm không đủ để kết luận về chi phí, tốc độ, khả năng phát hiện ngoài bộ thử hay mức độ dễ sử dụng của người dùng thực tế. Đây là cụm kind trên EC2, dữ liệu EKS chỉ được phát lại.

## Dữ liệu lưu riêng

Tệp comparison-5.json chỉ rõ đường dẫn hai báo cáo trong từng cặp. Bản ghi cục bộ gồm hai gói đã đối chiếu SHA-256 với bản trên EC2.

- trial.tgz (toàn ma trận) `e3b72d1419583faba5eb717733ca87fc88109797a46e4d9e2c4a916b0fabfbec`
- extra.tgz (S1, S2) `35de35d049d86549f59f12b18d75667edff6119540c13b590021f0f355b35bfa`

Tệp payload.tgz lưu mã nguồn đợt đầu. Tệp web.tgz chứa phần thay đổi giao diện và kịch bản bổ sung cho đợt thứ hai. Dữ liệu gốc có thông tin nội bộ cụm, cần rà soát trước khi chia sẻ. Không đóng gói dữ liệu này cùng bộ cài Web UI.

Đã kiểm tra sau khi thu hồi. EC2 ở trạng thái terminated, không còn ổ đĩa, giao diện mạng, nhóm bảo mật, instance profile hoặc vai trò IAM của đợt thử. Khoảng thời gian từ lúc bắt đầu tạo tài nguyên tới khi kiểm tra thu hồi xong là 46 phút 1 giây. Đây không phải thời gian tính phí chính xác. Trạng thái lưu trong closed.json.
