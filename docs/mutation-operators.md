# Job 3.3 — Taxonomy và mutation operators cho NetworkPolicy

Ngày thực hiện: 14/10/2026. Sprint tuần 5–6. Phạm vi: hiện thực bộ mutation có điều kiện áp dụng, nhãn tác động dự kiến và bằng chứng kiểm tra trên micro-fixture.

## Yêu cầu và vị trí trong nghiên cứu

### Đối chiếu yêu cầu mục 3.3 ngày 16/11/2026

Phần thiết kế và hiện thực operator đã đáp ứng phạm vi mục 3.3: taxonomy bao phủ các nhóm lỗi trong sheet; mỗi ca có điều kiện áp dụng, phép sửa có guard và expected drift theo relation. Corpus gồm 25 ca: 20 ca thay đổi quyền, 3 ca tương đương trên TAM và 2 ca API-invalid. Việc hoàn thành thiết kế operator không đồng nghĩa bộ nhãn đã được nghiệm thu độc lập hoặc detector đã đạt độ chính xác chính thức.

Kiểm tra lại trên workspace ngày 16/11 xác nhận corpus khớp bộ sinh, reference model đạt và 23 kế hoạch cho các ca API-valid không bỏ sót affected relation dự kiến. Hồ sơ mới: `results/s3-review-20261116-01/verification.json`, `planner-compatibility.json`, `tests.txt`, `file-hashes.json` (local, chưa xuất bản trong đợt cập nhật chỉ tài liệu). Đây là kiểm tra tĩnh và unit test, không phải phép đo Kubernetes mới. Bằng chứng runtime lịch sử được giữ riêng ở phần kết quả.

Đối chiếu với [hợp đồng tích hợp Planner/runtime](runtime-planner-integration.md): nhãn mutation không truyền vào Planner; TAM gốc không bị cắt theo tập relation được chọn; quan hệ chưa đo không trở thành match. Khả năng biểu diễn operator trong corpus không mở rộng tập con NetworkPolicy mà backend runtime hỗ trợ.

Mục 3.3 yêu cầu phân loại lỗi selector, namespace, cổng/giao thức, rule thiếu/thừa và policyTypes/default-deny. Mỗi phép biến đổi phải có expected drift rõ ràng; thay đổi văn bản manifest không tự chứng minh rằng quyền kết nối thay đổi.

Luồng dữ liệu được giữ nhất quán với các mô-đun hiện có:

`baseline + TAM → mutation có guard → manifest trước/sau → Change Analyzer → LogicalProbePlan`.

Nhãn dự kiến đi theo nhánh đánh giá riêng của [Job 3.4](ground-truth-cases.md), không được đưa vào Change Analyzer hoặc Planner. TAM/OAM `netpolguard/v1alpha1` tiếp tục là hợp đồng ý định và quan sát. Mutation corpus là dữ liệu thực nghiệm bổ sung, không thay thế hai hợp đồng này.

## Tổng hợp kiến thức và cơ sở phương pháp

Gọi F là tập quan hệ được khai báo trong TAM; mỗi quan hệ có nguồn, đích, cổng, giao thức và ý định allow/deny. Với policy P và inventory I, E(P,I,f) biểu diễn quyền theo ngữ nghĩa đặc tả trên quan hệ f. Bộ ca chỉ gán nhãn trên F, không suy deny cho quan hệ ngoài F.

