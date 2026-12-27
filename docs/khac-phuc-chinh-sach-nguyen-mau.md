# Nguyên mẫu đề xuất và xác minh bản vá NetworkPolicy

Ngày cập nhật: 17/11/2026. Phạm vi: bổ sung phần còn thiếu để tiến tới đánh giá RQ3. Chưa coi đây là kết quả thực nghiệm RQ3 hoàn chỉnh.

## Yêu cầu và kiến thức sử dụng

TAM là chuẩn kỳ vọng do người phát triển khai báo. Bản vá phải được đánh giá bằng phép đo lại, không dựa vào lời giải thích của bộ đề xuất. NetworkPolicy có tính cộng gộp quyền cho phép: sửa một chính sách chưa chắc loại bỏ quyền được chính sách khác cho phép. Danh sách nguồn rỗng trong một quy tắc có thể mở quyền cho mọi nguồn, vì vậy bộ đề xuất xóa cả quy tắc khi bỏ nguồn cuối cùng [1].

## Nội dung đã bổ sung

| Thành phần | Nội dung | Trạng thái bằng chứng |
|---|---|---|
| Bộ đề xuất theo quy tắc | Thêm quyền ingress chính xác khi thiếu quyền; bỏ nguồn được cho phép chính xác khi thừa quyền | Kiểm thử đơn vị; hai đề xuất từ OAM lịch sử |
| Giao diện mô hình | Xuất yêu cầu JSON; nhập phản hồi gồm giải thích và một NetworkPolicy thay thế | Có mã xử lý; chưa gọi mô hình thật |
| Bộ xác minh | Đo trước sửa, kiểm tra API, áp dụng tạm, đo toàn bộ TAM sau sửa, kiểm tra sai lệch mới, khôi phục chính sách | Kiểm thử với tiến trình Kubernetes được mô phỏng; chưa đo trên cụm thật |
| Mẫu môi trường | Chuyển mẫu ứng dụng nhỏ sang namespace riêng có nhãn dành cho xác minh | Sinh cấu hình cục bộ; chưa tạo tài nguyên |

Mã nguồn: `src/netpolguard/remediation/`; kiểm thử: `tests/test_remediation.py`; mẫu môi trường: `scripts/prepare_remediation_fixture.py`.

Mỗi đề xuất lưu dấu băm TAM, OAM và chính sách trước/sau. Giao diện `import` chỉ xác nhận cấu trúc phản hồi; nhãn `model-import` không chứng minh rằng một mô hình thật đã được gọi. Khi thực nghiệm mô hình, phải lưu thêm tên/phiên bản mô hình, tham số sinh, yêu cầu và phản hồi gốc, thời gian, chi phí và mã phiên bản chương trình.

## Cách tái lập

