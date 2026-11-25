# Cấu hình nền và phạm vi thử nghiệm NetPolGuard

## Phân biệt môi trường thực và ứng dụng thực

Lượt 44660099443 chạy phép kết nối thật trên Kubernetes/Cilium trong lab, không giả lập OAM. Tuy nhiên ứng dụng là bộ dịch vụ thử chức năng nhỏ, chưa phải TeaStore, Online Boutique hoặc Train Ticket và không phải hệ thống sản xuất. Có thể tiếp tục kiểm thử thực trên cụm thử nghiệm chuyên biệt. Không sử dụng context GKE của dự án khác hoặc cụm sản xuất để tạo lỗi và áp dụng bản vá.

Báo cáo này lấy cấu hình và bằng chứng từ D:/STUDY/KLTN/aws-lab-44660099443-1. Đây là trạng thái lịch sử của lượt chạy, không phải kiểm kê hạ tầng đang hoạt động.

## Hạ tầng của lượt đã đo

- Cụm kind netpolguard-aws: 1 nút control-plane, chạy trong môi trường EC2 tạm.
- Kubernetes v1.33.0; Cilium 1.18.3.
- Namespace ứng dụng: npg-remediation-runtime.
- Bằng chứng: evidence/bootstrap/nodes.json, kubernetes-version.json, helm-releases.json.
- Không phải cấu hình 1 control-plane + 3 worker trong phương án đánh giá quy mô của đề cương.

## Thành phần ứng dụng và số bản sao

| Thành phần | Loại | Replica | Vai trò | Cổng lắng nghe trong cấu hình |
|---|---|---:|---|---|
| frontend | Deployment | 1 | Nguồn cần được truy cập API | Không có; tiến trình chờ |
| control | Deployment | 1 | Nguồn cần giữ quyền, đồng thời nguồn kiểm tra dịch vụ đích | Không có; tiến trình chờ |
| outsider | Deployment | 1 | Nguồn không được truy cập API ở 8080 | Không có; tiến trình chờ |
| api | Deployment | 2 | Dịch vụ đích | TCP 8080, Python http.server |
| npg-sentinel | Deployment | 1 | Đích đối chứng mạng | TCP và UDP trên 8090, 8091 |

Tổng 5 Deployment, 6 Pod ứng dụng/đối chứng. Trong mỗi pha đo, hệ thống tạo thêm 3 Pod thăm dò, một cho mỗi nguồn frontend/control/outsider. Tổng trong namespace khi các thành phần cùng tồn tại là 9 Pod, không tính Pod hệ thống Cilium/CoreDNS và không cộng dồn Pod của các pha trước/sau. Inventory của phép đo blocked-before xác nhận 1+1+1+2 Pod ứng dụng và 3 Pod thăm dò.

Mỗi container ứng dụng/đối chứng yêu cầu 5m CPU, 16 MiB RAM; giới hạn 100m CPU, 64 MiB RAM. Đây là requests/limits khai báo, không phải tài nguyên tiêu thụ thực tế. Ảnh Python được cố định phiên bản 3.12.9-alpine3.21 kèm digest trong app.yaml/controls-app.yaml. Các Pod tắt tự động gắn token ServiceAccount.

Có Service frontend-identity-check, cổng 8080 → targetPort 8080, chọn app=frontend. Service này phục vụ kiểm tra an toàn nhận diện nguồn, không chứng minh frontend có dịch vụ lắng nghe 8080; cũng không phải đường truy cập API được đo. Phép thăm dò trong lượt này hướng tới IP của từng Pod API.

## Cổng và luồng kiểm tra

| Nguồn → đích | Giao thức/cổng | Yêu cầu TAM |
|---|---|---|
| frontend → api | TCP/8080 | Cho phép |
| control → api | TCP/8080 | Cho phép |
| outsider → api | TCP/8080 | Từ chối |

Ba quan hệ logic × 2 replica API = 6 cặp thăm dò mỗi pha; mỗi cặp thử 3 lần, tổng 18 lần thử TAM mỗi pha. Trước và sau sửa tổng 36 lần thử TAM mỗi ca, chưa bao gồm đối chứng.

