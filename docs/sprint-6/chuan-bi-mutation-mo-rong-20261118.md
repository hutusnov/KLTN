# Mục 6.2 — Rà soát mutation mở rộng và chuẩn bị review nhãn

Ngày rà soát: 18/11/2026. Bản `main` đối chiếu: `222d82181e07a4175926eea70f9feabfaa977217`. Trạng thái: chuẩn bị offline, chưa thực nghiệm cloud và chưa nghiệm thu nhãn độc lập.

## Yêu cầu và phạm vi

Mở rộng khả năng phân tích accuracy theo nhóm lỗi cho TeaStore và Online Boutique, đồng thời kiểm tra tương thích với Planner hiện tại. Tập ba ca của pilot trước chủ yếu xét peer; chưa đủ đại diện lỗi target selector, port/protocol hoặc thiếu/thừa rule. Tập mở rộng phải có nhãn dự kiến, nguồn bất biến, control độc lập và hồ sơ review trước khi được dùng cho đánh giá chính thức.

Thay đổi mới trên `main` bổ sung nguyên mẫu remediation phục vụ RQ3. Không sử dụng bản vá remediation để thay baseline/mutant của benchmark 6.2, không chạy workflow AWS và không chỉnh runtime production trong lần chuẩn bị này.

## Cơ sở ngữ nghĩa

NetworkPolicy có tính cộng gộp. Việc xóa policy ứng dụng không luôn gây thừa quyền: policy witness vẫn chọn Pod đích và giữ ingress isolation, nên mất grant nghiệp vụ gây thiếu quyền. Tương tự, đổi selector đích sang giá trị không khớp không làm biến mất policy witness. Nhãn được lập luận trên toàn bộ policy ứng dụng và control, không chỉ policy bị sửa.

Đổi grant TCP sang UDP trong ca protocol-mismatch chỉ kiểm tra tác động lên relation TCP đã khai báo; không chứng minh backend hỗ trợ phép đo UDP. Cổng ngoài TAM không được tự tạo thành relation deny. Reference model là kiểm tra nhất quán phần mềm, chưa thay thế người review hay API server.

## Nội dung chuẩn bị

| Ca trên mỗi ứng dụng | Nhóm | Tác động dự kiến trong bundle hiện tại |
|---|---|---|
| peer-mismatch | M08 | Thiếu quyền ở nguồn được phép |
| extra-peer | M05 | Thừa quyền ở outsider có ý định deny |
| equivalent-peer | C04-style | Không đổi quyền trên TAM |
| port-mismatch | M14 | Thiếu quyền tại listener TCP do grant chuyển cổng |
| protocol-mismatch | M18 | Thiếu quyền TCP do grant chuyển giao thức |
| missing-rule | EXT02 | Thiếu quyền do mất rule ứng dụng, isolation còn hiệu lực |
| extra-open-rule | EXT03 | Thừa quyền do thêm rule ingress không ràng buộc |
| target-mismatch | M01 | Thiếu quyền do app policy không chọn đích, witness vẫn giữ isolation |
| missing-app-policy | M22 | Thiếu quyền do xóa grant ứng dụng, không phải xóa toàn bộ default-deny |

Hai bundle local `benchmarks/extended-v1/{teastore,online-boutique}` có tổng cộng 18 ca ứng dụng. Các ca khác ID nhưng tạo cùng tập drift không được diễn giải thành 18 cơ chế lỗi độc lập. TAM vẫn gồm 21 relation của TeaStore và 27 của Online Boutique. Không đổi TAM để cải thiện điểm số hoặc độ chọn lọc của Planner.

Đã tạo gói review tại `results/s6-extended-review-packet-20261118-01` (local):

- `blind/`: source/config đã khóa, TAM, baseline/control, patch và snapshot sau mutation; tên ca dạng `case-01`, không kèm expected drift hoặc OAM detector.
- `templates/slot-1` và `templates/slot-2`: bốn biểu mẫu trống, mỗi slot có hai ứng dụng. Đây là vị trí dành cho người rà soát, không có reviewer thực tế được ghi nhận.
- `candidate-labels/`: mapping ca và nhãn ứng viên, giữ riêng đến sau khi lưu nhận định độc lập.
- `artifact-hashes.json`: hash toàn bộ hồ sơ, đã kiểm tra lại sau khi tạo.