NetworkPolicy có tính cộng gộp: một policy hạn chế hơn không ghi đè quyền đã được policy khác cho phép. Một kết nối cần thỏa cả phía egress nguồn và ingress đích. Vì thế, expected drift phải được tính trong toàn bộ baseline, bao gồm policy có thể che tác động của mutant. Tham chiếu: [Network Policies — hành vi và ví dụ selector](https://kubernetes.io/docs/concepts/services-networking/network-policies/).

Các điểm biên được đưa thành ca cụ thể gồm: peer kết hợp namespaceSelector/podSelector khác với hai peer thay thế; danh sách rule rỗng khác rule không có ràng buộc; bỏ protocol có mặc định TCP; bỏ policyTypes khi egress rỗng có thể làm mất egress isolation. Các giả định này được đối chiếu thêm bằng API server của cụm, thay vì chỉ đọc YAML. Tham chiếu: [NetworkPolicy API](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/).

Một mutation được biểu diễn bằng một phép chỉnh sửa có guard. “Một phép chỉnh sửa” không đồng nghĩa “một quan hệ bị ảnh hưởng”: đổi một selector hoặc cổng có thể đồng thời làm thừa quyền và thiếu quyền trên nhiều quan hệ. Các biến thể đổi nhãn Pod/Namespace được tách khỏi mutation policy thuần vì inventory cũng thay đổi.

## Taxonomy và tập operator đã hiện thực

Catalog kế thừa ID Mxx/Cxx từ [khảo sát mutation](networkpolicy-mutation-research.md). Các ID EXTxx chỉ phần mở rộng của bản hiện thực; CTXxx biểu diễn biến thể ngữ cảnh của bộ ca này.

| Nhóm | Operator/biến thể | Ca | Cơ chế cần kiểm tra |
|---|---|---|---|
| Target selector | M01 | S3-001 | Target không còn được ingress policy chọn |
| Peer selector | M08 | S3-002 | Mất grant của nguồn nội bộ |
| Namespace selector/phạm vi | M10, M11, M29 | S3-003–005 | Thu hẹp namespace, đổi AND thành OR, chuyển namespace policy |
| Cổng và giao thức | M14, M18 | S3-006–007 | Đổi cổng đang lắng nghe; TCP grant đổi thành UDP |
| Peer thiếu/thừa | M06, M05, M13 | S3-008–010 | Xóa peer nhưng giữ danh sách không rỗng; thêm peer; bỏ ràng buộc peer |
| Policy và default-deny | M22, M30 | S3-011–013 | Mất isolation; `[]` đổi thành `[{}]` |
| policyTypes và egress | EXT01, M25 | S3-014–015 | Defaulting làm mất isolation; thêm isolation thiếu allow |
| Inventory/label | CTX01–03 | S3-016–018 | Nhãn nguồn, đích hoặc namespace thay đổi; giữ nguyên danh tính TAM |
| Đối chứng ngữ nghĩa | C01, C04, C05-reverse | S3-019–021 | Đảo thứ tự; thêm policy trùng quyền; bỏ TCP tường minh |
| Đầu vào không hợp lệ | INVALID01–02 | S3-022–023 | Cổng ngoài miền và protocol không được API hỗ trợ |
| Rule thiếu/thừa | EXT02–03 | S3-024–025 | Xóa rule duy nhất; thêm rule không ràng buộc |

C05-reverse là chiều ngược của đối chứng ghi tường minh mặc định: bỏ `protocol: TCP` và kiểm tra giá trị server-defaulted. EXT01 bổ sung trường hợp bỏ policyTypes của policy egress-deny; không gán lại ý nghĩa cho M24 của catalog gốc. Việc xóa một rule toàn bộ và thêm rule rộng được đặt ID riêng để tránh đánh đồng với xóa/thêm một peer.

Phạm vi hiện thực là **25 ca cụ thể**, không phải toàn bộ 30 operator ứng viên trong khảo sát. Có 20 ca dự kiến gây sai lệch, 3 đối chứng equivalent-on-F và 2 ca invalid. Trong 20 ca thay đổi quyền, 3 ca đổi inventory được đánh dấu `contextVariant=true`.

## Nội dung đã thực hiện

| Thành phần | Hiện thực và vai trò |
|---|---|
| Generator và injector có guard | [`corpus.py`](../src/netpolguard/mutations/corpus.py): copy baseline, tìm đúng resource, kiểm tra giá trị cũ rồi sửa; không sửa TAM |
| Đối chiếu đặc tả phạm vi hẹp | [`model.py`](../src/netpolguard/mutations/model.py): cộng gộp policy, ingress/egress, namespace/pod matchLabels và cổng số TCP/UDP |
| Corpus hiện hành | [`v2/corpus.json`](../benchmarks/mutations/v2/corpus.json): baseline, TAM, patch, snapshot sau, nhãn dự kiến, hash và trạng thái review |
| Kiểm thử | [`test_mutations.py`](../tests/test_mutations.py): guard, không sửa input, hash, partition, defaulting, masking, tính tương thích planner |
| Sinh lại corpus | [`build_s3_corpus.py`](../scripts/build_s3_corpus.py): yêu cầu thư mục đầu ra mới |
| Kiểm chứng trên cụm | [`run_s3_pilot.py`](../scripts/run_s3_pilot.py): kiểm tra API và phép đo TCP độc lập với detector |

Mỗi case lưu đường dẫn trường, giá trị trước/sau, tiền điều kiện, lập luận tác động, source và hash. Toàn bộ manifest sau mutation được lưu để kiểm tra trực tiếp hoặc đưa vào CLI hiện có. Nhãn `match`, `over-permission`, `under-permission` dùng đúng từ vựng comparator.

Model đối chiếu từ chối tính năng ngoài phạm vi như matchExpressions, ipBlock, named port và endPort. Nó không biến “không hỗ trợ” thành deny. Đây là kiểm tra nhất quán giữa lập luận ca và một hiện thực đặc tả nhỏ; cùng nhóm tác giả xây dựng nên không thể xem là rà soát độc lập.

## Cách tái lập

Chạy từ thư mục gốc KLTN. Dùng tên thư mục mới ở mỗi lần thực hiện:

```powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.\.venv\Scripts\python.exe scripts/build_s3_corpus.py --output "results/s3-corpus-$stamp"
.\.venv\Scripts\python.exe scripts/verify_s3.py --output "results/s3-check-$stamp"
.\.venv\Scripts\python.exe -m netpolguard validate-tam benchmarks/mutations/v2/tam.json
.\.venv\Scripts\python.exe -m netpolguard plan-probes --tam benchmarks/mutations/v2/tam.json --strategy change-aware --baseline-tam benchmarks/mutations/v2/tam.json --before benchmarks/mutations/v2/baseline.json --after benchmarks/mutations/v2/S3-006/after.json
```

Lệnh lập kế hoạch chỉ nhận TAM và manifest. Không truyền `case.json` hoặc nhãn affected relations cho Planner. Output vẫn có `executionStatus=not-run` và `ciVerdict=not-evaluated`.

Để kiểm chứng trên Docker Desktop/kind với Cilium, xem lệnh và các điều kiện môi trường tại [Job 3.4](ground-truth-cases.md). Hai namespace `kltn-s3-a`, `kltn-s3-b` phải chưa tồn tại; runner từ chối đụng vào namespace có sẵn.

## Kết quả và bằng chứng

Lượt kiểm tra cuối có **129 unit test đạt** ([log](../results/s3-verification-20261014-04/tests.txt)); 23 manifest hợp lệ và 2 manifest invalid có quyết định API đúng dự kiến. Pilot trên cụm xác nhận **23/23 ca hợp lệ** khớp nhãn đã khai báo ([summary](../results/s3-pilot-20261014-05/summary.json)). Đây là kết quả kiểm chứng micro-fixture, chưa phải số liệu đánh giá detector.

Kết quả theo từng lớp bằng chứng được lưu tại [hồ sơ Sprint 3](sprint-3/README.md). Kiểm thử không thay thế phép đo mạng; API chấp nhận manifest không chứng minh policy đã hội tụ; Planner chọn đủ quan hệ dự kiến trên fixture không chứng minh heuristic sound với mọi manifest.

Các ca minh họa đáng chú ý:

- S3-006: đổi một cổng gây thiếu quyền trên r1/r3 và thừa quyền trên r5; cổng 8081 có listener thật để tránh nhầm lỗi ứng dụng với policy.
- S3-012: xóa default-deny mở r6, nhưng r7 vẫn bị egress nguồn chặn. Đây là ví dụ tác động bị che bởi hướng còn lại.
- S3-017: đổi nhãn đích gây đồng thời mất target ingress và mất peer egress. Danh tính logic trong TAM vẫn giữ bằng nhãn `fixture-id` riêng.
- S3-019–021: manifest thay đổi nhưng nhãn trên F không đổi; equivalent-on-F không có nghĩa tương đương trên mọi luồng trong cluster.

## Giới hạn và công việc còn lại

Corpus là micro-fixture xây dựng từ đặc tả, không phản ánh phân bố lỗi sản xuất. Các ca có thể trùng tập sai lệch nhưng khác cơ chế; không được coi chúng là các quan sát thống kê độc lập về tần suất lỗi.

Chưa triển khai đầy đủ catalog 30 operator, mutation tự động trên manifest tùy ý, named port/CIDR/port range, IPv6 hay topology nhiều node. Ca protocol chỉ kiểm tra mất grant TCP trong F; không xác nhận quyền UDP ngoài F. Không có Service trong fixture nên không dùng kết quả này kết luận về thay đổi EndpointSlice hoặc Service selector.

Nhãn đã được khai báo trước thực nghiệm và có kiểm tra tự động; trạng thái review hai người vẫn `pending`. Cần rà soát độc lập, bổ sung nhiều baseline/ứng dụng và đóng băng tập đánh giá trước khi dùng để báo cáo chỉ số chính của khóa luận.

## Tài liệu tham khảo

1. [Kubernetes — Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/): isolation, tính cộng gộp, peer selectors và default-deny.
2. [Kubernetes — NetworkPolicy API](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/): cấu trúc trường, mặc định và ràng buộc API.
3. [Khảo sát lỗi NetworkPolicy và mutation testing](networkpolicy-mutation-research.md): catalog M01–M30, controls và quy tắc hạn chế claim.
4. [Thiết kế nghiên cứu chi tiết](../research-design/research-design-details-2026-09-28.md): oracle, cách xây dựng ground truth và giá trị thực nghiệm.
5. [Change Analyzer](change-analyzer.md), [Probe Planner](probe-planner.md): giao diện snapshot và kế hoạch relation.