Sentinel lắng nghe 8090 và 8091 nhưng NetworkPolicy chỉ cho phép truy cập 8090; 8091 dùng làm đối chứng bị chính sách chặn. Với ca TCP này, đối chứng dùng TCP. Việc manifest có UDP không chứng minh lượt này đã đánh giá hồi quy UDP.

Thời gian chờ từng phép thử: 2 giây; khoảng giữa lần thử: 1 giây; chờ sẵn sàng tối đa 180 giây, kiểm tra mỗi 2 giây. Dữ liệu lấy từ blocked-verified/before/evidence.json → effectiveConfig. Chính sách được kiểm tra đồng bộ qua Cilium, không chỉ ngủ một khoảng thời gian cố định.

## Chính sách và các trạng thái

- baseline.yaml: api-ingress cho frontend và control vào API TCP/8080.
- blocked.yaml: chỉ giữ control; frontend mất quyền → thiếu quyền.
- open.yaml: thêm outsider; outsider được truy cập ngoài yêu cầu → thừa quyền.
- npg-sentinel-ingress: chính sách riêng của đích đối chứng.

Trong lượt xác minh bản vá, phải phân biệt cấu hình nền đúng yêu cầu với cấu hình lỗi trước sửa. restored=true là khôi phục cấu hình ban đầu của phép xác minh (cấu hình lỗi), không phải khẳng định đã đưa ứng dụng về trạng thái nghiệp vụ đúng. Sau đó runner xóa namespace thử nghiệm. Lượt này ghi restoredStateProbed=false.

Hai ca bản vá mô hình đã qua xác minh nhưng lượt này không cung cấp riêng một pha chấp nhận baseline cho ứng dụng benchmark. Không dùng tên baseline.yaml để suy ra rằng đã hoàn thành toàn bộ quy trình nghiệm thu nền của ba ứng dụng nghiên cứu.

## Ca nhiều cổng đang chuẩn bị

Giữ số replica như trên, thay API bằng chương trình TCP lắng nghe cả 8080 và 9090 trong một container; readiness kiểm tra cả hai cổng. TAM có 6 quan hệ: frontend/control được phép ở cả hai cổng; outsider bị cấm ở 8080 nhưng được phép ở 9090. Cấu hình lỗi mở cả hai cổng cho cả ba nguồn.

Dự kiến mỗi pha có 6 quan hệ × 2 Pod API × 3 lần thử = 36 lần thử TAM. Đây là số tính từ thiết kế, chưa phải số liệu đo. Có thể có tối đa 5 lần đối chứng đi kèm mỗi lần thử TAM theo cơ chế hiện tại; không cộng các con số này vào kết quả thực nghiệm trước khi thu bằng chứng thực.

Bộ tạo: scripts/prepare_multiport_fixture.py. Trình chạy: scripts/run_multiport_lab.py. Bộ đầu vào đã tạo: results/multiport-fixture-20261124-01. Chưa triển khai cụm, baselineVerified=false. Trình chạy mới cần kiểm thử điều phối và tích hợp vào lifecycle lab trước khi dùng cho lượt AWS mới.

## Điều kiện để kết luận đã kiểm thử thực

1. Cố định mã nguồn, ảnh container, phiên bản Kubernetes/Cilium và cấu hình cụm.
2. Triển khai ứng dụng; xác nhận đủ replica và dịch vụ lắng nghe.
3. Áp dụng cấu hình nền, đo toàn TAM và chỉ tiếp tục nếu toàn bộ quan hệ khớp với đủ bằng chứng.
4. Áp dụng lỗi; xác nhận đúng quan hệ sai lệch dự kiến trước khi tạo đề xuất.
5. Tạo bản vá theo quy tắc trước; mô hình là phương án tùy chọn và được đánh giá riêng khi cần so sánh.
6. Kiểm chứng API, đo trước/sau trên toàn TAM, lưu cả thất bại và thiếu dữ liệu.
7. Xuất bằng chứng, khôi phục/xóa tài nguyên đúng phạm vi và kiểm tra biên nhận thu hồi máy/ổ đĩa.

Kiểm thử trên ứng dụng thực tiếp theo cần triển khai một benchmark đã cố định phiên bản và xác minh nền của chính ứng dụng đó. Không đổi tên bộ dịch vụ nhỏ thành ứng dụng thực hoặc khẳng định an toàn production từ các kết quả này.
