# Rà soát TAM và nhãn ứng dụng trước đánh giá chính thức

> Phạm vi xuất bản 14/11/2026: chỉ cập nhật tài liệu. Code bổ sung, cấu hình và bằng chứng mới vẫn ở workspace local; các tham chiếu ghi “local” chưa có trên GitHub. Lệnh tái lập dùng bản code tương ứng đã lưu tại workspace, không mặc định chạy được chỉ với bản `main` hiện có.

Ngày thực hiện: 27/10/2026. Phần bổ sung cho mục 4.3 (TAM ứng dụng) và 4.4 (ca mutation dùng trong runner).

## Yêu cầu

Chuẩn bị dữ liệu để hai người rà soát độc lập TAM và tác động của mutation, trước khi đối chiếu nhãn ứng viên và đầu ra detector. Gói bàn giao phải cố định phiên bản dữ liệu, không chứa kết quả giả, không biến thao tác xuất biểu mẫu thành quyết định chấp nhận nhãn.

## Tổng hợp kiến thức

TAM là chuẩn kỳ vọng của ứng dụng; nhãn mutation mô tả sai lệch dự kiến trên tập relation đó. Hai đối tượng cần được rà soát riêng: một bộ nhãn có thể nhất quán với TAM nhưng TAM vẫn thiếu hoặc sai ý định nghiệp vụ. Cần đọc source/config và phạm vi negative intent, không chỉ chứng minh policy nền cho phép những gì TAM đã khai báo.

Khi suy tác động của mutation, xét cả policy ứng dụng và policy control, phép hợp quyền cho phép, trạng thái isolation và hai chiều ingress/egress. Kết quả model hoặc detector chỉ là bằng chứng bổ sung ở bước sau, không được dùng để tự sinh câu trả lời của người rà soát. Việc đã biết nhãn hoặc kết quả trước đó có thể ảnh hưởng tính độc lập; cần ghi rõ trong biên bản thực tế.

## Nội dung đã thực hiện

- `experiments/review.py` — `src/netpolguard/experiments/review.py` (local) xác minh bundle, commit source và hash các file upstream trước khi xuất hồ sơ.
- `prepare_s4_review.py` — `scripts/prepare_s4_review.py` (local) tạo thư mục kết quả mới; giữ TAM, app, baseline, control policy, inventory, connectivity và source dẫn chứng.
- Mỗi ca được chuyển thành mã trung tính `case-01`…; phần phát cho reviewer không có operator, rationale, nhãn drift ứng viên, OAM, report hoặc metric detector. Nội dung patch vẫn được cung cấp để tự suy quyền.
- Nhãn ứng viên và ánh xạ ID gốc nằm riêng trong `candidate-labels/`. Không gửi phần này ở vòng đánh giá độc lập.
- Hai bộ biểu mẫu `slot-1` và `slot-2` để trống người thực hiện, thời gian, kết luận và nhãn tự suy. Không có reviewer giả hoặc chữ ký tạo tự động.
- `input-hashes.json` ràng buộc mỗi biểu mẫu với input; `artifact-hashes.json` dùng kiểm tra tính toàn vẹn toàn gói. Hash không chứng minh tính đúng đắn về nghiệp vụ.

## Cách tái lập và sử dụng

```powershell
.\.venv\Scripts\python.exe scripts/prepare_s4_review.py --output results/s4-review-packet-new
```

Output phải chưa tồn tại. Sản phẩm ngày 27/10 nằm tại gói review — `results/s4-review-packet-20261027-01/README.md` (local).

1. Phát `blind/` cùng một bộ biểu mẫu tương ứng trong `templates/slot-1/` hoặc `templates/slot-2/` cho từng người. **Không gửi cả thư mục kết quả**, vì nó còn chứa nhãn ứng viên. TAM vẫn chứa ý định allow/deny để rà soát; phần được tách là nhãn drift của mutation và kết quả detector.
2. Người rà soát đọc nguồn, ghi nhận định về TAM, tự suy quyền baseline và phân loại từng relation sau mutation. Ghi `null` và lý do nếu chưa đủ căn cứ. Không bỏ những relation khó để tạo bộ nhãn có vẻ đầy đủ.
3. Lưu biểu mẫu đã điền vào thư mục mới ngoài gói đóng băng. Chỉ sau khi lưu hai nhận định độc lập mới so với `candidate-labels/`, ghi bất đồng và cách giải quyết.
4. Đối chiếu bằng chứng runtime ở vòng sau. Nếu cần sửa TAM/nhãn, tạo phiên bản mới và đánh giá lại tính phù hợp của các lượt đo; không sửa bằng chứng lịch sử cho khớp nhãn mới.

## Kết quả và dẫn chứng

Manifest gói — `results/s4-review-packet-20261027-01/packet.json` (local) chứa 3 ứng dụng, 9 ca và 6 biểu mẫu trống. Mỗi người rà soát 3 × (27 + 21 + 216) = 792 ô nhãn mutation, ngoài phần đánh giá TAM/baseline. Đây là khối lượng cần rà soát, **không phải số nhãn đã được xác nhận**.

| Ứng dụng | Số ca | Relation trên mỗi ca | Trạng thái review |
|---|---:|---:|---|
| Online Boutique | 3 | 27 | Pending |
| TeaStore | 3 | 21 | Pending |
| Train Ticket | 3 | 216 | Pending; runtime vẫn bị chặn |

`test_experiment_review.py` — `tests/test_experiment_review.py` (local) kiểm tra dữ liệu phát cho reviewer, mẫu chưa có kết luận, snapshot mutant đúng input, từ chối source bị đổi, từ chối ghi đè và phát hiện artifact bị sửa/thêm. Kiểm chứng ngày 27/10 — `results/s4-verification-20261027-01/verification.json` (local) đạt 62 kiểm tra; log unit test — `results/s4-verification-20261027-01/tests.txt` (local) ghi 150 test đạt. Đây là kiểm tra phần mềm và dữ liệu tĩnh, không phải thực nghiệm kết nối mới.

## Giới hạn và công việc còn lại

- Chưa có nhận định thực tế từ hai người; toàn bộ hồ sơ giữ `review=pending`, `mainEvaluationEligible=false`. Script không duyệt nhãn hoặc tự đưa ca vào đánh giá chính thức.
- Tách thư mục là hỗ trợ quy trình, không kiểm soát truy cập. Mã ca trung tính không che được bản chất patch; đây là việc tránh cung cấp đáp án sẵn, không phải nghiên cứu mù hoàn toàn.
- Bộ ca mới có ba dạng tích hợp cho mỗi ứng dụng; không thay thế corpus đầy đủ của Sprint 3.
- Kiểm tra truy cập lab ngày 27/10 ghi API không kết nối được — `results/s4-readiness-20261027-01/check.json` (local), có raw lệnh tại cùng thư mục. Không tạo namespace, không đo kết nối và không thu được tài nguyên hiện tại. Số RAM/Pod thiếu của Train Ticket vẫn là bằng chứng lịch sử ngày 20/10, không được gọi là phép đo tài nguyên mới.
- Khi lab sẵn sàng và testbed đủ tài nguyên, kiểm tra preflight lại trước Train Ticket. Giữ nguyên yêu cầu full application; không giảm số service để công nhận baseline toàn ứng dụng.

## Tài liệu tham khảo

- [Quy trình review Sprint 3](../sprint-3/review-protocol.md).
- [Ground truth và giới hạn đánh giá](../ground-truth-cases.md).
- [TAM ứng dụng và nguồn upstream](../benchmark-applications.md).
- [Mutation runner và điều kiện công nhận bằng chứng](../mutation-experiment-runner.md).
