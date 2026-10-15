# KHẢO SÁT LỖI NETWORKPOLICY VÀ MUTATION TESTING

> Tiếp nối ở tuần 5–6: [Job 3.3](mutation-operators.md) hiện thực tập operator có guard; [Job 3.4](ground-truth-cases.md) xây dựng và kiểm chứng micro-fixture có nhãn dự kiến. Kết quả triển khai được báo cáo riêng, không thay đổi trạng thái lịch sử của bản khảo sát này thành “đã thực nghiệm toàn bộ catalog”.

Chuyên đề nghiên cứu mục 1.2 — Taxonomy lỗi, toán tử đột biến ứng viên và phương pháp xây dựng ground truth cho benchmark Kubernetes.

Ngày biên soạn: 29/09/2026. Phạm vi: networking.k8s.io/v1 NetworkPolicy; đối chiếu với Kubernetes 1.33 cho ví dụ tái lập. Đây là khảo sát tài liệu có định hướng và đề xuất thiết kế benchmark, không phải báo cáo đã thực nghiệm toàn bộ catalog.

## Cách đọc tài liệu

Đây là bản nghiên cứu đầy đủ cho **mục 1.2: Khảo sát lỗi NetworkPolicy và mutation testing**. Các đề xuất áp dụng cho thiết kế benchmark Kubernetes nói chung; mục 16 mới liên hệ với nguyên mẫu NetPolGuard.

| Bạn cần tìm | Đọc phần |
| --- | --- |
| Nắm các loại lỗi và hậu quả | Mục 4–5: mô hình ngữ nghĩa và taxonomy |
| Chọn phép đột biến để triển khai | Mục 6–8 và Phụ lục A: 30 thẻ operator |
| Xây nhãn đúng, tránh đánh giá vòng tròn | Mục 9–11: ground truth, ví dụ và schema |
| Thiết kế thí nghiệm và tính điểm | Mục 12–14: benchmark, chỉ số và giới hạn |
| Kiểm tra nguồn và mức độ bằng chứng | Mục 2–3 và tài liệu tham khảo |

> **Trạng thái:** đây là khảo sát và đề xuất nghiên cứu. Catalog gồm 30 toán tử ứng viên, 6 đối chứng và 4 biến thể ngữ cảnh; không phải tuyên bố đã triển khai hoặc thực nghiệm toàn bộ.

**Thuật ngữ đọc nhanh:** *taxonomy* là hệ thống phân loại lỗi; *mutation operator* là quy tắc biến đổi cấu hình; *mutant* là cấu hình sau biến đổi; *ground truth* là nhãn tham chiếu được xác lập độc lập; *witness* là luồng cụ thể chứng minh tác động của biến đổi.

## Mục lục

