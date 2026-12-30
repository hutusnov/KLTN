# Đọc cấu hình và đo trực tiếp từ Web UI

## Mục tiêu và phạm vi

Kiểm tra quy trình từ chọn ứng dụng đến tải OAM trong một lab cô lập. Mục tiêu là xác nhận giao diện gọi đúng chức năng hiện có, giữ quyền do người dùng khai báo, hiển thị đúng phạm vi và không coi lượt dừng là đạt. Các ca dưới đây là kiểm thử tích hợp. Không cộng các lượt này vào bộ số liệu RQ1, RQ2 hay RQ3 của khóa luận.

## Cấu hình thực tế

Ngày 30/12/2026, Sydney. Một EC2 m7i-flex.2xlarge, 8 vCPU, 32 GiB RAM, Ubuntu 24.04, ổ gp3 50 GiB mã hóa. Cụm kind 0.28.0 gồm một nút điều khiển và hai nút thực thi trên cùng máy. Kubernetes 1.33.0 và Cilium 1.18.3. Trình duyệt Chrome truy cập máy chủ loopback qua đường hầm SSM. Mã nền d2283f45 cùng các thay đổi Web UI trên nhánh feature/workbench-ui theo từng bước triển khai.

| Ứng dụng | Namespace | Deployment | Pod sẵn sàng | Service | NetworkPolicy |
|---|---|---:|---:|---:|---:|
| [TeaStore](../../benchmarks/applications/teastore/generated/app.json) | kltn-s4-teastore | 10 | 10 | 7 | 9 |
| [Online Boutique](../../benchmarks/applications/online-boutique/generated/app.json) | kltn-s4-online-boutique | 15 | 15 | 12 | 13 |

Mỗi Deployment có một bản sao. Số Pod trong bảng đã tính ba thành phần hỗ trợ mỗi ứng dụng gồm npg-witness, npg-outsider và npg-sentinel. Phiên bản ảnh được cố định trong từng app.json. Cấu hình ứng dụng dùng baseline.json và control-policies.json cùng thư mục. Mỗi lượt dùng TAM v1alpha1 do giao diện lưu và đối chứng của namespace đích.

Mỗi cặp Pod được thử TCP ba lần, thời gian chờ 2 giây, cách nhau 1 giây. Chờ sẵn sàng tối đa 180 giây, kiểm tra mỗi 2 giây. Giới hạn CPU mỗi Pod thăm dò là 100m. Giới hạn mỗi lượt con là 20 Pod, 150 lần thử chính và 900 lần tính cả đối chứng. Hệ thống kiểm tra trạng thái chính sách tại Cilium. Số quan hệ trong bảng dưới đây không phải số lần thử TCP.

## Kết quả

| Mã lượt | Kịch bản | Số quan hệ đã quan sát / khai báo | Kết quả | Mã thoát |
|---|---|---:|---|---:|
| 3f3a6ffe | TeaStore webui → auth, TCP 8080 | 1/1 | Khớp, cho phép | 0 |
| 067ccaf4 | Online Boutique frontend → cartservice, TCP 7070 | 1/1 | Khớp, cho phép | 0 |
| f5f0b2ca | frontend → teastore-auth, TCP 8080 | 1/1 | Khớp, từ chối | 0 |
| 86bcbf90 | Đảo kỳ vọng của lượt đầu | 1/1 | Thừa quyền | 1 |
| 5039635f | Khai báo cho phép kết nối chéo và kết nối nội bộ TeaStore | 2/2 | Một thiếu quyền, một khớp | 1 |
| dab8ebf8 | Dừng khi Pod đang chờ sẵn sàng | 0/1 | Chưa kết luận, dọn 2 Pod | 3 |
| c7361915 | Nhóm đích TeaStore | 1/1 | Khớp | 0 |
| d80cf49f | Nhóm đích Online Boutique | 1/1 | Khớp | 0 |
| 74e819b6 | S2, hai ảnh chỉ có chính sách | 2/2 | Thiếu Deployment, quay về toàn ma trận | 0 |
| 610fc5c8 | S2, thêm Deployment vào hai ảnh | 1/2 | Một khớp, một chưa đo | 3 |
| dd660507 | S1, cùng hai ảnh đã bổ sung Deployment | 2/2 | Hai khớp | 0 |

Trong 11 lượt trên, nhật ký ghi nhận 25 Pod thăm dò được dọn, bao gồm hai Pod của lượt dừng. Việc dừng có kiểm soát không chứng minh khả năng phục hồi sau khi máy chủ bị tắt đột ngột. Hai lượt nhóm chạy tuần tự và có OAM riêng. Các ca thừa và thiếu quyền được tạo bằng cách thay đổi kỳ vọng, không phải tiêm lỗi vào chính sách.

S1 và S2 dùng hai quan hệ nội bộ TeaStore là webui → auth TCP 8080 và persistence → db TCP 3306. Ảnh trước giả định danh sách ingress của app-teastore-auth rỗng, ảnh sau là chính sách nền. Các ảnh này chỉ phục vụ lập kế hoạch. Trạng thái cụm giữ nguyên chính sách nền. Việc S2 chọn một trong hai quan hệ chỉ minh họa cách hiển thị độ bao phủ trong giao diện, không dùng để suy ra tỷ lệ giảm thời gian.

## Tái lập và đối chiếu

1. Chuẩn bị cụm thử nghiệm với các tài nguyên trên, kiểm tra phiên bản và quyền theo [hướng dẫn](../web-ui.md). Khai báo tệp cấu hình đo trỏ tới tam.json, controls.json và app.json trong mỗi thư mục generated. Không đưa kubeconfig vào Git.
2. Đọc cụm, chọn các quan hệ như bảng. Với ca dừng, chọn dừng khi thấy giai đoạn chờ Pod. Khi thử nhiều namespace, đưa cả hai kết nối nội bộ vào cùng một bảng. Với S1, S2, dùng TAM không đổi. Lưu riêng từng lượt.
3. Tải tam.json, oam.json, report.json, logical-plan.json, evidence.json vào thư mục con theo mã lượt 32 ký tự. Dùng môi trường đã cài NetPolGuard và chạy `python scripts/summarize_web_ui.py raw output.csv`. Tên tệp đầu ra phải mới. [Bảng tổng hợp](web-ui-live.csv) ghi thời điểm UTC và mã băm báo cáo đã xuất. Dữ liệu gốc chứa thông tin nội bộ, lưu riêng.
4. Chạy `python -m unittest discover -s tests -p "test_web_ui*.py"` và `python scripts/check_web_ui_browser.py` để kiểm tra ngoại tuyến. Phản hồi Ollama trong hai kiểm thử này được mô phỏng. Không suy ra chất lượng sinh bản vá từ các kiểm thử giao diện.

Mã liên quan gồm [ràng buộc phạm vi](../../src/netpolguard/ui/live.py), [máy chủ](../../src/netpolguard/ui/__init__.py), [tiến độ](../../src/netpolguard/runtime/progress.py), [kiểm thử](../../tests/test_web_ui_live.py) và [tổng hợp số liệu](../../scripts/summarize_web_ui.py). Xem thêm [đối chiếu với CLI](web-ui-parity.md) và [thư viện mẫu](web-ui-guide.md).
