# Thiết kế nghiên cứu NetPolGuard

Phiên bản thiết kế: 1.0 — 2026-09-28. **Đầu ra Job 1.3 đã hoàn tất ở mức thiết kế; chưa có triển khai hoặc kết quả thí nghiệm.** Các lựa chọn dưới đây là quyết định thiết kế, không phải kết quả hay tuyên bố tính mới đã được chứng minh.

## 1. Nguồn yêu cầu và quy ước

- Phạm vi đề tài: kiểm thử hồi quy NetworkPolicy theo TAM/OAM; hạ tầng đánh giá NC Cloud/OpenStack với Cilium; AI chỉ hỗ trợ đề xuất và giải thích bản vá.
- [KLTN - Sync-up, tab Task](https://docs.google.com/spreadsheets/d/1fk-ou0JC38lhn4w0OVgoc4p0VU2l3oGCf_p0x9kC1CA/edit?gid=0#gid=0), đọc ngày 2026-09-28: dòng 7 (Job 1.1), dòng 9 (Job 1.3); các dòng 10–47 dùng kiểm tra sự phù hợp với công việc tiếp theo. Hai task đang có trạng thái Completed trong bảng; tài liệu này bổ sung đầu ra cụ thể, không thay đổi bảng nguồn.
- [Ma trận related work](D:/STUDY/KLTN/literature/related-work-matrix.md) chứa thư mục, DOI, venue/năm, PDF và giới hạn nguồn. ID P1–P10, P4b, L1, T1–T5 bên dưới trỏ tới các nguồn đó; mọi số trang là trang PDF tính từ 1. K1 là tài liệu NetworkPolicy chính thức, được ghi ở §8.1 của ma trận.
- **[BC]**: bằng chứng từ công trình; **[DG]**: diễn giải trong phạm vi corpus; **[TK]**: quyết định/giả thuyết nghiên cứu của nhóm. Những phần không ghi [BC] là [TK]. Không suy ra trạng thái triển khai từ trạng thái task trong bảng tính.

Diễn giải dòng 9 của bảng nguồn: **TAM là oracle kỳ vọng; OAM là phép đo để so sánh với oracle**, không coi cả hai là ground truth độc lập. Full-matrix là phương pháp tham chiếu về phạm vi thăm dò. Ground truth để đánh giá độ đúng phải được xác lập riêng ở §6.

## 2. Vấn đề và khoảng trống được giới hạn bởi bằng chứng

NetPolGuard kiểm tra liệu kết nối L3/L4 quan sát được sau thay đổi có còn đáp ứng ý định ứng dụng do nhà phát triển khai báo hay không. Chuỗi chính: TAM hợp lệ → triển khai → chờ điều kiện đo → probe → OAM → so sánh → báo cáo/CI. AI chỉ đề xuất giải thích và bản vá.

| Bằng chứng đã có | Điều không được tuyên bố | Phần nghiên cứu còn phù hợp [DG] |
|---|---|---|
| Kubesonde có allow/deny và tái thăm dò [P7, §2.4–2.5, tr. 4]; NetAssert có assertion riêng [T3, file test-cases.yaml]; Cyclonus có probe sau thay đổi và CI [T2, test-runs.md; bài Kubernetes, Results]. | TAM/OAM, intent, active probing hoặc CI là mới nếu xét riêng lẻ. | Đánh giá hồi quy theo TAM ứng dụng, đo sai lệch thừa/thiếu quyền trên mutation có nhãn độc lập. |
| NPV/Kano/Verikube có phân tích/cập nhật mô hình [P1, §VI.E, tr. 10; P8a, §IV–V, tr. 4–7; P9, §3.1–3.2, tr. 2–3]. | Xử lý thay đổi chưa từng được nghiên cứu. | Đánh giá chi phí và bỏ sót khi dùng phụ thuộc manifest để chọn quan hệ cần đo runtime. |
| illuminatio đề xuất test đại diện [L1, §3.1, tr. 30]; ATPG dùng set cover, so với all-pairs và nêu lỗi có thể bỏ sót [P10, §4.1, tr. 5; §7.4, tr. 10; §8.2, tr. 11]. | Giảm probe, hay so tập giảm với tập đầy đủ, tự thân là đóng góp mới. | Đo đánh đổi số probe/thời gian/recall của heuristic trong ngữ cảnh Kubernetes và TAM đã đóng băng. |
| Helm+LLM phân biệt hết cảnh báo với sửa đúng và không triển khai chart [P6, §6.3, tr. 20; §9, tr. 30]; KUBETEUS đo cả chất lượng sinh văn bản [P3, §V.D, tr. 8–9]. | YAML hợp lệ hoặc tương tự đáp án là bằng chứng sửa được kết nối. | Kiểm tra patch bằng TAM/OAM runtime, đối chiếu rule-based, tách sửa lỗi mục tiêu và phát sinh drift mới. |

**Phát biểu khoảng trống dùng cho luận văn:** Trong các nguồn đã rà soát, chưa tìm thấy đánh giá trực tiếp quy trình lựa chọn quan hệ thăm dò từ thay đổi NetworkPolicy/manifest theo TAM ứng dụng, so với full-matrix, đồng thời báo cáo chi phí và khả năng bỏ sót hồi quy trên mutation có ground truth. Đây là kết luận trong corpus hiện có, không khẳng định không tồn tại công trình tương tự. P8b chưa có toàn văn; không dùng P8b làm bằng chứng phủ định.

Đóng góp **dự kiến**: (1) quy trình và prototype kiểm thử hồi quy có thể tái lập; (2) dữ liệu đánh giá heuristic và mutation có provenance; (3) đánh giá hỗ trợ sửa lỗi đã xác minh. Mức đóng góp thực tế phụ thuộc kết quả; tích hợp nhiều thành phần không tự chứng minh novelty. Chi tiết taxonomy/operator thuộc Job 1.2/3.3/3.4, không được coi đã hoàn thành trong Job 1.3.

## 3. RQ, giả thuyết và cách bác bỏ

| RQ | Giả thuyết [TK] | Đối chứng và bằng chứng cần thu |
|---|---|---|
| **RQ1 — NetPolGuard phát hiện hồi quy kết nối do thay đổi NetworkPolicy chính xác đến đâu so với ground truth?** | H1: full-matrix đạt precision và recall ít nhất 0,95, FPR không quá 0,05 trên tập đánh giá đủ điều kiện. Đây là mục tiêu nhóm đặt, không lấy từ paper. | Ground truth độc lập; confusion matrix theo quan hệ, hướng drift, app và nhóm mutation. Báo cả điểm ước lượng và CI 95%; chỉ kết luận đạt mục tiêu có hỗ trợ thống kê khi cận tương ứng vượt ngưỡng. Khoảng tin cậy rộng hoặc không đạt thì kết luận chưa đủ bằng chứng/không đạt, không sửa ngưỡng. |
| **RQ2 — Change-aware giảm chi phí bao nhiêu và mất khả năng phát hiện nào so với full-matrix?** | H2: trên cùng case, median số probe giảm ít nhất 30%, median thời gian tổng giảm >0, recall giảm không quá 5 điểm phần trăm. Các mốc là tiêu chí thực dụng định trước. | Cặp full/change-aware trên cùng snapshot/mutation; khoảng tin cậy của chênh lệch, bỏ sót theo loại thay đổi, fallback rate. Chỉ giảm probe nhưng tăng thời gian tổng hoặc mất recall quá biên thì H2 không được hỗ trợ đầy đủ. |
| **RQ3 — AI tạo patch khôi phục TAM mà không thêm drift hiệu quả đến đâu?** | H3: AI có verified-success rate cao hơn rule-based trên tập chung; giả thuyết có thể bị bác bỏ. | Một đề xuất đầu tiên mỗi phương pháp, cùng thông tin đầu vào; xác minh toàn TAM trong môi trường cô lập. So cả tập chung và độ bao phủ toàn tập; không chỉ chọn các case AI sửa được. |

RQ1/RQ2 là cốt lõi. RQ3 là phần hỗ trợ; AI thất bại hoặc không hơn rule-based vẫn là kết quả hợp lệ, không làm mất giá trị nghiên cứu chính.

## 4. Phạm vi khóa cho phiên bản nghiên cứu này

| Trong phạm vi | Ranh giới |
|---|---|
| Kubernetes NetworkPolicy chuẩn, Pod/namespace selectors, label, ingress/egress, cổng TCP; UDP trong fixture có responder và xác minh riêng. | Không suy rộng tới mọi Cilium CRD/L7, service mesh, hostNetwork, external CIDR/NAT, SCTP, dual-stack hay kết nối đã tồn tại. CNI chính là Cilium; ghi rõ tập tính năng thực sự đã kiểm tra. |
| TAM version hóa, gồm cả allow và deny, quan hệ có nguồn/đích/namespace/cổng/protocol. | Ngoài TAM là **chưa được kiểm thử**, không mặc định deny. Không tự sinh baseline policy từ TAM; không chứng minh ngữ nghĩa nghiệp vụ TAM đúng. |
| TeaStore và Online Boutique: small/medium; Train Ticket: cấu hình gốc khả thi và large. | Small ~10–15, medium ~25–35, large ~50–80 **Pod ứng dụng** là cấu hình thí nghiệm, không phải số Pod mặc định của dự án. Không ép Train Ticket vào small bằng cách bỏ dịch vụ cần thiết. |
| NC Cloud/OpenStack, 1 control-plane + 3 worker; CI runner riêng, môi trường PR tạm cho scope cần thiết. | Không mở rộng multi-cloud, CNI thứ hai, Sock Shop/OpenTelemetry trong kết luận chính. Các mở rộng cần lý do nghiên cứu và protocol bổ sung. |
| AI giải thích và đề xuất patch; rule-based đối chứng. | Không dùng AI cho pass/fail, không auto-merge, không sửa production, không RAG ở core. |

Để đánh giá ảnh hưởng quy mô, cần ít nhất một app có cả small và medium, dùng cùng phiên bản/topology logic và thay đổi replica. Kết quả Train Ticket large là kiểm tra khả năng áp dụng; không lấy chênh lệch app làm bằng chứng nhân quả thuần túy của scale. Ghi số workload, Pod, endpoint và số quan hệ TAM riêng; tăng replica không tự động tăng số quan hệ logic.

Phiên bản Kubernetes/Cilium/ứng dụng/mô hình và cấu hình tài nguyên VM chưa được xác lập; tài liệu không gán giá trị chưa được kiểm chứng. Chúng là tham số triển khai phải đóng băng trước pilot; không phải câu hỏi nghiên cứu còn bỏ ngỏ. Nếu cấu hình scale không chạy được, báo giới hạn tài nguyên và đổi protocol có phiên bản trước đánh giá chính; không gọi subset ứng dụng là full benchmark.

## 5. Đơn vị quan sát và tính hợp lệ phép đo

### 5.1 TAM, OAM và phân loại

Quan hệ logic có ID ổn định: nguồn workload + namespace, đích workload + namespace, port/protocol, expected allow/deny. Label/selector là thông tin resolve và dependency, không phải khóa duy nhất làm mất quan hệ khi label đổi. Ghi revision manifest và tập Pod/endpoint đã resolve. Quan hệ trùng/mâu thuẫn, dangling reference hoặc selector không resolve phải báo lỗi đầu vào; không biến thành deny.

Full-matrix thực hiện **tất cả quan hệ đã khai báo trong TAM**, không phải mọi cặp IP/cổng có thể tồn tại. Trên mỗi quan hệ, kế hoạch đo mở rộng tới các endpoint Pod đích sẵn sàng trong snapshot; đặt probe nguồn trên từng worker đang có replica nguồn. Ghi các phép thử cụ thể để tránh một probe tới Service che mất backend khác. Kết nối Service/DNS được kiểm tra bổ sung trong luồng CI, không trộn với phép đo Pod-IP chính khi tính chính xác L3/L4.

OAM lưu ID quan hệ và phép thử cụ thể, UID/IP/namespace/label probe, endpoint đích, node placement, port/protocol, bắt đầu/kết thúc, từng lần thử, kết quả và reason. Dùng kết nối mới cho mỗi lần đo. Trạng thái đo là allow, deny hoặc indeterminate; indeterminate là lỗi/không đủ bằng chứng đo, không phải loại drift thứ tư.

| TAM | OAM đủ điều kiện | Phân loại |
|---|---|---|
| allow | allow | match |
| deny | deny | match |
| deny | allow | over-permission / thừa quyền |
| allow | deny | under-permission / thiếu quyền |
| bất kỳ | indeterminate | inconclusive, không kết luận policy drift |

Nếu các phép thử đủ điều kiện trong một quan hệ có cả match và drift, quan hệ là drift với chi tiết endpoint/node; một drift rõ ràng không bị bỏ đi chỉ vì phép thử khác indeterminate. Nếu chưa thấy drift nhưng thiếu phép thử hợp lệ, quan hệ là inconclusive. HTTP 5xx, DNS lỗi, listener không tồn tại, Pod chưa ready hoặc probe crash không tự động thành deny do NetworkPolicy.

### 5.2 Danh tính probe và nhiễu do probe

[BC] Kubesonde probe trong network namespace Pod thật [P7, §2.3, tr. 3]; illuminatio dùng runner đi vào namespace nguồn [L1, §4.4.2, tr. 43–44]. [TK] NetPolGuard dùng Pod thăm dò riêng, vì vậy **tương đương danh tính là điều kiện phải kiểm tra**, không phải giả định đã đúng.

Probe phải tái hiện namespace/label liên quan và node context trong phạm vi đã khóa. Không được thêm label chỉ để né policy. Trước khi đo, kiểm tra probe có bị Service selector nhận làm backend, controller/admission/mesh can thiệp, hay làm đổi EndpointSlice/luồng ứng dụng không. Fixture identity test phải có trường hợp Service selector trùng label policy. Nếu không giữ được danh tính mà không thay đổi đường phục vụ, cấu hình đó không đủ điều kiện; dừng với lý do rõ ràng và ghi hạn chế thay vì sửa ứng dụng hoặc nới TAM để chạy được.

Đối chứng danh tính dùng workload fixture do nhóm kiểm soát, có khả năng mở kết nối trong chính network namespace của nó; đây là dụng cụ thí nghiệm, không yêu cầu cài curl/nc vào ứng dụng benchmark. Với app thật, kiểm tra thêm nguồn gốc manifest, endpoint membership và quan sát CNI khi có; không khẳng định fixture chứng minh tương đương mọi ứng dụng.

### 5.3 Readiness, convergence, timeout

Đầu tiên chờ resource tồn tại, workload ready, listener được kiểm tra độc lập và snapshot ổn định. Chờ policy settle theo cấu hình và kiểm tra sentinel allow/deny độc lập với quan hệ bị mutation; không chờ tới khi quan hệ đang kiểm tra trở về kết quả mong muốn. K1, mục **Pod lifecycle**, ghi API Kubernetes không cho thời điểm chính xác policy đã được thực thi.

Pilot thử timeout TCP 1/3/5 giây, 3 lần đo mới mỗi phép thử, khoảng cách 1 giây; chọn một cấu hình chung theo fixture/control, đóng băng trước tập chính. Không chọn timeout riêng sau khi thấy loại mutation. Kết quả lẫn lộn hoặc mất sentinel → indeterminate; TCP timeout chỉ được coi là deny khi readiness/listener/sentinel đều đạt. UDP cần phản hồi chủ động từ responder và positive control; im lặng đơn thuần không đủ gán deny. Ghi settle time, deadline tối đa, concurrency và attempts; hết deadline là failure hạ tầng, không im lặng retry tới pass.

## 6. Baseline ứng dụng và ground truth độc lập

### 6.1 Baseline được chấp nhận

1. Pin app/image/manifests; triển khai không có NetworkPolicy hạn chế.
2. Kiểm tra ứng dụng hoạt động và các kết nối dự kiến; xác nhận listener của cả đích dùng trong deny test.
3. Tác giả TAM lập danh sách allow/deny từ tài liệu ứng dụng và nhu cầu được duyệt; người thứ hai review. Quan hệ deny phải có lý do nghiệp vụ; không coi mọi cặp không thấy traffic là deny.
4. Áp baseline policy được chuẩn bị riêng và review; chạy full-matrix.
5. Chỉ nhận baseline khi toàn TAM match, không indeterminate, lặp lại ba lần với snapshot tương đương. Giữ baseline hash và raw results. Thất bại phải phân tích TAM/policy/phép đo, không tự sửa oracle theo kết quả.

### 6.2 Hợp đồng mutation cho Job 1.2/3.3/3.4

Một case gồm: ID, nguồn/rationale có trang hoặc heading, baseline hash, diff, operator, preconditions, quan hệ bị ảnh hưởng, expected over/under cho từng quan hệ, quan hệ không đổi, bằng chứng review và xác nhận độc lập. Mỗi case chính thay đổi một yếu tố. Case nhiều mutation tách thành stress test bổ sung.

Các nhóm ứng viên gồm selector Pod/namespace, label, rule thiếu/quá rộng, port/protocol, policyTypes, default-deny. Ma trận §6 và K1 cung cấp cơ sở ban đầu; **chưa coi các nhóm này là taxonomy lỗi thực tế đã được chứng minh**. Nhóm chỉ có cơ sở đặc tả được đánh dấu synthetic/specification-derived; không gán tần suất thực tế từ Inside Job hoặc Configuration Defects.

Ground truth được người xây case và người review suy luận từ TAM, cấu hình trước/sau và ngữ nghĩa chính sách, **trước khi chạy NetPolGuard**. Kiểm tra chéo bằng phép đo độc lập (fixture nguồn hoặc Kubesonde/NetAssert ở tập tương thích), cộng kiểm tra listener và quan sát CNI khi cần. Không lấy output full-matrix làm nhãn chuẩn cho chính RQ1. Bất đồng được lưu và giải quyết bằng bằng chứng; không loại case chỉ vì NetPolGuard dự đoán sai.

Trạng thái case: valid-changing; equivalent/no-effect; invalid/API-rejected; inconclusive. Chỉ valid-changing có nhãn chắc chắn vào recall chính. Equivalent và baseline không đổi làm negative controls cho FPR. Báo số lượng và lý do loại của mọi trạng thái; không loại hậu kiểm để nâng metric. Label change làm mất Service endpoint phải được tách lỗi dịch vụ với lỗi policy, hoặc xếp confounded; không gọi mọi mất kết nối là lỗi NetworkPolicy.

## 7. Đối chứng và heuristic được đánh giá

**B0 bắt buộc:** NetPolGuard full-matrix với cùng probe engine/config, là đối chứng RQ2. **B1:** change-aware với closure phụ thuộc. **B2:** heuristic đơn giản chỉ chọn quan hệ trực tiếp chạm resource/selector thay đổi, dùng ablation để đo ích lợi mở rộng phụ thuộc. B2 dùng cùng input và probe engine, không được dùng ground truth.

B1 lấy hợp của đối tượng/quan hệ được chọn ở trạng thái trước và sau; bao gồm thêm/xóa/đổi label/namespace, ingress và egress ở cả hai đầu, Service→endpoint dependency. Selector rộng, default-deny hay thay đổi không phân tích được thì fallback full-matrix. Ghi lý do chọn/bỏ và fallback, không coi fallback là case bị loại khỏi đánh giá chi phí. Đây là mô tả phạm vi thuật toán cần hiện thực ở Job 3.1/3.2, **không bảo đảm soundness**.

Không dùng đo full-matrix sau cùng làm thông tin đầu vào B1/B2. Tập quan hệ không probe có trạng thái untested, không tạo OAM allow/deny giả. CI change-aware chỉ được ghi “không thấy drift trong scope đã đo”; full pass đòi toàn TAM. Pipeline có thể dùng scope gate đã công bố nhưng không đổi tên thành xác minh toàn ứng dụng.

**Đối chứng công cụ ngoài:** ưu tiên Kubesonde vì gần runtime/expected [P7, §2.4–3.1, tr. 4–5], NetAssert làm lựa chọn thay thế theo T3 nếu không tương thích. Thực hiện khảo sát khả thi ở pilot với cùng tập quan hệ, timeout và endpoint; báo ma trận tính năng, chuyển đổi oracle và phần không hỗ trợ. Không giả vờ đã chạy hoặc so sánh trực tiếp thời gian nếu scope khác nhau. Cyclonus là đối chứng policy-conformance/CI về khái niệm [T2], không thay TAM oracle. NPV/Kano/Verikube và ATPG là đối chiếu phương pháp; không bắt buộc tái triển khai tất cả để hoàn thành luận văn.

## 8. Thiết kế thí nghiệm

| Mã | Mục đích và đơn vị | Quy trình, đầu ra và điều kiện |
|---|---|---|
| E0 — pilot/độ hợp lệ | Fixture nhỏ: allow/deny, TCP/UDP, hai hướng, cùng/khác namespace/node, Service selector trùng probe, lỗi listener/readiness. | Kiểm chứng identity, đo indeterminate/FPR, chốt timeout/concurrency/settle; so với nguồn fixture. Fail identity hoặc control thì sửa phép đo trước E1, không tiếp tục tạo số liệu accuracy sai. |
| E1 — RQ1 | Case mutation × app × scale đủ điều kiện; full-matrix. | Reset baseline trước mỗi case; ba lần chạy độc lập để đo ổn định. Thu confusion matrix và raw attempts. Không lấy ba lần lặp làm ba mutation độc lập. |
| E2 — RQ2 | Cặp/triple B0/B1/B2 trên cùng case và snapshot. | Reset giữa chiến lược, đảo thứ tự bằng seed; cùng ngân sách/concurrency/timeout. Thu count, planning/probe/total time, recall, skip/fallback. Tách biến đổi hẹp, selector rộng, no-op, thay label/namespace và thay đổi không hỗ trợ. |
| E3 — CI | PR mẫu không đổi hành vi, over, under, lỗi đầu vào, lỗi hạ tầng. | Môi trường tạm tối thiểu có đủ scope/phụ thuộc; giữ log và artifact JSON/Markdown. CI quyết định xác định; drift và inconclusive đều không báo pass nhưng có reason khác nhau. Đo setup/deploy/wait/NetPolGuard/cleanup riêng. Không deploy Train Ticket large cho mỗi PR. |
| E4 — RQ3 | Case drift có ground truth; cùng case cho AI/rule-based. | Patch trong môi trường cô lập, validate và rerun **full TAM**; lưu đề xuất đầu tiên kể cả lỗi/abstain. Human review sau xác minh; không auto-merge. |

**Quy mô mẫu định trước:** pilot 2 case mỗi nhóm khả thi, không dùng trong tập chính. Mục tiêu tập chính: 10 mutation độc lập mỗi nhóm mỗi app, tối đa 9 nhóm × 3 app × 10 = 270 case nền; không giả định đủ 270. Tối thiểu 5 case hợp lệ để tóm tắt riêng một nhóm/app; ít hơn vẫn báo dạng case study, không gộp để che thiếu mẫu. Case port/protocol phải thỏa listener thực và phạm vi hỗ trợ; không ép tạo mutation vô nghĩa để đạt quota. Công bố ma trận quota đạt/không đạt và lý do.

E1 chạy trên cấu hình đánh giá chính mỗi app. E2 dùng tập con phân tầng cố định trước khi xem kết quả chính: mục tiêu 3 case/nhóm/app, giữ cả broad-change và no-op; chạy cùng case ở các scale khả thi, 10 lần lặp cặp mỗi cấu hình. Chỉ báo p95 mô tả khi ô thống kê có ít nhất 20 quan sát thời gian; không coi p95 từ 10 lần là ước lượng ổn định. E3 tối thiểu ba lần/mẫu. E4 mục tiêu 30 case, cân bằng app/nhóm/hướng drift trong phần khả thi, ba lần gọi độc lập/model nếu ngân sách cho phép; cùng case là đơn vị thống kê, không nhân ba cỡ mẫu.

Tách pilot/tuning và evaluation theo **case/template và vị trí mutation**, tránh chỉ đổi seed mà vẫn cùng mẫu prompt/rule. Khóa taxonomy, manifest, TAM, tập mẫu và tiêu chí loại trước E1/E2/E4. Nếu pilot cho thấy quota hoặc chi phí không khả thi, lập amendment có ngày/lý do trước tập chính; giữ số liệu pilot riêng. Không dùng optional stopping theo mức đẹp của kết quả.

## 9. Metric và phân tích

### 9.1 Độ chính xác

Đơn vị chính: quan hệ logic × case × lần chạy, với nhãn ground truth ở quan hệ. Dương tính là có drift. TP: đúng phát hiện quan hệ drift; FP: báo drift ở quan hệ không drift; FN: quan hệ drift không được phát hiện; TN: quan hệ không drift không bị báo. Định nghĩa đánh giá này không biến quan hệ untested thành một quan sát mạng thành công.

- Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = 2TP/(2TP+FP+FN); FPR = FP/(FP+TN).
- Đối với change-aware, quan hệ drift bị bỏ qua tính FN; không thu hẹp mẫu số recall xuống tập đã probe. Báo coverage = quan hệ đã có kết quả đủ điều kiện / toàn TAM.
- Báo confusion matrix ba lớp match/over/under. Phát hiện đúng drift nhưng sai hướng vẫn là lỗi phân loại hướng; binary detection metric một mình không đủ.
- Indeterminate không được âm thầm bỏ: báo tỷ lệ và reason; metric phân loại trên tập đo đủ điều kiện kèm mẫu số; thêm recall bảo thủ trên toàn tập có ground truth, xem drift indeterminate là chưa phát hiện. Với FPR, báo riêng tỷ lệ CI bị chặn vì hạ tầng để không làm FPR policy trông tốt giả tạo.
- Detection ở cấp mutation: tỷ lệ case phát hiện ít nhất một quan hệ bị ảnh hưởng; báo thêm tỷ lệ phát hiện **tất cả** quan hệ bị ảnh hưởng. Không thay relation recall bằng mutation hit rate.
- Khi mẫu số bằng 0 ghi N/A và count, không mặc định bằng 1. Báo micro tổng và macro theo nhóm/app, cùng số case và quan hệ.

### 9.2 Chi phí và đánh đổi

Nêu riêng: số quan hệ logic chọn; số phép thử endpoint/node; số lần kết nối thực kể cả retry; số probe Pod; thời gian planning, probe, readiness/settle và tổng. N = số lần kết nối thực là metric count chính; thêm count không retry để giải thích nhiễu.

Reduction_probe = 100 × (N_full − N_change)/N_full; reduction_time tương tự với T. T_full = 0 hoặc N_full = 0 thì N/A. Giữ giá trị âm. ΔRecall = Recall_change − Recall_full trên cùng ground truth; không gọi full-matrix luôn 100%. Thời gian E2 chính tính từ bắt đầu phân tích diff/snapshot tới report (gồm planner và tạo probe); deploy/reset ứng dụng đo riêng. Tổng pipeline E3 gồm mọi giai đoạn để tránh đánh đồng tiết kiệm probe với tiết kiệm CI.

Đảo thứ tự chạy, giữ resource budget cố định, ghi tải nền/node placement; trình bày paired difference, median/IQR, CI 95%. Bootstrap 2.000 lần theo **case**, giữ các lần lặp và cặp chiến lược chung một cụm; phân tầng app/nhóm khi đủ mẫu. Không xem hàng triệu packet là hàng triệu quan sát độc lập. Nếu mẫu quá nhỏ, báo phân bố và counts, không khẳng định ý nghĩa thống kê. H2 cần cùng lúc xem chi phí và recall; biểu đồ Pareto theo app/scale, breakdown misses và fallback.

### 9.3 Chất lượng bản vá

Mỗi case đầu vào được chấm tuần tự: trả output parse được → YAML hợp lệ → API chấp nhận → target drift fixed → không có drift mới → toàn TAM match không indeterminate. **Verified success** yêu cầu tất cả điều kiện; patch không đổi gì hoặc làm xóa/đổi TAM, workload, namespace để né test không được chấp nhận.

Mẫu số chính là toàn bộ case được giao, bao gồm abstain/no-output/timeout; thêm tỷ lệ theo từng tầng để thấy lỗi ở đâu. So AI/rule-based trên tập giao nhau mà rule có thể xử lý, đồng thời báo coverage và tỷ lệ toàn tập. Báo target-fix riêng với no-new-drift; “không có drift mới” chỉ trong TAM được đo, không phải chứng minh an toàn toàn hệ thống. Cặp so sánh theo case; human review acceptance là chỉ số riêng sau verified success.

## 10. Remediation hỗ trợ và chống rò rỉ đáp án

Theo Note Phase 1 dòng 11, Qwen local và Gemini là lựa chọn đã được nhóm ghi nhận. Giữ làm ứng viên triển khai; không ghi version/model ID chưa chọn là đã pin. Đối chứng bắt buộc là rule-based xác định được, có quyền abstain, không ép xử lý mọi lỗi.

Cùng cấp cho hai phương pháp: TAM, mismatch OAM, policy hiện tại, namespace/label/port/protocol và Git diff đã giới hạn. Không cấp mutation ID mang ý nghĩa đáp án, operator label, ground-truth affected set hoặc patch sửa mẫu. Nếu Git diff cho phép khôi phục phiên bản trước, hai bên đều được cùng quyền truy cập; báo riêng baseline **revert known policy change** như đối chứng vận hành, không trộn với rule-based synthesis và không khẳng định AI cần thiết cho lỗi rollback giải quyết được.

Giới hạn patch vào NetworkPolicy trong scope; không sửa TAM hay tắt probe. Một proposal đầu tiên là metric chính. Sửa qua nhiều vòng nếu thử phải thành thí nghiệm phụ, cùng số lượt/ngân sách và báo chi phí. Prompt/rule được khóa sau pilot; lưu model ID/version, tham số sinh, seed nếu có, token/latency, prompt/output và chi phí. Sandbox reset trước mỗi proposal; run full-matrix sau patch, kiểm tra target và toàn bộ phần còn lại. Chỉ trả verified suggestion để con người quyết định.

## 11. Đe dọa tính hợp lệ và biện pháp

| Rủi ro | Kiểm soát và giới hạn còn lại |
|---|---|
| TAM sai/thiếu nghiệp vụ | Review độc lập, căn cứ tài liệu app, version hóa. Không thể tự chứng minh đầy đủ; kết luận luôn trong miền TAM. |
| Ground truth vòng tròn | Nhãn trước phép đo NetPolGuard, người thứ hai review, kiểm tra runtime độc lập; lưu disagreement và case bị loại. Full-matrix không tự làm nhãn chuẩn. |
| Probe khác Pod thật hoặc làm đổi ứng dụng | E0 identity + endpoint membership, cùng/khác node, giới hạn network context; fail điều kiện thì không quảng bá hỗ trợ cấu hình đó. |
| Timeout/DNS/listener/convergence gây nhầm policy | Control và indeterminate; fresh connections, fixed retry, thời gian chờ độc lập oracle. L1 ghi nhận lỗi DNS/race chưa giải quyết [§5.1.4, tr. 51–52]; P2 nêu giới hạn UDP [§6.2, tr. 16–17]. |
| Mutation synthetic, equivalent hoặc lỗi không đơn nhất | Provenance từng case; phân tầng spec-derived/empirical; negative controls; tách confounded/invalid, báo attrition. Chưa đại diện phân bố lỗi production. |
| Tuning leakage và bias chọn case | Tách template pilot/evaluation; freeze heuristic/rule/prompt; giữ failure và fallback trong mẫu số. |
| Scale lẫn với app và replica | Paired scale trong cùng app; báo quan hệ/endpoint/Pod riêng; Train Ticket khác app không chứng minh riêng ảnh hưởng scale. |
| Một CNI/cluster, tải nền | Pin version/resource, randomized paired order, ghi tải; giới hạn ngoại suy ngoài Cilium/NC Cloud. |
| Lặp đo giả tăng sample size | Cluster theo case khi tính bất định; báo số case độc lập và số lần lặp riêng. |
| AI nondeterminism và dễ đoán revert | Lưu raw output, nhiều lần gọi theo case, same-input controls, baseline revert riêng. Hết cảnh báo không mặc nhiên sửa đúng [P6, §6.3, tr. 20]. |

## 12. Tái lập, điều kiện bắt đầu thí nghiệm và bàn giao

Mỗi run phải lưu: timestamp, run ID, commit và dirty-state/diff nếu có, app version/image digest, Kubernetes/Cilium version/config, NC Cloud VM spec/node placement, TAM/baseline/mutant hashes, case/operator/ground-truth revision, strategy/planner revision, timeout/retry/concurrency/settle, seed/order, selected/skipped relations, raw attempts/OAM/diff/reasons, thời gian từng pha, trạng thái control, logs và thông tin AI nếu có. Raw append-only, không ghi đè; processed phải tái tạo từ raw bằng script sau này. Không commit file/model lớn nếu chưa kiểm tra.

Trước E1/E2/E4 phải có: E0 đạt và cấu hình pin; TAM/baseline được review và match; case có nhãn độc lập; tập pilot/evaluation đóng băng; scope unsupported rõ; lịch chạy/seed/budget khóa; báo cáo đủ indeterminate và fallback. Đây là **cổng sẵn sàng thực nghiệm** của các sprint sau, không phải tác vụ triển khai đã hoàn thành.

| Bàn giao sau Job 1.3 | Task nguồn nhận đầu vào | Quyết định đã khóa ở đây |
|---|---|---|
| TAM/OAM/validator/diff/probe | 2.1–2.4 | Oracle, đơn vị quan hệ, indeterminate, identity, readiness (§5). |
| Change Analyzer/Planner | 3.1–3.2 | B0/B1/B2, trước/sau, fallback, untested (§7). |
| Taxonomy và ground truth | 1.2, 3.3–3.4 | Provenance, nhãn độc lập, equivalent/invalid và split (§6, §8). |
| Testbed/app/runner/CI | 4.1–6.3, 7.1 | Baseline, scale, lịch paired, metric và lưu raw (§4, §6, §8–9, §12). |
| Rule-based/AI/sandbox | 7.2–8.3 | Same-input, abstain, full-TAM verification, human gate (§9.3–10). |

**Kết thúc Job 1.3:** research gap có giới hạn bằng chứng; RQ1–3, giả thuyết, phạm vi, đối chứng, thí nghiệm, metric và threats đã xác định. Version triển khai, tính khả thi công cụ ngoài và số case đạt quota sẽ được ghi khi làm các task tương ứng; không dùng các chỗ chưa có dữ liệu để bịa kết quả. Chưa bắt đầu implementation trong lần bàn giao này.