- [Tóm tắt](#tóm-tắt)
- [1. Mục tiêu, câu hỏi nghiên cứu và đầu ra](#1-mục-tiêu-câu-hỏi-nghiên-cứu-và-đầu-ra)
- [2. Phương pháp khảo sát và mức độ bằng chứng](#2-phương-pháp-khảo-sát-và-mức-độ-bằng-chứng)
- [3. Tổng hợp công trình và công cụ liên quan](#3-tổng-hợp-công-trình-và-công-cụ-liên-quan)
- [4. Mô hình ngữ nghĩa dùng để phân tích lỗi](#4-mô-hình-ngữ-nghĩa-dùng-để-phân-tích-lỗi)
- [5. Taxonomy lỗi đề xuất](#5-taxonomy-lỗi-đề-xuất)
- [6. Mutation testing áp dụng cho NetworkPolicy](#6-mutation-testing-áp-dụng-cho-networkpolicy)
- [7. Danh mục 30 operator ứng viên](#7-danh-mục-30-operator-ứng-viên)
- [8. Đối chứng và biến thể ngữ cảnh](#8-đối-chứng-và-biến-thể-ngữ-cảnh)
- [9. Phương pháp xây dựng ground truth độc lập](#9-phương-pháp-xây-dựng-ground-truth-độc-lập)
- [10. Các ví dụ suy luận hoàn chỉnh](#10-các-ví-dụ-suy-luận-hoàn-chỉnh)
- [11. Schema hồ sơ mutant và khả năng tái lập](#11-schema-hồ-sơ-mutant-và-khả-năng-tái-lập)
- [12. Thiết kế benchmark cho những sprint tiếp theo](#12-thiết-kế-benchmark-cho-những-sprint-tiếp-theo)
- [13. Chỉ số và quy tắc chấm điểm](#13-chỉ-số-và-quy-tắc-chấm-điểm)
- [14. Nguy cơ ảnh hưởng tính hợp lệ](#14-nguy-cơ-ảnh-hưởng-tính-hợp-lệ)
- [15. Đầu ra bàn giao và tiêu chí hoàn tất mục 1.2](#15-đầu-ra-bàn-giao-và-tiêu-chí-hoàn-tất-mục-12)
- [16. Liên hệ với nguyên mẫu hiện có](#16-liên-hệ-với-nguyên-mẫu-hiện-có)
- [Phụ lục A. Thẻ operator chi tiết](#phụ-lục-a-thẻ-operator-chi-tiết)
- [Phụ lục B. Checklist rà soát một case](#phụ-lục-b-checklist-rà-soát-một-case)
- [Tài liệu tham khảo và mức độ khai thác](#tài-liệu-tham-khảo-và-mức-độ-khai-thác)

---

## Tóm tắt

Một cấu hình NetworkPolicy hợp lệ về cú pháp vẫn có thể cho phép kết nối ngoài ý định, chặn kết nối cần thiết hoặc không tạo ra tác động mà người viết mong muốn. Mutation testing cung cấp cách sinh có kiểm soát các biến thể cấu hình để đánh giá khả năng phát hiện sai lệch của bộ kiểm thử. Khó khăn trọng tâm là một biến đổi YAML không nhất thiết tạo ra một lỗi hành vi: chính sách có thể chồng lấp, selector không chọn workload, cổng không có listener, hoặc quyền thay đổi nằm ngoài phạm vi oracle. Chuyên đề đề xuất taxonomy nhiều chiều, catalog 30 toán tử policy, 6 đối chứng không đổi hành vi và 4 biến thể ngữ cảnh; mỗi toán tử có điều kiện áp dụng, tác động dự kiến, cơ chế che khuất và luồng chứng minh. Phương pháp ground truth tách ý định truy cập, ngữ nghĩa tập policy và quan sát trên cụm; việc chấm điểm không được dùng kết quả của chính công cụ đang đánh giá làm nhãn đúng. Tài liệu còn mô tả các ví dụ suy luận, quy trình thẩm định, schema artifact và thiết kế thí nghiệm phục vụ những sprint triển khai tiếp theo.

Từ khóa: Kubernetes, NetworkPolicy, misconfiguration, mutation testing, semantic equivalence, ground truth, TAM/OAM, regression testing.

## 1. Mục tiêu, câu hỏi nghiên cứu và đầu ra

### 1.1. Mục tiêu của mục 1.2

Mục tiêu là tạo cơ sở có thể kiểm tra lại cho việc xây benchmark: xác định các dạng sai lệch cần phát hiện, lựa chọn cách tạo sai lệch có chủ đích và quy định bằng chứng cần có để một ca thử được coi là có ground truth. Danh sách lỗi phải hữu ích cho thiết kế thí nghiệm, thay vì chỉ gồm các cảnh báo cấu hình chung như “policy quá rộng”.

Đầu ra bắt buộc gồm: taxonomy lỗi; danh mục operator ứng viên; ánh xạ nguồn nghiên cứu tới quyết định thiết kế; quy trình gán nhãn độc lập; các ca minh họa có lập luận; tiêu chí đưa vào/loại khỏi benchmark. Catalog ở phụ lục có thể chuyển thành dữ liệu máy đọc được, nhưng không được hiểu là mọi operator đã có injector hoặc đã chạy trên cluster.

### 1.2. Câu hỏi nghiên cứu

RQ1: Các lỗi quyền truy cập có thể được phân nhóm như thế nào để vừa phản ánh nguyên nhân cấu hình vừa phân biệt hậu quả quan sát được?

RQ2: Tập mutation operators nào bao phủ những nhóm lỗi đó mà vẫn tạo được candidate hợp lệ và có tác động xác định trong một môi trường đã đóng băng?

RQ3: Làm thế nào phân biệt mutant gây lỗi thật, mutant tương đương trong phạm vi đo, mutant bị policy khác che khuất và phép đo thiếu bằng chứng?

RQ4: Ground truth và chỉ số nào cho phép so sánh full-matrix với change-aware mà không ưu ái chiến lược bỏ qua nhiều luồng hoặc chỉ phát hiện một lỗi dễ?

### 1.3. Ranh giới phạm vi

Đơn vị chính là NetworkPolicy chuẩn, Pod/namespace labels, chiều ingress/egress và endpoint L3/L4. RBAC, Pod Security, admission policy, xác thực ứng dụng và cấu hình service mesh là những lớp khác. CiliumNetworkPolicy, policy có thứ tự ưu tiên hoặc deny tường minh thuộc profile mở rộng; không đưa ngữ nghĩa của chúng vào mô hình allow hợp của NetworkPolicy chuẩn.

Tài liệu tập trung vào lỗi có thể đánh giá trên một tập luồng hữu hạn. Nó không khẳng định có thể chứng minh an toàn của toàn bộ Internet, mọi cổng, mọi replica hoặc mọi giao thức từ vài probe. Những điểm cần thiết để đánh giá tính sẵn sàng của ứng dụng nhưng nằm ngoài NetworkPolicy được đưa vào nhóm ngữ cảnh, không trộn vào số lượng lỗi policy.

## 2. Phương pháp khảo sát và mức độ bằng chứng

### 2.1. Cách tìm và chọn nguồn

Khảo sát được thực hiện ngày 29/09/2026 qua các truy vấn kết hợp “Kubernetes NetworkPolicy verification”, “network misconfiguration”, “mutation testing”, “equivalent mutants”, “Kano”, “Verikube” và “ground truth”. Ưu tiên tài liệu Kubernetes/Cilium chính thức, bài báo do tác giả hoặc nhà xuất bản cung cấp và repository chính thức của công cụ. Tài liệu Kubernetes 1.33 được dùng cho ví dụ versioned; tài liệu API hiện hành chỉ được đối chiếu ở các trường đã nằm trong profile nghiên cứu.

Tiêu chí chọn là có ít nhất một đóng góp liên quan đến ngữ nghĩa policy, lỗi cấu hình mạng, phân tích reachability, kiểm thử thực thi hoặc phương pháp mutation. Loại khỏi cơ sở lập luận các bài quảng cáo không có phương pháp, trao đổi diễn đàn chưa kiểm chứng, hướng dẫn chỉ nói “mở tất cả để sửa lỗi”, và tài liệu về loại policy khác mà không phân biệt phạm vi.

Đây không phải systematic literature review: chưa thực hiện truy vấn đầy đủ trên mọi thư viện học thuật, chưa sàng lọc mù nhiều người và chưa có sơ đồ PRISMA. Không đưa ra số lượng toàn bộ nghiên cứu đã xuất bản hoặc tuyên bố đây là taxonomy đầy đủ của lỗi ngoài thực tế. Mức đọc từng nguồn được ghi rõ để tránh suy diễn từ abstract thành kết quả đã kiểm tra toàn văn.

### 2.2. Phân loại nguồn và cách sử dụng

| Nhóm bằng chứng | Vai trò | Giới hạn sử dụng |
| --- | --- | --- |
| Đặc tả/API chính thức | Chốt ngữ nghĩa cấu hình | Không chứng minh lỗi đó phổ biến trong thực tế |
| Bài nghiên cứu thực nghiệm | Cho biết hiện tượng và phạm vi dữ liệu tác giả khảo sát | Không chuyển tỷ lệ của nghiên cứu khác thành tỷ lệ lỗi của benchmark này |
| Nghiên cứu verification | Gợi ý mô hình reachability và phân tích thay đổi | Không thay thế ý định của người phát triển |
| Tài liệu/mã nguồn công cụ | Đối chiếu năng lực và phương pháp kiểm tra | README không tương đương bằng chứng hiệu năng độc lập |
| Suy luận và đề xuất của chuyên đề | Tạo operator, fixture, witness và quy trình benchmark | Cần thẩm định và thực nghiệm trước khi coi là catalog đã xác nhận |

Mọi operator M01–M30 trong tài liệu là đề xuất của chuyên đề dựa trên ngữ nghĩa và vấn đề từ tài liệu. Mã M không phải định danh lấy nguyên từ một bài báo. Các dẫn chiếu đi kèm operator chỉ ra cơ sở kỹ thuật/động cơ, không hàm ý nguồn đó công bố đúng operator này hoặc xác nhận tần suất xuất hiện của nó.

## 3. Tổng hợp công trình và công cụ liên quan

### 3.1. Cơ sở mutation testing

Jia và Harman trình bày mutation testing như một hướng kiểm thử dựa trên lỗi nhân tạo và tổng hợp quá trình phát triển của lĩnh vực [4]. Chuyên đề kế thừa các khái niệm operator, mutant, killed/survived và vấn đề mutant tương đương; không giả định operator của ngôn ngữ lập trình có thể dùng nguyên trạng cho YAML hay policy.

Just và cộng sự khảo sát quan hệ giữa phát hiện mutant và lỗi thật trên 357 lỗi trong 5 ứng dụng nguồn mở, báo cáo tương quan có ý nghĩa sau khi xét ảnh hưởng của coverage [5]. Kết quả này là động cơ cho việc dùng mutation như một phương pháp đánh giá, không chứng minh sẵn rằng 30 operator NetworkPolicy ở đây đại diện đầy đủ cho lỗi vận hành Kubernetes. Benchmark cần công bố riêng nguồn gốc lỗi thật và lỗi được gieo có chủ đích.

### 3.2. Verification cho mạng container

Kano mô hình hóa quyền kết nối theo labels, hỗ trợ constraints và incremental verification; bài báo cũng xét những ràng buộc như cô lập, khả năng truy cập và policy dư thừa [6]. Bài học áp dụng là phải đánh giá quan hệ quyền hiệu lực và giữ ngữ cảnh khi cấu hình thay đổi. Không lấy kết quả tính reachability của Kano làm bằng chứng rằng datapath đang thực thi đúng tại thời điểm probe.

Verikube đề xuất cấu trúc đồ thị để kiểm chứng policy mạng container và xử lý ngữ nghĩa Cilium Policy [7]. Trong khảo sát này chỉ xác minh trang bài báo/abstract của nhà xuất bản, nên không suy diễn chi tiết thuật toán hay danh mục lỗi ngoài nội dung đó. Công trình nhắc rằng mô hình đúng cho NetworkPolicy chuẩn chưa chắc đúng cho policy mở rộng của CNI.

### 3.3. Lỗi mạng ngoài thực tế

Inside Job khảo sát 287 ứng dụng nguồn mở và báo cáo 634 misconfigurations trong phạm vi nghiên cứu của tác giả [8]. Các nhóm của bài gồm bất nhất về cổng, label collision, tham chiếu Service, thiếu policy và host-network binding. Đây là lỗi cấu hình mạng Kubernetes rộng hơn lỗi trong chính đối tượng NetworkPolicy; không được gọi toàn bộ 634 trường hợp là lỗi NetworkPolicy. Chuyên đề dùng nghiên cứu này để bổ sung nhóm ngữ cảnh và yêu cầu kiểm tra listener/labels, không suy ra thứ hạng phổ biến cho từng operator M.

### 3.4. Công cụ tham chiếu và sự khác nhau về oracle

| Nguồn/công cụ | Nội dung được xác minh | Vai trò dự kiến trong nghiên cứu |
| --- | --- | --- |
| netpol-analyzer [9] | Phân tích connectivity của tài nguyên cấu hình Kubernetes | Đối chiếu tĩnh độc lập sau khi chốt phiên bản và tập tính năng |
| illuminatio [10] | Sinh và chạy ca kiểm thử dựa trên policy; repository ghi đã archived | Tham khảo kiến trúc đo thực thi; không dùng như khuyến nghị công cụ còn được bảo trì |
| Cyclonus [11] | Bộ công cụ kiểm tra/khảo sát hành vi NetworkPolicy | Tham khảo các ca ngữ nghĩa; phải kiểm chứng capability trước khi tích hợp |
| Kubernetes netpol e2e v1.33.0 [12] | Mã ca kiểm thử mạng theo policy của dự án Kubernetes | Cơ sở chọn fixture kiểm tra đặc tả; không thay thế intent của một ứng dụng cụ thể |

Kiểm tra “CNI có thực thi cấu hình này không?” khác với kiểm tra “cấu hình này có đúng ý định không?”. Nếu test được sinh trực tiếp từ policy lỗi rồi xác nhận datapath tuân theo policy đó, công cụ có thể hoàn thành nhiệm vụ thứ nhất mà không phát hiện nhiệm vụ thứ hai. Đây là lý do cần TAM hoặc bộ constraints do người phát triển khai báo độc lập.

### 3.5. Khoảng trống cần giải quyết trong phạm vi đề tài

Từ các nguồn trên, chuyên đề chọn một hướng thiết kế: benchmark regression theo intent, sử dụng mutant có nhãn ở mức luồng, giữ riêng tính đúng cú pháp, tính đúng ngữ nghĩa và khả năng quan sát trên cụm. Đề xuất này không phải tuyên bố “chưa có công trình nào làm tương tự”. Đóng góp cần được chứng minh bằng việc catalog có truy vết, ground truth không vòng tròn và cách đánh giá không che giấu luồng bị bỏ qua.

## 4. Mô hình ngữ nghĩa dùng để phân tích lỗi

### 4.1. Ký hiệu và tập luồng hữu hạn

Gọi P là toàn bộ tập policy; I là inventory Pod/namespace/endpoint đã đóng băng; F là universe gồm các luồng f = (nguồn, đích, cổng, giao thức). A(f) là ý định allow/deny trong TAM. E(P,I,f) là quyền hiệu lực do mô hình policy xác định, với giả định profile chuẩn và các ngoại lệ ngoài mô hình đã được loại trừ. O(f) là quan sát allowed/denied/inconclusive trên cụm.

Ba lớp có vai trò khác nhau: A mô tả điều cần đúng; E mô tả điều cấu hình cho phép; O mô tả điều phép thử nhìn thấy. Nếu A khác E thì có lỗi cấu hình theo intent. Nếu E khác O thì có thể do thực thi, ứng dụng, định tuyến, hội tụ hoặc sai mô hình; không tự sửa A cho khớp O.

### 4.2. Công thức trong profile NetworkPolicy chuẩn

Đặt Sel_in(P,d) là tập policy chọn Pod đích d và có hiệu lực ingress. Quyền ingress bằng true nếu tập này rỗng; nếu không rỗng, bằng OR của các ingress rule phù hợp từ mọi policy trong tập. Xây Sel_out(P,s) tương tự cho nguồn s và egress. Trong phạm vi kết nối Pod-to-Pod mới, không hostNetwork và không ngoại lệ node, E(P,I,f) = In(P,I,f) AND Out(P,I,f). Ngữ nghĩa cộng dồn là cơ sở của mô hình này [1,2].

Vì vậy, thêm một policy có thể gây cô lập mới; xóa một policy có thể mất allow hoặc mất cô lập. Suy luận “thêm rule luôn an toàn” hay “xóa policy luôn chặn chặt hơn” đều không đúng nếu không nêu điều kiện. Thứ tự tài nguyên YAML không phải thứ tự ưu tiên của NetworkPolicy chuẩn.

### 4.3. Quy tắc diễn giải phải kiểm tra trước khi sinh mutant

Selector gồm nhiều yêu cầu được kết hợp theo AND [3]. Trong peer của NetworkPolicy, namespaceSelector và podSelector cùng một phần tử phải được hiểu khác với hai phần tử riêng. Đồng thời, danh sách rule rỗng và một rule rỗng khác nhau: ingress: [] không đồng nghĩa ingress: [{}]. Trường from/to hoặc ports rỗng trong một rule không được suy luận như “không peer/cổng nào”. Cần đọc các trường theo API và đối chiếu fixture kiểm thử [2,12].

Khi không ghi policyTypes hoặc protocol, phải lấy cấu hình sau defaulting làm đầu vào ngữ nghĩa. Không tự đoán từ hình thức YAML. Với candidate không hợp lệ, dry-run phía server kiểm tra đường xử lý API nhưng chưa chứng minh policy có tác động lên mạng [16].

### 4.4. Phân biệt sai lệch cấu hình và lỗi đo

Một cổng containerPort được khai báo không đủ chứng minh có tiến trình lắng nghe. Cổng Service cũng không nhất thiết bằng targetPort của Pod [15]. Vì vậy, mutation đổi 8080 thành 9090 có thể làm mất quyền trên 8080, nhưng phép kết nối thất bại tới 9090 chưa chứng minh policy không mở quyền tới 9090. Muốn thử quyền đó cần endpoint kiểm soát được hoặc giữ kết luận ở mức mô hình tĩnh.

Việc chờ ứng dụng và CNI hội tụ thuộc tính hợp lệ của phép đo. Trong Cilium, endpoint có các trạng thái liên quan đến identity và tái tạo cấu hình trước khi ready [13]. Đây là cơ sở bổ sung barrier, không phải lý do dùng timeout đơn lẻ làm nhãn policy-denied.

## 5. Taxonomy lỗi đề xuất

### 5.1. Phân loại theo hậu quả

| Mã hậu quả | Định nghĩa trên F | Ví dụ |
| --- | --- | --- |
| OP — Over-Permissive | A(f)=deny nhưng E(P,I,f)=allow | Outsider được kết nối vào API |
| OR — Over-Restrictive | A(f)=allow nhưng E(P,I,f)=deny | Frontend mất quyền gọi API |
| MIXED | Cùng candidate có cả OP và OR trên các luồng khác nhau | Đổi peer từ frontend sang outsider |
| NO-DELTA-F | Quyền không đổi trong universe đang xét | Rule bị allow khác che khuất |
| INVALID/UNSUPPORTED | Candidate/API hoặc backend không đáp ứng profile | Port sai miền; analyzer không hỗ trợ named port |
| INCONCLUSIVE | Không đủ bằng chứng quan sát để chốt kết quả | Exec lỗi, rollout hoặc không có verdict |

OP/OR là hậu quả, không phải root cause. INCONCLUSIVE là trạng thái bằng chứng, không phải một loại lỗi policy. NO-DELTA-F không chứng minh tương đương trên mọi cổng, địa chỉ hay topology.

### 5.2. Phân loại theo nguyên nhân cấu hình

| Mã | Nhóm nguyên nhân | Rủi ro/câu hỏi trọng tâm | Operator liên quan |
| --- | --- | --- | --- |
| T01 | Chọn sai workload đích | Sai tập chịu cô lập và allow | M01–M04 |
| T02 | Chọn sai peer | Cho sai hoặc bỏ sót nguồn/đích hợp lệ | M05–M08 |
| T03 | Phạm vi namespace | Rò quyền liên namespace hoặc policy đặt sai nơi | M09–M10, M29 |
| T04 | Nhầm phép logic hoặc cấu trúc rỗng | AND/OR, bỏ ràng buộc, [] so với [{}] | M11–M13, M30 |
| T05 | Cổng, protocol và dải cổng | Sai endpoint, mở rộng/thu hẹp transport | M14–M21 |
| T06 | Sự tồn tại policy và trạng thái cô lập | Mất isolation hoặc mất grant | M22–M23 |
| T07 | Chiều lưu lượng và policyTypes | Cô lập nhầm hướng hoặc thiếu hướng bảo vệ | M24–M26 |
| T08 | CIDR và ngoại lệ địa chỉ | Vùng IP được cho phép sai, phụ thuộc NAT | M27–M28 |
| T09 | Tương tác/dư thừa giữa policy | Mutation bị che khuất; thay đổi không tạo lỗi | Áp dụng xuyên M01–M30; C03–C06 |
| T10 | Drift giữa cấu hình và workload | Labels, namespace, Service hoặc listener thay đổi | X01–X04 |
| T11 | Bất hợp lệ và lệch capability | Không được API/CNI/analyzer hỗ trợ | Tách thành tập validator/unsupported |
| T12 | Bất ổn thực thi và phép đo | Policy chưa có hiệu lực, mất telemetry, probe không đại diện | Đối chứng reliability, không phải mutant policy thuần |

Taxonomy này do chuyên đề tổng hợp; chưa có dữ liệu đủ để xếp thứ hạng phổ biến hay xác suất cho T01–T12. Một ca có thể mang nhiều nhãn nguyên nhân, nhưng cần chỉ định nguyên nhân chính và ghi lại cơ chế tương tác để tránh đếm trùng.

### 5.3. Mức độ nghiêm trọng và giá trị nghiên cứu

Không gán severity chỉ theo kích thước diff hoặc số luồng đổi quyền. Mở quyền tới dữ liệu nhạy cảm và chặn dependency thiết yếu cần được xem xét theo bối cảnh ứng dụng. Các ca có nhiều luồng bị ảnh hưởng thường dễ phát hiện hơn và không nên chiếm toàn bộ benchmark. Cần có ca nhỏ, chỉ một witness, cùng ca chồng lấp và ca không đổi hành vi.

## 6. Mutation testing áp dụng cho NetworkPolicy

### 6.1. Định nghĩa operator và mutant

Operator μ biến cấu hình baseline P₀ thành candidate Pₘ theo một quy tắc xác định. Mutant là một trường hợp cụ thể của operator, gắn với baseline, vị trí và tham số. Một operator có thể sinh nhiều mutant; một mutant không mặc nhiên là một lỗi. Đặt Δ_F(m) = {f thuộc F: E(P₀,I,f) khác E(Pₘ,I,f)}.

Một mutant bậc một ở đây là một sai sót ngữ nghĩa có chủ đích, không nhất thiết chỉ một thao tác JSON Patch. Ví dụ đổi hướng policy hợp lệ có thể phải sửa policyTypes và tên trường từ from thành to. Phải công bố số sửa đổi cấu trúc để người đọc không nhầm với khái niệm chỉ thay đúng một token. Mutant bậc cao kết hợp nhiều operator chỉ được đưa vào sau khi các thành phần đã được thẩm định.

### 6.2. Mutant tương đương, bị che khuất và ngoài phạm vi

Tương đương toàn cục nghĩa là không đổi hành vi trên toàn miền quan tâm; chứng minh điều này có thể khó và không được suy ra từ vài probe [4]. Benchmark hữu hạn nên dùng thuật ngữ “tương đương trên F” khi chỉ biết Δ_F rỗng. Phải ghi riêng lý do: biến đổi chỉ hình thức; grant bị policy khác che; selector không khớp; hoặc quyền thay đổi nằm ngoài F.

Một mutant có Δ_F khác rỗng nhưng không vi phạm TAM chỉ có thể xuất hiện khi baseline chưa trùng TAM hoặc intent/profile đang được sửa. Benchmark hồi quy ở đây yêu cầu baseline E(P₀,I,f)=A(f) cho mọi f thuộc F; khi điều kiện này đạt, thay đổi quyền trên F sẽ tạo sai lệch tương ứng. Không để baseline có lỗi sẵn rồi gán mọi sai lệch sau mutation cho chính mutation.

### 6.3. Nguyên tắc xây catalog

Mỗi mục phải có ID, vị trí AST, phép biến đổi, tiền điều kiện, hậu quả có điều kiện, tình huống masking, witness và nguồn. Ưu tiên operator hợp lệ với API nhưng sai theo intent; candidate cú pháp sai được lưu ở bộ validator riêng. Tham số được lấy từ fixture để bảo đảm có Pod/cổng phân biệt trước–sau, thay vì sinh nhãn ngẫu nhiên khiến hầu hết mutant không chọn gì.

Catalog không đặt expectedClass cố định ở cấp operator. Ví dụ M22 có thể là OP, OR hoặc NO-DELTA-F. Nhãn đúng chỉ được đặt ở cấp mutant cụ thể sau khi xét toàn bộ P và I. Việc này là điều kiện để benchmark có giá trị hơn một danh sách YAML diff.

## 7. Danh mục 30 operator ứng viên

P0/P1/P2 dưới đây là thứ tự triển khai nghiên cứu đề xuất, không phải mức severity, tần suất lỗi hoặc xác nhận operator đã được hiện thực. Tập P0 ưu tiên fixture nhỏ, port số và tác động dễ chứng minh. Các trường hợp namespaceSelector, CIDR, named port hoặc cấu trúc backend chưa hỗ trợ phải có profile và oracle thích hợp trước khi chạy.

| ID | Operator | Nhóm | Ưu tiên |
| --- | --- | --- | --- |
| M01 | Đổi giá trị selector của đích | T01 | P0 |
| M02 | Bỏ điều kiện selector của đích | T01 | P1 |
| M03 | Thêm điều kiện selector của đích | T01 | P1 |
| M04 | Đặt selector đích rỗng | T01 | P1 |
| M05 | Thêm peer được phép | T02 | P0 |
| M06 | Xóa peer được phép | T02 | P0 |
| M07 | Nới selector của peer | T02 | P1 |
| M08 | Siết selector của peer | T02 | P1 |
| M09 | Nới phạm vi namespace của peer | T03 | P1 |
| M10 | Siết hoặc đổi namespace của peer | T03 | P1 |
| M11 | Biến AND namespace/Pod thành OR | T04 | P1 |
| M12 | Biến OR namespace/Pod thành AND | T04 | P1 |
| M13 | Bỏ toàn bộ giới hạn peer | T04 | P0 |
| M14 | Thay cổng số | T05 | P0 |
| M15 | Thêm cổng được phép | T05 | P1 |
| M16 | Xóa một cổng được phép | T05 | P1 |
| M17 | Bỏ giới hạn cổng | T05 | P0 |
| M18 | Đổi giao thức | T05 | P1 |
| M19 | Đổi tên cổng | T05 | P2 |
| M20 | Mở rộng dải cổng | T05 | P2 |
| M21 | Thu hẹp dải cổng | T05 | P2 |
| M22 | Xóa một NetworkPolicy | T06 | P0 |
| M23 | Thêm cô lập ở một hướng | T06 | P0 |
| M24 | Bỏ cô lập ingress trong policyTypes | T07 | P0 |
| M25 | Bật cô lập egress mà thiếu allow | T07 | P0 |
| M26 | Đặt allow ở sai hướng | T07 | P1 |
| M27 | Nới CIDR của ipBlock | T08 | P2 |
| M28 | Bỏ ngoại lệ CIDR | T08 | P2 |
| M29 | Triển khai policy sang namespace khác | T03 | P1 |
| M30 | Đổi tập rule rỗng thành rule không ràng buộc | T04 | P0 |

Các thẻ chi tiết ở Phụ lục A là phần bắt buộc khi đưa một operator vào benchmark. Bảng tóm tắt chỉ dùng để tra cứu, không đủ làm ground truth.

## 8. Đối chứng và biến thể ngữ cảnh

### 8.1. Sáu đối chứng không đổi hành vi

| ID | Đối chứng | Điều kiện để gán trung tính |
| --- | --- | --- |
| C01 | Đảo thứ tự peer/rule/port | Không thay đổi phần tử hay cấu trúc AND/OR; so sánh ngữ nghĩa sau chuẩn hóa. |
| C02 | Thêm metadata mô tả | Chỉ annotation không được controller/CNI dùng để thay đổi hành vi; không tự xem mọi annotation là vô hại. |
| C03 | Lặp lại rule cho phép giống hệt | Giữ nguyên selector, policyTypes và toàn bộ rule; nhận diện duplicate ngữ nghĩa. |
| C04 | Thêm policy tương đương đang tồn tại | Tên mới, cùng namespace/spec, không làm đổi tập endpoint hay lớp policy ngoài phạm vi. |
| C05 | Ghi tường minh giá trị mặc định | Đối chiếu bản server-defaulted trước/sau; không đoán mặc định của policyTypes từ YAML thô. |
| C06 | Xóa policy đã chứng minh dư thừa | Phải chứng minh giữ nguyên cả trạng thái isolation và allow ở mọi luồng thuộc F; không chỉ kiểm tra rule bị bao phủ. |

Các đối chứng này dùng để đo false positives. Chỉ gán nhãn trung tính sau khi kiểm tra điều kiện riêng, đặc biệt với annotation do controller sử dụng hoặc policy bị cho là dư thừa. Số đối chứng không được trộn vào mẫu số mutation score của tập lỗi.

### 8.2. Bốn biến thể ngữ cảnh

| ID | Biến thể | Phạm vi đánh giá |
| --- | --- | --- |
| X01 | Đổi labels của workload | Biến đổi inventory riêng; kiểm tra identity, nguồn đại diện và selector, không gộp với mutation chỉ policy. |
| X02 | Đổi labels của namespace | Ảnh hưởng namespaceSelector; snapshot namespace phải được khóa và so sánh. |
| X03 | Đổi Service selector/targetPort | Lỗi đường Service; cần oracle riêng cho Service/DNS, không gọi mọi lỗi này là NetworkPolicy. |
| X04 | Listener chưa sẵn sàng hoặc rollout giữa phép đo | Đối chứng độ tin cậy; kỳ vọng Inconclusive hoặc hủy run, không tính là mutant policy bị phát hiện. |

Các biến thể X có thể hữu ích cho kiểm thử hồi quy, nhưng không thuộc tập “chỉ sửa NetworkPolicy”. Giữ thành nhóm riêng giúp xác định change-aware phải fallback khi inventory hay tài nguyên Service thay đổi. Không tính nhầm thành lợi ích tối ưu chỉ-policy.

### 8.3. Candidate không hợp lệ

Một bộ validator riêng nên có port ngoài 1..65535, protocol không thuộc tập API chấp nhận, endPort nhỏ hơn port và cấu trúc selector sai kiểu. Kỳ vọng của các ca này là bị từ chối trước phép đo. Chúng không được tính như một mutant hành vi bị network tester phát hiện; nếu tính chung, một bộ parser tốt có thể làm mutation score tăng mà không đo được quyền mạng.

## 9. Phương pháp xây dựng ground truth độc lập

### 9.1. Ba lớp nhãn cần lưu

Lớp ý định là A(f), do người phát triển/nhóm nghiên cứu xác lập từ yêu cầu và sơ đồ dependency, không tự suy ra từ policy đang kiểm tra. Lớp ngữ nghĩa là E(P,I,f), được lập luận theo đặc tả hoặc mô hình độc lập. Lớp thực thi là O(f), dùng để kiểm tra phép đo và sự phù hợp của môi trường. Không xem một trong ba lớp có thể thay thế hoàn toàn hai lớp còn lại.

Ground truth regression của mutant m là tập Gₘ = {f thuộc F: E(Pₘ,I,f) khác A(f)}, kèm class OP/OR cho từng f. Cần lưu Δ_F(m) để chứng minh tác động của mutation và giải thích vì sao có hoặc không có lỗi. Ground truth phải được đóng băng trước khi nhìn kết quả của hệ thống đang được chấm điểm.

### 9.2. Quy trình thẩm định đề xuất

1. Chốt profile: API, CNI, version, topology, protocol, loại endpoint và những cấu trúc không hỗ trợ.
2. Lập inventory I và universe F, bao gồm cả luồng allow và deny có ý nghĩa; tách same-workload, inter-workload và external nếu có.
3. Lập TAM A độc lập; ghi nguồn của từng allow và quy ước deny trong F. Ý định chưa rõ phải được đánh dấu unresolved, không tự lấp bằng kết quả probe.
4. Xác minh baseline bằng phân tích ngữ nghĩa và phép đo đối chứng. Khi A, E và O bất đồng, điều tra hoặc loại baseline khỏi tập đã xác nhận.
5. Sinh candidate từ bản sao baseline bằng operator có tiền điều kiện; lưu before/after, vị trí, tham số, hash và seed.
6. Kiểm tra cấu trúc và server-side dry-run; đọc lại dạng đã được defaulting. Candidate bị admission từ chối vào nhóm invalid, không đo như mutant hành vi.
7. Người/mô hình độc lập lập bảng quyền trước–sau trên F và witness. Với fixture nhỏ nên có bảng tính tay; fixture lớn có thể dùng analyzer độc lập đã kiểm chứng bằng các fixture đó.
8. Rà soát policy chồng lấp, trạng thái isolation, chiều đối diện, listener và giới hạn F. Nếu Δ_F rỗng, ghi lý do và chuyển sang equivalence/masking/control.
9. Hai người rà soát độc lập là mục tiêu đề xuất. Lưu phiên bản nhãn và bất đồng; ca chưa thống nhất được cách ly. Không ghi hai người đã duyệt nếu chưa thực hiện.
10. Khóa nhãn rồi mới chạy detector cần đánh giá. Xác nhận môi trường đã nhận đúng candidate, thu bằng chứng và kiểm tra snapshot sau đo.
11. Nếu O khác nhãn ngữ nghĩa, không ép nhãn theo O. Ghi discrepancy để phân tích CNI, oracle, runner hoặc môi trường; chưa dùng ca chưa giải quyết để khẳng định accuracy.
12. Khôi phục baseline, xác nhận phục hồi, lưu cả các lần lỗi và những trường hợp bị loại.

### 9.3. Những nguồn nhãn không được dùng một mình

Không dùng tên operator để suy nhãn; không dùng số dòng YAML thay đổi; không dùng full-matrix OAM của chính probe engine làm ground truth duy nhất cho change-aware; không dùng log “apply succeeded”; không dùng timeout; không lấy output AI chưa được thẩm định làm oracle.

Full-matrix là chiến lược quan sát tham chiếu hữu ích, nhưng có thể chia sẻ lỗi với runner change-aware. Một analyzer tĩnh độc lập cũng không tự động là chân lý: cần khóa version, biết tính năng hỗ trợ và đối chiếu các fixture tính tay. Sự đồng thuận nhiều công cụ làm tăng bằng chứng, không thay thế lập luận về intent.

### 9.4. Trạng thái của hồ sơ ground truth

Đề xuất chuỗi trạng thái: drafted → schema-valid → semantic-reviewed → baseline-validated → runtime-corroborated → accepted. Các nhánh tách gồm invalid, unsupported, equivalent-on-F, masked, unresolved và environment-failed. Tên trạng thái là quy ước của bộ dữ liệu, không phải API Kubernetes. Mỗi chuyển trạng thái phải có chứng cứ; catalog ứng viên của tài liệu này bắt đầu ở drafted.

## 10. Các ví dụ suy luận hoàn chỉnh

### 10.1. Fixture A: allow tối thiểu và outsider

Namespace lab có ba nguồn logic frontend, worker, outsider và một đích api. Chỉ api có endpoint TCP/8080 trong F. TAM cho frontend và worker gọi api; outsider bị cấm. Egress nguồn không bị cô lập; tất cả Pod sẵn sàng và api có listener. Policy duy nhất chọn app=api, policyTypes=[Ingress], cho hai peer frontend và worker trên TCP/8080.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-ingress
  namespace: lab
spec:
  podSelector:
    matchLabels: {app: api}
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector: {matchLabels: {app: frontend}}
        - podSelector: {matchLabels: {app: worker}}
      ports:
        - {port: 8080, protocol: TCP}
```

| Candidate | frontend→api | worker→api | outsider→api | Ground truth |
| --- | --- | --- | --- | --- |
| Baseline | allow | allow | deny | Không lỗi |
| M06 xóa peer frontend, còn worker | deny | allow | deny | OR tại frontend→api |
| M05 thêm outsider | allow | allow | allow | OP tại outsider→api |
| M14 đổi 8080 thành 9090 | deny | deny | deny | Hai OR trên F hiện tại |
| M01 đổi selector app=api thành app=missing | allow | allow | allow | OP tại outsider→api do mất cô lập cuối |

Đối với M14, quyền tại 9090 nằm ngoài F của ví dụ này. Không được viết “chỉ có hai thay đổi toàn mạng”. Nếu mở rộng F và tạo listener tại 9090, phải lập thêm nhãn cho endpoint đó. Đây là cách phân biệt giới hạn oracle với tương đương thực sự.

### 10.2. Fixture B: masking do policy chồng lấp

Thêm vào Fixture A một policy thứ hai cũng chọn api và cho frontend trên TCP/8080. Sau M06 trên policy đầu, frontend vẫn được policy thứ hai cho phép; worker giữ quyền cũ và outsider vẫn bị cấm. Δ_F rỗng. Nếu injector luôn gán “xóa peer frontend = một OR” thì ground truth sai dù detector hoạt động đúng.

Ca này nên được lưu như masked/control. Khi muốn biến nó thành mutant gây lỗi, phải chọn vị trí có grant độc quyền hoặc thiết kế một fixture khác; không tự xóa thêm policy phụ rồi vẫn gọi đó là cùng một mutation một bước.

### 10.3. Fixture C: cùng operator xóa policy, hậu quả trái chiều

C1 chỉ có api-ingress của Fixture A. Xóa nó làm api hết cô lập ingress, nên outsider có thể được phép: OP. C2 có default-deny-ingress chọn api và một policy allow frontend/worker. Xóa policy allow nhưng giữ default-deny khiến hai nguồn hợp lệ bị chặn: hai OR. C3 có hai policy allow giống nhau; xóa một bản có thể không làm đổi quyền.

Ba trường hợp có cùng M22 nhưng ground truth khác nhau. Vì vậy, operator cần được tham số hóa theo ngữ cảnh, còn nhãn phải nằm ở cấp mutant. Không có nhãn OP/OR cố định đúng cho mọi thao tác “delete policy”.

### 10.4. Fixture D: AND/OR với namespace

Policy nằm ở namespace shop, bản thân namespace shop không có team=trusted. Namespace partner có team=trusted. Có bốn nguồn: s1 ở shop với app=frontend; s2 ở shop với app=batch; s3 ở partner với app=frontend; s4 ở partner với app=batch. Đích api ở shop, nguồn không bị cô lập egress. Peer baseline chứa đồng thời namespaceSelector team=trusted và podSelector app=frontend, nên chỉ s3 phù hợp.

```yaml
# Peer baseline: hai điều kiện trong cùng phần tử
from:
  - namespaceSelector:
      matchLabels: {team: trusted}
    podSelector:
      matchLabels: {app: frontend}
```

```yaml
# M11: tách thành hai phần tử peer
from:
  - namespaceSelector:
      matchLabels: {team: trusted}
  - podSelector:
      matchLabels: {app: frontend}
```

Sau mutation, nhánh namespaceSelector cho s3 và s4; nhánh podSelector đứng riêng cho s1 trong namespace shop. Tập nguồn thay từ {s3} thành {s1,s3,s4}; s2 vẫn không được phép. Nếu TAM giữ baseline thì có hai OP, tại s1 và s4. Ví dụ phải giữ đủ hai namespace; với topology quá nhỏ, lỗi AND/OR có thể bị che hoàn toàn.

### 10.5. Fixture E: rỗng, bỏ trường và allow-all

Giữ policyTypes=[Ingress] và selector chọn api. ingress: [] tạo không có ingress rule cho phép trong policy này. ingress: [{}] có một rule không ràng buộc peer/cổng. Nếu đây là toàn bộ tập policy liên quan và egress nguồn cho phép, M30 có thể đổi quyền của mọi luồng đến api trong F. Trái lại, from: [] bên trong một rule có ports không mang nghĩa từ chối mọi nguồn; đó là biến đổi M13 cần xét theo rule còn tồn tại.

Tương tự, M16 chỉ xóa một cổng khi danh sách vẫn còn phần tử. Xóa cổng cuối thành ports: [] là một phép nới khác và phải được phân loại như M17. Đây là lỗi thường gặp khi injector thao tác danh sách mà không kiểm tra hậu điều kiện.

### 10.6. Fixture F: DNS và nhầm lỗi dependency

Một nguồn cần phân giải tên trước khi gọi API có thể thất bại HTTP nếu egress DNS bị chặn, dù probe trực tiếp tới Pod IP/API port vẫn thành công. Fixture phải xác định DNS resolver thực tế và các protocol cần thiết; không cố định mọi cluster đều truy vấn cùng một Pod CoreDNS. Tài liệu debugging DNS cung cấp các bước kiểm tra Service/endpoint phục vụ phân giải [14].

Trong benchmark L3/L4, khai báo riêng luồng DNS nếu muốn đưa nó vào oracle. Nếu chỉ kiểm tra HTTP, ghi lỗi dependency và dùng bằng chứng để phân biệt với deny tại API. Không gán OR cho frontend→API chỉ vì một request theo hostname thất bại.

Các bảng ở mục 10 là suy luận trên fixture do chuyên đề tự thiết kế. Chúng không được ghi thành kết quả chạy thực tế của Kubernetes khi chưa có artifact thí nghiệm tương ứng.

## 11. Schema hồ sơ mutant và khả năng tái lập

### 11.1. Các nhóm trường tối thiểu

| Nhóm | Trường khuyến nghị |
| --- | --- |
| Định danh | case_id, operator_id, operator_version, family, seed, provenance |
| Baseline | manifest commit/hash, TAM hash, inventory hash, profile, baseline validation |
| Mutation | resource identity, AST path, before/after, tham số, số edit, tiền/hậu điều kiện |
| Nhãn | trạng thái review, Δ_F, expected OP/OR theo flow, witness, lý do tương đương/masking |
| Thẩm định | lập luận, reviewer, ngày, version nhãn, bất đồng, giới hạn |
| Thực thi | cluster/CNI/kernel/image versions, barrier, sample IDs, output và cleanup |

Hash phải được định nghĩa rõ là byte hash hay hash của dạng canonical. Canonicalization không được làm mất ngữ nghĩa: không xóa policyTypes, không trộn peer AND thành OR, không bỏ annotations ảnh hưởng controller. Lưu cả bản raw và normalized khi có defaulting.

### 11.2. Ví dụ hồ sơ chưa chạy

```yaml
case_id: fixture-a-remove-frontend
operator_id: M06
operator_version: research-candidates-1.0
status: drafted
provenance: specification-derived-proposal
baseline:
  fixture: A
  manifest_sha256: TO_BE_RECORDED
  tam_sha256: TO_BE_RECORDED
mutation:
  resource: lab/api-ingress
  path: /spec/ingress/0/from/0
  action: remove
  guard: peer_list_remains_nonempty
ground_truth:
  scope: finite-F
  expected:
    - source: frontend
      destination: api
      port: 8080
      protocol: TCP
      class: Over-Restrictive
  rationale: sole frontend grant removed; ingress isolation remains
review:
  reviewers: []
  decision: pending
runtime:
  executed: false
```

Placeholder trong ví dụ là có chủ ý. Không thay bằng hash, reviewer hoặc timestamp giả. Khi dùng thật, những trường chưa điền ngăn ca chuyển sang accepted.

## 12. Thiết kế benchmark cho những sprint tiếp theo

### 12.1. Các lớp bộ dữ liệu

Lớp A là micro-fixture có vài workload, cổng số và quyền có thể tính tay. Lớp B bổ sung overlap, namespace, nhiều replica và các điểm biên. Lớp C là ứng dụng tham chiếu như Online Boutique/Sock Shop, với revision được khóa và TAM được rà soát độc lập. Lớp D là lỗi thật được trích từ issue/fix công khai có phiên bản trước–sau tái lập được. Chưa có lỗi thật đã xác nhận thì phải ghi dataset chỉ gồm lỗi tổng hợp, không đặt tên “real-world fault benchmark”.

Mỗi profile chỉ chứa tính năng analyzer, CNI và probe đều xử lý được. Một candidate hợp lệ Kubernetes nhưng không được oracle hỗ trợ được xếp unsupported; không tính thành lỗi của chiến lược chọn luồng. Named port/CIDR/multi-node cần bộ fixture riêng trước khi thêm vào lớp ứng dụng lớn.

### 12.2. Sinh, lọc và cân bằng mutant

Sinh trên bản sao immutable của baseline, ưu tiên first-order semantic mutation. Sau lọc invalid và equivalent-on-F, nhóm các mutant có cùng tập sai lệch và cùng cơ chế để phát hiện duplicate. Không để hàng trăm thay đổi số cổng tạo cùng một mất quyền lấn át những nhóm khác trong trung bình.

Lấy mẫu phân tầng theo taxonomy, OP/OR/MIXED, số witness, số policy overlap, protocol và số namespace. Công bố số candidate ban đầu, số qua validation, số không có Δ_F, số thiếu listener, số bị loại và số accepted. Khi thay đổi F để biến một mutant từ không quan sát được thành quan sát được, phải version bộ dữ liệu, không chỉnh ngầm sau khi thấy điểm detector.

### 12.3. Lịch chạy và kiểm soát môi trường

Mỗi block dùng cùng baseline, TAM và mutant cho full-matrix và change-aware; đảo thứ tự chiến lược và thứ tự ca bằng seed. Mỗi chiến lược phải bắt đầu từ cùng trạng thái ứng dụng/policy hoặc có bước khôi phục được kiểm chứng. Ghi số lần lặp độc lập và số socket trong từng lần riêng biệt.

Trước đo, kiểm tra workload và hội tụ policy theo năng lực backend; sau đo, đối chiếu UID/IP/labels/restarts và snapshot. Lưu mọi lỗi thực thi, không chỉ run thành công. Khôi phục baseline trong cleanup, rồi xác nhận lại. Chi phí tạo probe, chờ readiness, chờ policy, phân tích thay đổi, đo socket và thu telemetry phải được tách để biết tối ưu thực sự nằm ở đâu.

### 12.4. Quy mô pilot đề xuất

Có thể bắt đầu với toàn bộ operator P0, mỗi operator trên ít nhất hai ngữ cảnh có tác động khác nhau nếu phù hợp, kèm sáu loại đối chứng. Sau pilot, tăng số lượt theo biến thiên đo được và ngân sách tài nguyên. Không chốt rằng hai hoặc ba lần lặp đủ chứng minh tính ổn định, cũng không đặt mục tiêu số mutant lớn hơn mục tiêu chất lượng nhãn.

TAM, operator parameters và ground truth được chốt trước khi chạy tập đánh giá. Nếu dùng kết quả benchmark để tinh chỉnh change-aware hoặc mô hình AI, tách tập phát triển và tập đánh giá theo baseline/ứng dụng hoặc mẫu lỗi có liên quan; tránh để các mutant gần như giống nhau nằm ở cả hai tập.

## 13. Chỉ số và quy tắc chấm điểm

### 13.1. Mức mutant và mức flow

Một mutant gây lỗi được coi là killed theo tiêu chí phát hiện nếu detector báo đúng ít nhất một flow trong Gₘ; một cảnh báo không thuộc Gₘ không được dùng để kill. Nếu đánh giá phân loại, cần class OP/OR đúng. Báo thêm độ đầy đủ theo flow để tránh việc tìm một lỗi dễ rồi bỏ sót các lỗi còn lại trong cùng candidate.

Mutation score = số mutant lỗi được killed / số mutant lỗi accepted trong tập đánh giá. Không đưa controls, invalid, unsupported hay equivalent-on-F vào mẫu số này. Mutant lỗi chưa quan sát được vì hệ thống timeout vẫn cần xuất hiện trong thống kê độ hoàn tất; không âm thầm bỏ ra rồi tuyên bố score cao cho toàn bộ bộ dữ liệu.

### 13.2. Confusion matrix và trường hợp không có quan sát

Đơn vị flow-level là (case, flow, lượt chạy). Positive có nghĩa flow đó vi phạm TAM theo ground truth. TP là báo đúng lỗi; FP là báo lỗi trên flow đúng; FN là không báo lỗi trên flow có lỗi; TN là không báo lỗi trên flow đúng. Precision=TP/(TP+FP), Recall=TP/(TP+FN), F1=2TP/(2TP+FP+FN), FPR=FP/(FP+TN). Mẫu số bằng không trả NA/null và công bố quy ước.

Để không trộn độ chính xác với khả năng quan sát, báo hai cách nhìn. Ở mức khả năng phát cảnh báo, skipped/inconclusive chưa phát hiện được lỗi nên vẫn là missed detection nếu ground truth có lỗi; đây là phép đánh giá hiệu quả end-to-end. Ở mức độ chính xác của quan sát, giữ inconclusive/abstention thành nhóm riêng và chỉ tính tỷ lệ có điều kiện trên dữ liệu đủ bằng chứng. Luôn kèm coverage và số case hỏng môi trường; không gọi TN ở mức “không cảnh báo” là bằng chứng kết nối đã được kiểm chứng đúng.

### 13.3. Chấm change-aware công bằng

Ground truth được xét trên toàn F, không chỉ tập S mà change-aware chọn. Nếu một flow lỗi nằm ngoài S, đó là lỗi bỏ sót của bước chọn phạm vi trong đánh giá end-to-end. Tách selection recall = số flow lỗi được chọn / tổng số flow lỗi, và execution detection trên các flow đã chọn. Nhờ đó có thể biết FN đến từ analyzer hay probe.

Full-matrix và change-aware dùng cùng ground truth độc lập. Full-matrix có thể vẫn sai do thiếu listener, lỗi verdict hoặc môi trường; không tự mặc định full-matrix luôn đúng. Báo sai class OP↔OR riêng với phát hiện sai flow.

### 13.4. Chi phí, độ ổn định và cách tổng hợp

Báo thời gian end-to-end, số probe, số Pod tạm, số API call, thời gian phân tích và tài nguyên. Probe reduction = 1 − N_change-aware/N_full chỉ có ý nghĩa khi các mẫu số được định nghĩa giống nhau và đi kèm tỷ lệ phát hiện. Speedup = T_full/T_change-aware cần nói rõ gồm hay không gồm setup/barrier dùng chung.

Đưa cả micro-average và macro-average theo family/ứng dụng để hạn chế một nhóm nhiều mutant chi phối kết luận. Các lượt độc lập là đơn vị phân tích thống kê; nhiều socket cùng run không được coi là các thí nghiệm độc lập. Báo phân bố, khoảng biến thiên và interval phù hợp thay vì chỉ một số trung bình. Không gán mức tin cậy khi chưa có đủ dữ liệu và giả định thống kê.

## 14. Nguy cơ ảnh hưởng tính hợp lệ

Về cấu trúc phép đo, taxonomy có thể phản ánh khả năng công cụ hiện có nhiều hơn lỗi thật. Giảm thiên lệch bằng cách truy vết nguồn và giữ các nhóm chưa hỗ trợ thành backlog rõ ràng. Không biến giới hạn kỹ thuật của runner thành định nghĩa rằng những lỗi đó không tồn tại.

Về ground truth, rủi ro lớn là dùng cùng code phân tích cho cả oracle và detector, hoặc thẩm định sau khi đã nhìn kết quả. Cần fixture tính tay, thành phần đối chiếu độc lập và lưu lịch sử nhãn. Việc hai công cụ đồng ý vẫn có thể do cùng một giả định sai.

Về thực nghiệm, rollout, cache, kết nối cũ, lỗi DNS và sai identity probe có thể tạo kết quả giả. Cần ghi trạng thái môi trường, socket mới, baseline trước/sau và các run thất bại. Bỏ các ca khó khỏi báo cáo sẽ tạo survivorship bias; cần công bố tỷ lệ bị loại.

Về khả năng khái quát, mutant tổng hợp không phản ánh đầy đủ phân bố lỗi vận hành. CNI, NAT, IPv6, policy mở rộng và ứng dụng khác có thể thay đổi kết luận. Kết quả từ bộ lab nhỏ chỉ chứng minh quy trình hoạt động trong cấu hình đó; cần dữ liệu bổ sung trước khi đưa ra tuyên bố sản phẩm hoặc kết luận khóa luận rộng hơn.

## 15. Đầu ra bàn giao và tiêu chí hoàn tất mục 1.2

| Đầu ra | Nội dung cần có | Trạng thái trong chuyên đề |
| --- | --- | --- |
| Taxonomy | Nguyên nhân, hậu quả và ranh giới lỗi đo | Đã đề xuất T01–T12 và các lớp kết quả |
| Catalog | ID, precondition, biến đổi, tác động, masking, witness | 30 operator policy ứng viên |
| Controls/context | Ca trung tính và ca ngoài policy thuần | 6 controls và 4 context variants |
| Ground truth | Oracle độc lập, quy trình review, schema và ví dụ | Đã thiết kế; không giả nhận đã review/triển khai toàn bộ |
| Thiết kế benchmark | Lọc mutant, cân bằng, repeated runs và chấm điểm | Đề xuất dùng cho các sprint sau |
| Khảo sát nguồn | Tài liệu kỹ thuật, nghiên cứu và công cụ | Có danh mục tham khảo và giới hạn đọc |

Mục khảo sát có thể được nghiệm thu về mặt tài liệu khi nhóm thống nhất scope, catalog và quy tắc gán nhãn. Trạng thái đó khác với “benchmark đã triển khai và có số liệu”. Những mục cần thực hiện tiếp là viết/kiểm chứng injector tổng quát, rà soát TAM của từng ứng dụng, thẩm định ground truth hai người và chạy thí nghiệm có kiểm soát.

## 16. Liên hệ với nguyên mẫu hiện có

Một nguyên mẫu NetPolGuard đang có catalog lab gồm remove-peer, add-peer, replace-port, replace-selector và hai đối chứng reorder-peers/annotate. Chúng ánh xạ lần lượt tới M06, M05, M14, M01, C01 và C02 với điều kiện fixture cụ thể. Đây là bằng chứng có một quy trình khởi đầu, không phải bằng chứng 30 operator đã được hiện thực.

Tài liệu nghiên cứu này độc lập với thư mục project: các định nghĩa, schema và ví dụ có thể dùng cho hệ thống kiểm thử khác. Các số liệu của những lần chạy lab trước không được dùng để xác nhận taxonomy đầy đủ hoặc accuracy của catalog mới. Không có thí nghiệm cluster mới được tuyên bố trong chuyên đề này.

## Phụ lục A. Thẻ operator chi tiết

Các tác động dưới đây là giả thuyết có điều kiện trên cấu hình cụ thể, không phải nhãn cố định. Mỗi thẻ phải được bổ sung fixture, tham số, bảng quyền và review trước khi tạo case accepted.

### M01. Đổi giá trị selector của đích

Nhóm T01; ưu tiên đề xuất P0. Vị trí: `spec.podSelector.matchLabels[key]`.

**Phép biến đổi:** Thay giá trị label bằng giá trị khác, giữ nguyên khóa.

**Tiền điều kiện:** Biết chính xác tập Pod được chọn trước và sau; có endpoint thật trong TAM.

**Tác động dự kiến:** Có thể mở thừa trên đích mất cô lập, chặn nhầm trên đích mới bị chọn, hoặc đồng thời cả hai.

**Che khuất/ngoại lệ:** Một policy khác vẫn cô lập đích cũ; selector mới không chọn Pod nào; thay đổi nằm ngoài tập luồng.

**Witness cần có:** Một nguồn bị cấm tới đích cũ và một nguồn được phép tới đích mới; tính lại cả hai phía.

Cơ sở đối chiếu: [1], [2], [3], [6]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M02. Bỏ điều kiện selector của đích

Nhóm T01; ưu tiên đề xuất P1. Vị trí: `spec.podSelector.matchLabels`.

**Phép biến đổi:** Xóa một cặp key/value khỏi phép hội selector.

**Tiền điều kiện:** Có Pod mới thỏa selector rộng hơn; không xóa toàn bộ đối tượng policy.

**Tác động dự kiến:** Tập đích tăng nhưng quyền không nhất thiết tăng: Pod mới có thể bị cô lập và mất quyền.

**Che khuất/ngoại lệ:** Pod mới vốn đã có cùng quyền hoặc không có trong inventory.

**Witness cần có:** Pod chỉ khớp sau mutation, cùng một nguồn và cổng cần được phép theo TAM.

Cơ sở đối chiếu: [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M03. Thêm điều kiện selector của đích

Nhóm T01; ưu tiên đề xuất P1. Vị trí: `spec.podSelector.matchLabels`.

**Phép biến đổi:** Thêm điều kiện nhãn làm thu hẹp tập đích.

**Tiền điều kiện:** Một số đích cũ không có nhãn mới; chọn giá trị từ fixture đã kiểm soát.

**Tác động dự kiến:** Đích bị loại có thể mất lớp cô lập cuối cùng và mở thừa; không mặc định là chặn nhầm.

**Che khuất/ngoại lệ:** Policy khác duy trì cô lập và cùng tập cho phép.

**Witness cần có:** Nguồn outsider tới đích bị loại, trên cổng đích có listener.

Cơ sở đối chiếu: [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M04. Đặt selector đích rỗng

Nhóm T01; ưu tiên đề xuất P1. Vị trí: `spec.podSelector`.

**Phép biến đổi:** Thay selector bằng {}.

**Tiền điều kiện:** Namespace có nhiều workload với yêu cầu quyền khác nhau.

**Tác động dự kiến:** Có thể áp cùng cấu hình cô lập lên mọi Pod trong namespace; cần kiểm tra cả mở thừa và chặn nhầm.

**Che khuất/ngoại lệ:** Baseline đã chọn mọi Pod hoặc tập Pod hiện tại không đổi.

**Witness cần có:** Workload trước đây không được policy chọn và luồng phục vụ bắt buộc của nó.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M05. Thêm peer được phép

Nhóm T02; ưu tiên đề xuất P0. Vị trí: `spec.ingress[i].from hoặc spec.egress[i].to`.

**Phép biến đổi:** Thêm một peer vào danh sách OR của một rule.

**Tiền điều kiện:** Peer mới tồn tại, trước đó bị cấm, và phía còn lại không chặn luồng chứng minh.

**Tác động dự kiến:** Ứng viên mở thừa nếu peer mới tạo đường đi ngoài TAM.

**Che khuất/ngoại lệ:** Peer đã được rule/policy khác cho phép hoặc bị phía đối diện chặn.

**Witness cần có:** Peer mới tới endpoint tương ứng với rule trên cổng có listener.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M06. Xóa peer được phép

Nhóm T02; ưu tiên đề xuất P0. Vị trí: `spec.ingress[i].from[j] hoặc spec.egress[i].to[j]`.

**Phép biến đổi:** Xóa một peer, nhưng giữ ít nhất một peer khác trong danh sách.

**Tiền điều kiện:** Peer bị xóa là đường cho phép duy nhất cho một luồng cần thiết; danh sách không trở thành rỗng.

**Tác động dự kiến:** Ứng viên chặn nhầm.

**Che khuất/ngoại lệ:** Peer khác hoặc policy khác vẫn cho phép. Xóa peer cuối có thể làm rule không hạn chế peer và phải chuyển sang M13.

**Witness cần có:** Một luồng allow từ peer bị xóa, cùng cổng và protocol ban đầu.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M07. Nới selector của peer

Nhóm T02; ưu tiên đề xuất P1. Vị trí: `from/to[j].podSelector.matchLabels`.

**Phép biến đổi:** Bỏ một điều kiện nhãn của peer trong một rule đã có.

**Tiền điều kiện:** Có nguồn/đích phụ mới khớp selector; giữ nguyên namespace và cổng.

**Tác động dự kiến:** Ứng viên mở thừa trên tập peer tăng thêm.

**Che khuất/ngoại lệ:** Không có peer mới hoặc phía còn lại chặn kết nối.

**Witness cần có:** Pod chỉ khớp selector sau mutation và không được TAM cho phép.

Cơ sở đối chiếu: [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M08. Siết selector của peer

Nhóm T02; ưu tiên đề xuất P1. Vị trí: `from/to[j].podSelector.matchLabels`.

**Phép biến đổi:** Thêm điều kiện nhãn vào peer hiện có.

**Tiền điều kiện:** Một peer cần thiết bị loại nhưng đích vẫn được policy chọn.

**Tác động dự kiến:** Ứng viên chặn nhầm nếu không còn đường cho phép thay thế.

**Che khuất/ngoại lệ:** Rule/policy khác vẫn bao phủ cùng luồng.

**Witness cần có:** Pod bị loại khỏi selector peer, trên endpoint allow cũ.

Cơ sở đối chiếu: [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M09. Nới phạm vi namespace của peer

Nhóm T03; ưu tiên đề xuất P1. Vị trí: `from/to[j].namespaceSelector`.

**Phép biến đổi:** Thay selector namespace cụ thể bằng {} trong cùng peer.

**Tiền điều kiện:** Có ít nhất hai namespace; giữ nguyên podSelector đi kèm nếu có.

**Tác động dự kiến:** Ứng viên mở thừa liên namespace.

**Che khuất/ngoại lệ:** Chỉ một namespace tồn tại hoặc podSelector vẫn loại mọi Pod mới.

**Witness cần có:** Pod cùng label nhưng ở namespace trước đây không được chọn.

Cơ sở đối chiếu: [1], [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M10. Siết hoặc đổi namespace của peer

Nhóm T03; ưu tiên đề xuất P1. Vị trí: `from/to[j].namespaceSelector.matchLabels`.

**Phép biến đổi:** Thêm điều kiện hoặc đổi giá trị namespace label của peer.

**Tiền điều kiện:** Namespace hợp lệ tồn tại và có các Pod đối chứng cùng label.

**Tác động dự kiến:** Có thể chặn nhầm namespace cũ và mở thừa namespace mới.

**Che khuất/ngoại lệ:** Namespace label không đổi tập chọn hoặc đường khác vẫn cho phép.

**Witness cần có:** Hai Pod có cùng labels ở hai namespace khác nhau.

Cơ sở đối chiếu: [2], [3]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M11. Biến AND namespace/Pod thành OR

Nhóm T04; ưu tiên đề xuất P1. Vị trí: `Một peer chứa namespaceSelector và podSelector`.

**Phép biến đổi:** Tách hai selector từ cùng một peer thành hai phần tử peer riêng.

**Tiền điều kiện:** Có nguồn làm chứng cho phần tăng thêm; podSelector đứng riêng chọn Pod trong namespace của policy.

**Tác động dự kiến:** Thường nới quyền, nhưng phải tính đúng namespace mặc định của từng peer sau biến đổi.

**Che khuất/ngoại lệ:** Fixture thiếu Pod phân biệt các tập hoặc policy khác đã mở rộng tương đương.

**Witness cần có:** Pod sai nhãn trong namespace được chọn và Pod cùng nhãn ở namespace của policy.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M12. Biến OR namespace/Pod thành AND

Nhóm T04; ưu tiên đề xuất P1. Vị trí: `Hai peer tách rời namespaceSelector và podSelector`.

**Phép biến đổi:** Gộp hai selector vào một peer duy nhất.

**Tiền điều kiện:** Tập giao và tập hợp của các peer khác nhau trên inventory hiện tại.

**Tác động dự kiến:** Ứng viên chặn nhầm các peer nằm ngoài tập giao.

**Che khuất/ngoại lệ:** Tập Pod thực tế khiến hai biểu thức trùng nhau hoặc có allow thay thế.

**Witness cần có:** Một Pod trong hợp cũ nhưng ngoài giao mới.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M13. Bỏ toàn bộ giới hạn peer

Nhóm T04; ưu tiên đề xuất P0. Vị trí: `spec.ingress[i].from hoặc spec.egress[i].to`.

**Phép biến đổi:** Bỏ trường peer hoặc đặt danh sách peer rỗng, giữ rule và cổng.

**Tiền điều kiện:** Rule trước đó chỉ cho một tập peer hữu hạn; endpoint có listener.

**Tác động dự kiến:** Ứng viên mở thừa vì rule không còn giới hạn peer.

**Che khuất/ngoại lệ:** Rule khác đã cho mọi peer hoặc phía còn lại vẫn chặn.

**Witness cần có:** Một peer ngoài danh sách cũ trên đúng cổng rule.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M14. Thay cổng số

Nhóm T05; ưu tiên đề xuất P0. Vị trí: `ports[j].port`.

**Phép biến đổi:** Thay cổng p bằng cổng hợp lệ p′ khác p.

**Tiền điều kiện:** TAM có p; nếu muốn kiểm tra mở thừa tại p′ thì p′ cũng phải trong universe và có listener.

**Tác động dự kiến:** Có thể chặn nhầm p và mở thừa p′; không có listener p′ không chứng minh policy không mở cổng đó.

**Che khuất/ngoại lệ:** Policy khác vẫn cho p; cổng mới ngoài phạm vi đo.

**Witness cần có:** Cặp luồng trên p và p′, với điều kiện listener được ghi rõ.

Cơ sở đối chiếu: [2], [12]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M15. Thêm cổng được phép

Nhóm T05; ưu tiên đề xuất P1. Vị trí: `ports`.

**Phép biến đổi:** Thêm một port/protocol hợp lệ vào rule.

**Tiền điều kiện:** Cổng mới có endpoint kiểm soát được và TAM yêu cầu deny.

**Tác động dự kiến:** Ứng viên mở thừa.

**Che khuất/ngoại lệ:** Cổng đã được cho phép hoặc peer không khớp rule.

**Witness cần có:** Peer khớp rule tới cổng mới trên Pod đích có listener.

Cơ sở đối chiếu: [2], [12]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M16. Xóa một cổng được phép

Nhóm T05; ưu tiên đề xuất P1. Vị trí: `ports[j]`.

**Phép biến đổi:** Xóa một mục port, giữ ít nhất một mục khác.

**Tiền điều kiện:** Cổng bị xóa là allow cần thiết; danh sách không rỗng.

**Tác động dự kiến:** Ứng viên chặn nhầm.

**Che khuất/ngoại lệ:** Cổng được rule khác bao phủ. Xóa mục cuối thành ports: [] không được gán nhãn giống trường hợp này.

**Witness cần có:** Luồng allow tại cổng bị xóa.

Cơ sở đối chiếu: [2], [12]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M17. Bỏ giới hạn cổng

Nhóm T05; ưu tiên đề xuất P0. Vị trí: `ports của một ingress/egress rule`.

**Phép biến đổi:** Bỏ ports hoặc đặt ports: [], giữ giới hạn peer.

**Tiền điều kiện:** Tập đo có ít nhất một endpoint ngoài danh sách cổng cũ.

**Tác động dự kiến:** Ứng viên mở thừa trên endpoint bổ sung; cần xác nhận protocol theo ngữ nghĩa/backend được hỗ trợ.

**Che khuất/ngoại lệ:** Universe chỉ chứa cổng cũ hoặc policy khác đã cho mọi cổng cần xét.

**Witness cần có:** Peer hợp lệ tới listener trên cổng trước đó không được cho phép.

Cơ sở đối chiếu: [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M18. Đổi giao thức

Nhóm T05; ưu tiên đề xuất P1. Vị trí: `ports[j].protocol`.

**Phép biến đổi:** Thay TCP bằng UDP hoặc ngược lại; SCTP là cấu hình mở rộng riêng.

**Tiền điều kiện:** Backend hỗ trợ các giao thức và có phương thức xác nhận đích nhận dữ liệu.

**Tác động dự kiến:** Có thể chặn nhầm giao thức cũ và mở thừa giao thức mới.

**Che khuất/ngoại lệ:** Có rule bao phủ cả hai hoặc chưa có responder cho giao thức mới.

**Witness cần có:** Hai luồng cùng số cổng nhưng khác protocol, không dùng connect UDP làm bằng chứng đủ.

Cơ sở đối chiếu: [2], [12]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M19. Đổi tên cổng

Nhóm T05; ưu tiên đề xuất P2. Vị trí: `ports[j].port dạng chuỗi`.

**Phép biến đổi:** Thay tên cổng bằng tên khác có cấu hình ánh xạ kiểm soát được.

**Tiền điều kiện:** Ghi rõ port name/protocol trong Pod đích; mô hình oracle hỗ trợ named ports.

**Tác động dự kiến:** Có thể chặn nhầm hoặc chuyển quyền sang cổng khác; cần resolve theo đích.

**Che khuất/ngoại lệ:** Tên mới ánh xạ cùng cổng hoặc công cụ không hỗ trợ và phải báo unsupported.

**Witness cần có:** Hai Pod đích có ánh xạ tên cổng được đóng băng trong fixture.

Cơ sở đối chiếu: [2], [12]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M20. Mở rộng dải cổng

Nhóm T05; ưu tiên đề xuất P2. Vị trí: `ports[j].port và endPort`.

**Phép biến đổi:** Giảm đầu dải hoặc tăng endPort, giữ biểu thức hợp lệ.

**Tiền điều kiện:** CNI/API hỗ trợ endPort và có listener ở biên được thêm.

**Tác động dự kiến:** Ứng viên mở thừa tại các cổng tăng thêm.

**Che khuất/ngoại lệ:** Các cổng đó đã được cho phép hoặc không được đưa vào F.

**Witness cần có:** Cổng ngay ngoài biên cũ, trong biên mới; thêm điểm ngoài cả hai làm đối chứng.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M21. Thu hẹp dải cổng

Nhóm T05; ưu tiên đề xuất P2. Vị trí: `ports[j].port và endPort`.

**Phép biến đổi:** Tăng đầu dải hoặc giảm endPort, giữ endPort không nhỏ hơn port.

**Tiền điều kiện:** Có endpoint allow bị loại khỏi dải.

**Tác động dự kiến:** Ứng viên chặn nhầm tại biên bị cắt.

**Che khuất/ngoại lệ:** Rule khác bao phủ biên bị cắt hoặc không có luồng liên quan trong F.

**Witness cần có:** Một cổng bị loại và một cổng vẫn ở trong dải.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M22. Xóa một NetworkPolicy

Nhóm T06; ưu tiên đề xuất P0. Vị trí: `Tập tài nguyên policy`.

**Phép biến đổi:** Loại đúng một đối tượng policy khỏi candidate snapshot.

**Tiền điều kiện:** Biết policy này có duy trì cô lập cuối cùng hay có allow độc quyền.

**Tác động dự kiến:** Có thể mở thừa nếu mất cô lập; chặn nhầm nếu mất allow trong khi policy khác vẫn cô lập.

**Che khuất/ngoại lệ:** Policy hoàn toàn dư thừa cả về isolation lẫn allow.

**Witness cần có:** Hai fixture riêng: chỉ một policy; và default-deny cộng policy cho phép.

Cơ sở đối chiếu: [1], [2], [6]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M23. Thêm cô lập ở một hướng

Nhóm T06; ưu tiên đề xuất P0. Vị trí: `Một NetworkPolicy mới với ingress: [] hoặc egress: []`.

**Phép biến đổi:** Thêm default-deny chọn đúng workload, policyTypes khai báo tường minh.

**Tiền điều kiện:** Workload trước đó chưa bị cô lập ở hướng đó; có luồng allow của TAM.

**Tác động dự kiến:** Ứng viên chặn nhầm nếu chưa có allow tương ứng.

**Che khuất/ngoại lệ:** Đã bị cô lập hoặc allow khác bao phủ toàn bộ luồng cần xét.

**Witness cần có:** Luồng thiết yếu từng được phép do hướng chưa cô lập.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M24. Bỏ cô lập ingress trong policyTypes

Nhóm T07; ưu tiên đề xuất P0. Vị trí: `spec.policyTypes và spec.ingress`.

**Phép biến đổi:** Biến policy hai hướng thành Egress-only, xóa trường ingress để candidate hợp lệ.

**Tiền điều kiện:** Policy có cả hai hướng; đây là một phép biến đổi ngữ nghĩa với hai chỉnh sửa cấu trúc phối hợp.

**Tác động dự kiến:** Có thể mở thừa ingress hoặc mất allow nếu policy khác vẫn cô lập; tính lại toàn bộ tập.

**Che khuất/ngoại lệ:** Các policy khác đã tạo cùng quyền ingress.

**Witness cần có:** Nguồn bị cấm tới đích và luồng allow trước đây do ingress của policy này cấp.

Cơ sở đối chiếu: [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M25. Bật cô lập egress mà thiếu allow

Nhóm T07; ưu tiên đề xuất P0. Vị trí: `spec.policyTypes và spec.egress`.

**Phép biến đổi:** Thêm Egress vào policyTypes với egress: [], giữ phần ingress.

**Tiền điều kiện:** Workload có kết nối ra cần thiết và trước đó chưa bị cô lập egress.

**Tác động dự kiến:** Ứng viên chặn nhầm kết nối ra.

**Che khuất/ngoại lệ:** Policy egress khác đã cho phép luồng hoặc workload vốn bị chặn trước mutation.

**Witness cần có:** Nguồn workload tới dependency ứng dụng hoặc DNS đã khai báo trong TAM.

Cơ sở đối chiếu: [2], [14]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M26. Đặt allow ở sai hướng

Nhóm T07; ưu tiên đề xuất P1. Vị trí: `ingress/from và egress/to`.

**Phép biến đổi:** Chuyển rule sang hướng đối diện, đồng bộ policyTypes và cấu trúc trường.

**Tiền điều kiện:** Tạo candidate hợp lệ; ghi rõ selector và cổng thuộc chiều kết nối nào.

**Tác động dự kiến:** Có thể đồng thời mất quyền mong muốn và xuất hiện quyền không mong muốn; không mặc định là phép đảo tương đương.

**Che khuất/ngoại lệ:** Topology đối xứng hoặc có policy khác che tác động.

**Witness cần có:** Hai luồng đảo nguồn/đích có intent khác nhau.

Cơ sở đối chiếu: [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M27. Nới CIDR của ipBlock

Nhóm T08; ưu tiên đề xuất P2. Vị trí: `from/to[j].ipBlock.cidr`.

**Phép biến đổi:** Thay subnet bằng supernet chứa nó.

**Tiền điều kiện:** Đích/nguồn IP kiểm soát được, cấu hình NAT và vị trí lọc được ghi nhận; ưu tiên IP ngoài Pod trong lab.

**Tác động dự kiến:** Ứng viên mở thừa trên tập địa chỉ tăng thêm.

**Che khuất/ngoại lệ:** NAT làm IP quan sát khác fixture, CNI có hành vi khác phạm vi mô hình, hoặc đã có allow tương đương.

**Witness cần có:** Một IP trong supernet nhưng ngoài subnet cũ; không đánh đồng với peer labels.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M28. Bỏ ngoại lệ CIDR

Nhóm T08; ưu tiên đề xuất P2. Vị trí: `ipBlock.except[k]`.

**Phép biến đổi:** Xóa một CIDR ngoại lệ khỏi ipBlock.

**Tiền điều kiện:** Ngoại lệ nằm trong CIDR gốc và có endpoint kiểm soát được.

**Tác động dự kiến:** Ứng viên mở thừa đến/đi từ vùng trước đây bị loại khỏi rule này.

**Che khuất/ngoại lệ:** Rule khác đã cho phép vùng ngoại lệ hoặc routing/NAT nằm ngoài giả định.

**Witness cần có:** IP nằm trong ngoại lệ bị xóa và IP đối chứng vẫn được phép trước/sau.

Cơ sở đối chiếu: [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M29. Triển khai policy sang namespace khác

Nhóm T03; ưu tiên đề xuất P1. Vị trí: `metadata.namespace và tập đối tượng triển khai`.

**Phép biến đổi:** Xóa đối tượng ở namespace cũ, tạo bản tương ứng ở namespace mới.

**Tiền điều kiện:** Không giả định có thể patch namespace tại chỗ; khai báo đây là một lỗi ngữ nghĩa ở mức triển khai.

**Tác động dự kiến:** Có thể mất cô lập/allow ở namespace cũ và phát sinh cô lập/allow ở namespace mới.

**Che khuất/ngoại lệ:** Cả hai namespace đã có policy tương đương hoặc namespace mới không có workload khớp.

**Witness cần có:** Hai workload cùng labels ở hai namespace, xét quyền ở cả hai nơi.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.

### M30. Đổi tập rule rỗng thành rule không ràng buộc

Nhóm T04; ưu tiên đề xuất P0. Vị trí: `spec.ingress hoặc spec.egress`.

**Phép biến đổi:** Biến [] thành [{}], giữ policyTypes và selector.

**Tiền điều kiện:** Workload đang bị cô lập ở hướng tương ứng; có một luồng deny khả dụng để thử.

**Tác động dự kiến:** Ứng viên mở thừa ở hướng đó; khác bản chất với danh sách rule rỗng.

**Che khuất/ngoại lệ:** Allow-all khác đã tồn tại hoặc phía đối diện vẫn chặn luồng.

**Witness cần có:** Peer và cổng bị cấm bởi baseline; kiểm tra cả cổng ngoài danh sách ứng dụng nếu nằm trong F.

Cơ sở đối chiếu: [1], [2]. Operator do chuyên đề đề xuất; nhãn case chưa được xác nhận chỉ bằng thẻ này.


## Phụ lục B. Checklist rà soát một case

- Baseline/TAM/inventory/profile đã được version và khóa hash chưa?
- Baseline có khớp intent trên toàn F hay còn lỗi sẵn?
- Candidate có hợp lệ sau defaulting/admission, và chỉ thay đổi như hồ sơ mô tả không?
- Precondition/hậu điều kiện của operator có được kiểm tra, nhất là xóa phần tử cuối?
- Có witness cụ thể và listener/phương pháp quan sát phù hợp với protocol không?
- Đã xét các policy overlap, isolation, chiều đối diện và namespace chưa?
- Nhãn mô tả toàn bộ Gₘ trong F hay chỉ một witness? Nếu chỉ witness, có ghi partial-label không?
- Có bằng chứng phân biệt equivalent-on-F, masked và lỗi không quan sát được không?
- Reviewer hoặc công cụ độc lập đã thẩm định trước khi xem output detector chưa?
- Lỗi exec/readiness/convergence có được giữ thành trạng thái riêng không?
- Skipped flows có còn nằm trong đánh giá bỏ sót của change-aware không?
- Có lưu candidate, raw samples, báo cáo, các lần thất bại và kết quả khôi phục không?

## Tài liệu tham khảo và mức độ khai thác

[1] Kubernetes Authors. Network Policies, tài liệu phiên bản 1.33. Nguồn quy phạm về cô lập, peer và lifecycle; đã đọc phần liên quan. https://v1-33.docs.kubernetes.io/docs/concepts/services-networking/network-policies/

[2] Kubernetes Authors. NetworkPolicy API Reference, networking.k8s.io/v1. Đối chiếu trường dữ liệu; khi triển khai phải kiểm tra schema đúng phiên bản cluster. https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/

[3] Kubernetes Authors. Labels and Selectors. Nguồn ngữ nghĩa selector; đã đọc phần liên quan. https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/

[4] Y. Jia và M. Harman. An Analysis and Survey of the Development of Mutation Testing. IEEE Transactions on Software Engineering, 37(5), 649–678, 2011. DOI: 10.1109/TSE.2010.62. Khai thác metadata, abstract và phần nội dung bản tác giả được công bố; không tái thực hiện khảo sát gốc. https://doi.org/10.1109/TSE.2010.62 ; bản tác giả: https://www.researchgate.net/publication/220069671_An_Analysis_and_Survey_of_the_Development_of_Mutation_Testing

[5] R. Just, D. Jalali, L. Inozemtseva, M. D. Ernst, R. Holmes và G. Fraser. Are Mutants a Valid Substitute for Real Faults in Software Testing? FSE 2014, 654–665. Bản toàn văn do tác giả cung cấp; dùng kết luận trong đúng phạm vi nghiên cứu gốc. https://homes.cs.washington.edu/~rjust/publ/mutants_real_faults_fse_2014.pdf

[6] Y. Li, C. Jia, X. Hu và J. Li. Kano: Efficient Container Network Policy Verification. HOTI 2020. Bản toàn văn trên trang nhóm nghiên cứu; khai thác mô hình và phần constraints/incremental verification. https://tsinghua-nslab.org/assets/files/Kano_HOTI20_Yifan-a6ff23535bfdb151a6fd2f18ce43e15d.pdf

[7] H. Kang và S. Shin. Verikube: Automatic and Efficient Verification for Container Network Policies. IEICE Transactions on Information and Systems, E105.D(12), 2131–2134, 2022. DOI: 10.1587/transinf.2022EDL8046. Trong chuyên đề chỉ xác minh metadata và abstract nhà xuất bản. https://www.jstage.jst.go.jp/article/transinf/E105.D/12/E105.D_2022EDL8046/_article

[8] J. Bufalino, J. L. Martin-Navarro, M. Di Francesco và T. Aura. Inside Job: Defending Kubernetes Clusters Against Network Misconfigurations. arXiv:2506.21134v1, 2025. Đọc bản HTML/toàn văn v1; số liệu trích là của bài, không phải của chuyên đề. https://arxiv.org/html/2506.21134v1

[9] np-guard maintainers. netpol-analyzer, repository và README chính thức. Dùng mô tả năng lực, không coi là đánh giá hiệu năng độc lập. https://github.com/np-guard/netpol-analyzer

[10] inovex maintainers. illuminatio, repository và README chính thức; trang dự án ghi archived tại thời điểm truy cập. https://github.com/inovex/illuminatio

[11] Cyclonus maintainers. Cyclonus, repository và README chính thức. https://github.com/mattfenwick/cyclonus

[12] Kubernetes Authors. NetworkPolicy end-to-end tests, tag v1.33.0. Mã nguồn làm tham chiếu fixture đặc tả. https://github.com/kubernetes/kubernetes/blob/v1.33.0/test/e2e/network/netpol/network_policy.go

[13] Cilium Authors. Endpoint Lifecycle. Tài liệu trạng thái endpoint; phải đối chiếu phiên bản khi hiện thực barrier. https://docs.cilium.io/en/stable/security/policy/lifecycle/

[14] Kubernetes Authors. Debugging DNS Resolution. Tham chiếu kiểm tra dependency DNS và Service/endpoint. https://kubernetes.io/docs/tasks/administer-cluster/dns-debugging-resolution/

[15] Kubernetes Authors. Service API Reference. Tham chiếu cổng Service, targetPort và selector. https://kubernetes.io/docs/reference/kubernetes-api/core/service-v1/

[16] Kubernetes Authors. Kubernetes API Concepts, phần Dry-run. Tham chiếu kiểm tra yêu cầu API không lưu thay đổi. https://kubernetes.io/docs/reference/using-api/api-concepts/

Các nguồn web được đối chiếu ngày 29/09/2026. Trang stable/latest và repository có thể thay đổi; khi dùng công cụ trong benchmark phải khóa commit/version riêng. Không có tỷ lệ lỗi, mức độ phổ biến hay hiệu năng mới nào được suy ra chỉ từ số nguồn trong danh mục.