Chỉ gửi `blind/` và một bộ biểu mẫu cho mỗi người review. Người review giải baseline/mutant trên toàn TAM và control; ghi lập luận, relation ảnh hưởng, điểm chưa chắc chắn và dấu thời gian. Lưu bản trả lời trong output mới. Sau khi các nhận định độc lập được lưu mới đối chiếu nhãn ứng viên và xử lý bất đồng. Tách thư mục chỉ là quy trình, không phải kiểm soát truy cập hoặc bảo đảm người đọc chưa từng thấy nhãn.

## Cách tái lập kiểm tra tĩnh

Chạy script local `scripts/verify_extended_cases.py` với `--bundles benchmarks/extended-v1` và output mới, đồng thời trỏ `PYTHONPATH` tới `src` của checkout `main` tại commit nêu trên. Lần rà soát sử dụng `tmp/docs-publish-20261116/src`, tức Planner/model và hàm kiểm tra bundle/biên dịch mutant của `main` mới. Script rà soát và bundle mở rộng là thành phần local; không mặc định có trong một clone chỉ chứa docs đã xuất bản.

Hồ sơ đầy đủ: `results/s6-extended-main-static-20261118-01/verification.json`. Script quét cả ba bundle hiện có nên ghi 27 ca; **chỉ 18 ca TeaStore/Online Boutique thuộc mục 6.2**. Train Ticket chỉ được kiểm tra tĩnh ngoài phạm vi cohort này, không được công nhận baseline/runtime từ kết quả đó.

Bản trích xuất bản: [static-readiness.json](preparation-20261118/static-readiness.json), gồm 18 ca, affected relation, selection, hash bundle/source, commit đối chiếu và hash manifest gói review. Dùng bản trích để truy vết, không thay raw hoặc gói review đầy đủ.

## Kết quả có dẫn chứng

| Kiểm tra | TeaStore | Online Boutique | Diễn giải |
|---|---:|---:|---|
| Ca khớp nhãn reference model | 9/9 | 9/9 | Kiểm tra tĩnh, chưa phải ground truth đã duyệt |
| Ca có affected relation nằm trong selection | 9/9 | 9/9 | Không phải recall runtime; ca tương đương không có affected relation |
| Relation được Planner chọn mỗi ca | 21/21 | 27/27 | Tất cả chọn toàn TAM |
| Reviewer đã hoàn tất | 0 | 0 | Bốn biểu mẫu vẫn trống |
| Phép đo cloud trong lần chuẩn bị | 0 | 0 | Không triển khai tài nguyên |

Tập mở rộng tăng số nhóm mutation nhưng chưa tạo trường hợp selection thu hẹp. Không dùng kiểm tra tĩnh này để công bố giảm probe, bảo toàn recall trên selection hẹp hay hoàn tất thực nghiệm cloud.

## Giới hạn và bước tiếp theo

1. Namespace selector và mutation egress/policyTypes cần backend/control phù hợp trước runtime. Xóa app policy không phải ca đảo toàn bộ default-deny khi witness vẫn tạo isolation.
2. Chưa có testbed cloud được xác nhận cho 6.2. Kế hoạch chính vẫn là [đợt pilot bốn lượt](ke-hoach-cloud-6-2.md); tập 18 ca là cohort mở rộng riêng, cần review và đóng băng kế hoạch trước khi thực thi.
3. Trường hợp selection thu hẹp cần fixture phân vùng phụ thuộc thật và nhãn hợp lệ; không sửa heuristic chỉ để tạo số giảm probe. Nếu Planner vẫn chọn toàn TAM, ghi nhận đúng giới hạn đó.
4. Chưa có API dry-run trên cloud, baseline mới hoặc runtime cho toàn bộ 18 ca. Kết quả local port/protocol trước đây không thay thế phép đo đủ hai ứng dụng × hai chiến lược.
5. Gói review đã chuẩn bị nhưng chưa có phản hồi độc lập. Giữ `mainEvaluationEligible=false`; mục 6.2 tiếp tục `In progress`.

## Tài liệu tham khảo

- [Taxonomy và ngữ nghĩa operator](../mutation-operators.md).
- [Ground truth và quy trình kiểm chứng nhãn](../ground-truth-cases.md).
- [Planner/runtime](../runtime-planner-integration.md), [runtime controls](../runtime-controls.md).
- [Thiết kế accuracy và kết quả local lịch sử](../detection-accuracy-two-apps.md).