Các lệnh sau chạy tại thư mục gốc kho mã, trong môi trường Python đã cài phụ thuộc dự án. Chỉ dùng cụm thử nghiệm riêng với CNI thực thi NetworkPolicy. Mỗi lượt dùng thư mục kết quả mới. Không dùng namespace ứng dụng đang vận hành.

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m unittest discover -s tests -q
python scripts/prepare_remediation_fixture.py --namespace npg-remediation-demo --output results/remediation-demo-fixture
$f = 'results/remediation-demo-fixture'
$ctx = 'TEN_CONTEXT_LAB'
$kc = 'DUONG_DAN_KUBECONFIG_LAB'
kubectl --context $ctx --kubeconfig $kc apply -f "$f/app.yaml"
kubectl --context $ctx --kubeconfig $kc apply -f "$f/controls-app.yaml"
kubectl --context $ctx --kubeconfig $kc apply -f "$f/blocked.yaml"
python -m netpolguard probe --tam "$f/tam.yaml" --controls "$f/controls.json" --context $ctx --kubeconfig $kc --strategy full-matrix --output results/remediation-demo-before --attempts 3
python -m netpolguard.remediation rule --tam "$f/tam.yaml" --oam results/remediation-demo-before/oam.json --policy "$f/blocked.yaml" --relation frontend-to-api --output results/remediation-demo-rule
python -m netpolguard.remediation verify --tam "$f/tam.yaml" --proposal results/remediation-demo-rule/proposal.json --controls "$f/controls.json" --context $ctx --kubeconfig $kc --output results/remediation-demo-verify
```

Phép đo trước sửa dự kiến trả mã 1 khi tái hiện sai lệch; phải đọc báo cáo để phân biệt sai lệch với lỗi hạ tầng. Không tiếp tục nếu dữ liệu thiếu hoặc chưa kết luận được. Bộ xác minh luôn đo lại trước sửa, không dùng OAM cũ thay cho phép đo hiện tại.

Muốn chuẩn bị đầu vào mô hình, thay hành động `rule` bằng `request` và chọn thư mục đầu ra mới. Sau khi có phản hồi JSON thật, dùng hành động `import` với cùng TAM/OAM/chính sách/quan hệ và thêm `--response <file.json>`. Kết quả nhập vẫn phải qua `verify`; không tự động nhập nhánh hoặc giữ bản vá trên ứng dụng.

Sau khi lưu toàn bộ kết quả và kiểm tra khôi phục, xóa namespace thử nghiệm bằng đúng context/kubeconfig đã dùng. Công cụ xác minh chỉ khôi phục chính sách, không tự xóa namespace hoặc máy ảo. Nếu `restored=false`, đọc `restoreError` và trạng thái thực tế trước khi thao tác tiếp; công cụ từ chối ghi đè sửa đổi đồng thời của người khác.

## Kết quả và tiêu chí chấp nhận

Kiểm thử cục bộ ngày 17/11/2026: 191 ca đạt, gồm 12 ca mới. Kiểm thử xác minh dùng tiến trình giả lập để kiểm tra luồng điều khiển, không phải bằng chứng kết nối mạng thật.

`results/remediation-offline-20261117/` có hai đề xuất từ OAM lịch sử của lượt GitHub Actions 43598058782 và một yêu cầu mô hình. Nguồn OAM nằm trong gói `aws-lab-43598058782-1/evidence/runtime/{blocked,open}/oam.json`; cấu hình tương ứng là `examples/runtime/`. Các đề xuất mang `verificationStatus=not-run`. Không dùng chúng để tính tỷ lệ bản vá thành công.

`verification.json` chỉ ghi `accepted=true` khi API chấp nhận, lỗi mục tiêu được sửa, mọi quan hệ TAM đều so khớp, không có dữ liệu thiếu, không phát sinh sai lệch mới và chính sách gốc được khôi phục. Kết quả vẫn yêu cầu người duyệt. Chỉ trạng thái cấu hình khôi phục được kiểm tra; chưa thăm dò lại sau khôi phục (`restoredStateProbed=false`).

## Giới hạn và việc cần làm tiếp

Nguyên mẫu chỉ hỗ trợ một NetworkPolicy ingress với `matchLabels` không rỗng, nguồn cùng namespace, cổng số TCP/UDP. Không hỗ trợ egress, `namespaceSelector`, `ipBlock`, biểu thức chọn, cổng đặt tên hoặc khoảng cổng. Khi thu hồi một quyền có nguồn khớp chính xác, bộ quy tắc tách riêng cổng và giao thức cần sửa để giữ các quyền còn lại. Xem [kiểm chứng hai cổng TCP](experiments/port-history.md). Đây là giới hạn có chủ đích của nguyên mẫu, không đại diện toàn bộ ngữ nghĩa NetworkPolicy.

1. Chạy xác minh thật trong môi trường riêng, lưu cấu hình cụm, phiên bản Kubernetes/Cilium và kết quả thăm dò trước/sau. Mẫu ba quan hệ chỉ kiểm tra tích hợp, không thay thế đánh giá trên ứng dụng chuẩn.
2. Tự tái lập các lượt đo còn thiếu từ cấu hình được quản lý phiên bản; không suy diễn hoặc tái tạo số liệu thô từ bảng tổng hợp cũ.
3. Hoàn thiện nhãn chuẩn và rà soát độc lập các ca đột biến. Người viết quy tắc không tự coi kết quả do chính quy tắc tạo ra là nhãn chuẩn độc lập.
4. Chọn mô hình, thực hiện lời gọi thật và so sánh cùng đầu vào với bộ quy tắc. Chưa cần huấn luyện trước khi có đường cơ sở và tập đánh giá tách biệt.
5. Xây dựng tập lỗi–bản vá đã xác minh, tách tập theo ứng dụng/nhóm đột biến để hạn chế rò rỉ dữ liệu. Chưa có tập huấn luyện đủ điều kiện trong lần bổ sung này.

## Tài liệu tham khảo

[1] Kubernetes Documentation, “Network Policies”, các mục “The two sorts of pod isolation”, “Behavior of to and from selectors” và “Default policies”. https://kubernetes.io/docs/concepts/services-networking/network-policies/ (truy cập 17/11/2026).
