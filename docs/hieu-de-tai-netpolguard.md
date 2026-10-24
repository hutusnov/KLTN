# HIỂU ĐỀ TÀI NETPOLGUARD TỪ ĐẦU ĐẾN CUỐI

Tài liệu để nắm bản chất, đọc code có định hướng và tự giải thích được khóa luận.

Ngày tổng hợp: 15/10/2026. Mốc mã nguồn đối chiếu: 7a50764. Kết quả thực nghiệm được dẫn từ các lượt đã lưu ngày 14/10/2026; tài liệu này không tạo thêm kết quả đo mới.

Tên đề tài trong đề cương: “Giải pháp kiểm thử hồi quy chính sách mạng và hỗ trợ khắc phục bằng trí tuệ nhân tạo cho hệ thống Kubernetes”.

## Cách đọc tài liệu này

Đọc mục 1–4 để hiểu vấn đề và cách giải quyết; mục 5–8 để hiểu phần kỹ thuật và nghiên cứu; mục 9–12 để biết đang đứng ở đâu và cần làm gì tiếp. Các ví dụ “shop”, “frontend”, “database” dùng để giải thích, không phải số liệu thí nghiệm. Kết quả thật luôn có đường dẫn bằng chứng.

Điều cần nhớ xuyên suốt: chạy được một công cụ, kiểm chứng được một bộ lab và chứng minh được kết luận nghiên cứu là ba mức khác nhau.

## 1. Nếu chỉ cần hiểu đề tài trong một phút

Một ứng dụng gồm nhiều thành phần cần gọi nhau qua mạng. Ta muốn những kết nối cần thiết hoạt động, đồng thời những kết nối không được phép phải bị chặn. Người phát triển sửa cấu hình có thể vô tình làm mất một kết nối cần thiết hoặc mở ra một đường truy cập không nên có.

NetPolGuard hướng tới việc phát hiện các sai lệch đó trước khi ghép thay đổi vào nhánh chính. Người phát triển khai báo trước kết nối nào phải được phép và kết nối nào phải bị chặn. Công cụ thử kết nối thật trong môi trường kiểm thử, so sánh điều quan sát được với điều đã khai báo, rồi báo sai lệch và cung cấp bằng chứng.

Đề tài còn hỏi: có thể chỉ kiểm tra phần liên quan tới thay đổi để tiết kiệm thời gian hay không, và việc tiết kiệm đó có làm bỏ sót lỗi không? Sau khi phát hiện lỗi, AI được dự kiến dùng để đề xuất cách sửa; bản sửa phải được kiểm tra lại trước khi người phát triển xem xét áp dụng.

Sản phẩm cuối cùng cần có cả công cụ và thực nghiệm: công cụ trả lời một thay đổi cụ thể có gây sai lệch không; thực nghiệm trả lời phương pháp phát hiện chính xác và tốn bao nhiêu chi phí trong phạm vi đánh giá.

## 2. Những khái niệm tối thiểu cần hiểu

### 2.1. Hãy bắt đầu bằng một ứng dụng bán hàng

Giả sử ứng dụng có frontend hiển thị giao diện, API xử lý đơn hàng và database lưu dữ liệu. Một luồng bình thường là frontend gọi API, rồi API gọi database. Một tác vụ ngoài ứng dụng không có lý do nghiệp vụ để gọi thẳng database.

Kubernetes giúp triển khai và quản lý các thành phần này. Trong bài toán đang làm, cần phân biệt các khái niệm sau:

| Khái niệm | Hiểu theo ví dụ | Vai trò với đề tài |
|---|---|---|
| Cluster | Cụm máy chạy ứng dụng | Nơi triển khai và đo kết nối |
| Node | Một máy trong cụm | Vị trí chạy Pod; khác node có thể tạo ngữ cảnh mạng khác |
| Pod | Một đơn vị chạy container, ví dụ một bản sao API | Đối tượng nguồn/đích thực tế khi thử kết nối |
| Workload | Thành phần ứng dụng được quản lý, có thể có nhiều Pod | Danh tính logic được khai báo trong TAM |
| Namespace | Phạm vi tổ chức tài nguyên, ví dụ shop và monitoring | Một phần ngữ cảnh chọn nguồn/đích; không tự đồng nghĩa cách ly mạng |
| Label | Nhãn như role=api | Dữ liệu để chọn nhóm Pod |
| Selector | Điều kiện như “chọn Pod có role=api” | Xác định policy áp dụng cho ai hoặc cho phép ai |
| Service | Điểm truy cập ổn định tới các Pod phù hợp | Cần tránh để Pod thử nghiệm trở thành backend phục vụ ứng dụng |
| Manifest/YAML | Tệp mô tả tài nguyên | Nội dung có thể bị thay đổi trong Git |
| CNI/Cilium | Thành phần mạng; Cilium là backend lab hiện dùng | Thực thi policy và cung cấp trạng thái phục vụ kiểm chứng |
| PR | Đề nghị ghép thay đổi mã/cấu hình | Thời điểm dự kiến chạy kiểm thử trước khi merge |

### 2.2. NetworkPolicy làm gì?

NetworkPolicy mô tả quyền kết nối theo đối tượng mạng và cổng/giao thức. Ingress là hướng vào Pod đích; egress là hướng ra từ Pod nguồn. Một kết nối cần được cả hai phía cho phép. Policy có tính cộng gộp: thêm một policy cho phép có thể mở quyền dù một policy khác chỉ dùng để cô lập mặc định. Xóa policy cuối cùng đang cô lập một hướng cũng có thể làm hướng đó mở trở lại. Các điểm này giải thích vì sao đổi ít dòng YAML vẫn có thể gây tác động rộng. Nguồn: [Network Policies, Kubernetes v1.33](https://v1-33.docs.kubernetes.io/docs/concepts/services-networking/network-policies/).

Phạm vi đề tài là kiểm tra kết nối ở L3/L4, tức mức địa chỉ/đối tượng mạng, cổng và giao thức. Kết nối TCP thành công tới cổng API không chứng minh nghiệp vụ đặt hàng đúng, cũng không chứng minh người gọi có quyền đọc một HTTP path cụ thể. Kiểm thử nghiệp vụ và xác thực người dùng là những lớp khác.

### 2.3. “Hồi quy” nghĩa là gì?

Hồi quy là hành vi vốn đúng bị làm sai sau một thay đổi. Ví dụ, trước PR frontend gọi API được; sau PR đổi selector, đường kết nối đó bị chặn. Hoặc trước PR outsider không gọi được database; sau khi xóa nhầm policy, đường đó lại mở.

NetPolGuard quan tâm cả mất quyền cần thiết lẫn phát sinh quyền ngoài ý định. Chỉ kiểm tra “ứng dụng vẫn chạy” có thể bỏ qua trường hợp mở thừa quyền mà người dùng bình thường không nhận ra.

## 3. Mục tiêu, ý nghĩa và phần nghiên cứu

### 3.1. Vấn đề này có đáng làm không?

Có giá trị thực tế vì sai lệch mạng có thể ảnh hưởng hai phía: tính sẵn sàng của ứng dụng khi kết nối hợp lệ bị chặn, và mức cách ly khi kết nối đáng lẽ bị chặn lại được phép. Phát hiện trước khi merge giúp người phát triển sửa trong môi trường kiểm thử, thay vì đợi sự cố mới truy nguyên.

Giá trị của công cụ phụ thuộc chất lượng ý định đầu vào. Nếu người khai báo quên một quan hệ nhạy cảm, công cụ không thể tự bảo đảm quan hệ đó an toàn. Vì vậy đề tài nghiên cứu kiểm thử theo một đặc tả có phạm vi rõ ràng, không tuyên bố bảo vệ toàn diện mọi kết nối của mọi hệ thống.

Việc một bài toán đáng giải quyết chưa chứng minh cách giải quyết này mới hoặc tốt hơn cách khác. Khóa luận cần đối chiếu công trình liên quan và có thực nghiệm phù hợp. Tính mới ở đây là điều phải lập luận và đánh giá, không tự xuất hiện chỉ vì đã viết được phần mềm.

### 3.2. Bốn mục tiêu theo đề cương

| Mục tiêu | Nói dễ hiểu | Sản phẩm cần có |
|---|---|---|
| MT1: biểu diễn ý định và quan sát | Biết “muốn gì” và “đã đo thấy gì” | TAM, OAM, validator và bộ đo |
| MT2: phát hiện hồi quy và tích hợp CI/CD | Kiểm tra thay đổi trước khi ghép, báo đúng loại sai lệch | Hai chiến lược đo, comparator, CLI, pipeline |
| MT3: xây bộ chuẩn có nhãn | Có bộ đề và đáp án đáng tin để kiểm tra công cụ | Mutation, ground truth, runner, số liệu độ chính xác/chi phí |
| MT4: AI hỗ trợ khắc phục | Đề xuất bản sửa rồi kiểm chứng bản sửa | Ngữ cảnh đầu vào, sinh patch, sandbox, kết quả đánh giá |

### 3.3. Ba câu hỏi cần trả lời bằng dữ liệu

RQ1: Công cụ tìm và phân loại sai lệch chính xác tới đâu? Cần so kết luận của detector với nhãn được xác lập độc lập.

RQ2: Đo theo thay đổi tiết kiệm bao nhiêu so với đo toàn bộ quan hệ? Có bỏ sót lỗi nào, ở nhóm lỗi nào và khi nào phải quay về đo toàn bộ?

RQ3: AI sửa được lỗi tới mức nào sau khi kiểm chứng, so với các cấu hình đối chiếu đã thống nhất? Một lời giải thích nghe hợp lý chưa chứng minh bản vá đúng.

Theo thiết kế nghiên cứu trong repo, RQ1/RQ2 là trọng tâm và RQ3 hỗ trợ. Tuy vậy AI vẫn là một mục tiêu trong đề cương được gửi; không thể tự bỏ phần này khi báo hoàn thành toàn khóa luận. Nếu thay đổi phạm vi, cần thống nhất với người hướng dẫn.

## 4. TAM, OAM và kết luận: hiểu bằng một ví dụ xuyên suốt

### 4.1. TAM là bản yêu cầu kết nối

TAM — Target Access Matrix — ghi điều ứng dụng cần, không phải bản chép lại những gì policy hiện tại đang làm. Một relation là một quan hệ có hướng: nguồn → đích, một cổng, một giao thức và kỳ vọng allow/deny.

Ví dụ minh họa:

| Relation | Nguồn → đích | Cổng/giao thức | Kỳ vọng |
|---|---|---|---|
| A | frontend → API | TCP/8080 | allow |
| B | API → database | TCP/5432 | allow |
| C | outsider → database | TCP/5432 | deny |
| D | frontend → database | TCP/5432 | deny |

TAM được xây từ kiến trúc và yêu cầu của ứng dụng, rồi rà soát. Nếu tự sinh TAM từ một policy đang sai, công cụ có thể xác nhận đúng cái sai đó. Đây là lý do ý định và cấu hình thực thi phải được phân biệt.

Trong hợp đồng KLTN hiện tại, các quan hệ deny phải được khai báo rõ. Quan hệ không nằm trong TAM nằm ngoài phạm vi kết luận; không tự xem nó là deny. Ví dụ thiếu dòng D thì không được tuyên bố đã kiểm chứng frontend bị cấm gọi database.

### 4.2. OAM là biên bản đo

OAM — Observed Access Matrix — lưu kế hoạch đo, danh tính nguồn/đích thực tế và các lần thử cùng điều kiện kiểm chứng. Nó cung cấp dữ liệu để comparator kết luận. Không được điền một dòng “kết nối thành công” khi mới chỉ lập kế hoạch hoặc đọc YAML.

Một relation logic có thể ứng với nhiều cặp Pod khi ứng dụng có nhiều bản sao. Mỗi cặp có thể đo nhiều lần. Vì vậy 10 relation không mặc nhiên bằng 10 socket, và nhiều socket trong cùng lượt không mặc nhiên là nhiều thí nghiệm độc lập.

### 4.3. So sánh ra kết quả gì?

| TAM yêu cầu | Quan sát đủ điều kiện | Kết luận |
|---|---|---|
| allow | allow | match: khớp |
| deny | deny | match: khớp |
| deny | allow | over-permission: mở thừa quyền |
| allow | deny | under-permission: chặn quyền cần thiết |
| Bất kỳ | Chưa đo | untested |
| Bất kỳ | Dữ liệu/điều kiện đo không đủ | inconclusive |

Đề cương còn gọi hai loại lỗi là Over-Permissive và Over-Restrictive. Trong code/report, các tên tương ứng là over-permission và under-permission. Chúng chỉ cùng hai hướng sai lệch, không phải bốn loại lỗi khác nhau.

Một timeout đơn lẻ có thể do target chưa sẵn sàng, listener hỏng hoặc mạng có vấn đề. Nó chưa đủ để kết luận policy đã chặn đúng. Điều quan trọng là quan sát phải có bằng chứng đi kèm; “không kết nối được” và “bị policy chặn” không tự đồng nhất.

## 5. Từ một PR đến báo cáo cuối: hệ thống dự kiến làm gì?

Sơ đồ luồng mục tiêu:

```text
PR + manifest trước/sau + TAM
        ↓
Kiểm tra đầu vào → Phân tích thay đổi → Lập kế hoạch đo
        ↓
Triển khai môi trường kiểm thử → Chờ ứng dụng/policy sẵn sàng
        ↓
Probe thực tế + control → OAM → So sánh với TAM
        ↓
Báo cáo + trạng thái CI
        ↓ nếu có sai lệch
AI đề xuất patch → kiểm chứng trong sandbox → người phát triển duyệt
```

Đây là đích đến của toàn đề tài. Hiện có nhiều mô-đun và các luồng lab đã chạy được; chưa có bằng chứng hoàn thành toàn luồng tự động này trên các ứng dụng trong đề cương.

### 5.1. Mỗi khối nhận gì và trả gì?

| Khối | Đầu vào → đầu ra | Việc nó không thể tự quyết định |
|---|---|---|
| Validator | TAM/OAM → hợp lệ hoặc danh sách lỗi cấu trúc/tham chiếu | Không xác nhận ý định nghiệp vụ đúng |
| Change Analyzer | Hai snapshot → tài nguyên/trường thay đổi, phạm vi dự kiến | Không khẳng định kết nối thực tế |
| Probe Planner | TAM + thay đổi → relation cần đo và lý do chọn | Không coi relation được chọn là đã đo |
| Orchestrator | Cấu hình chạy → điều phối các bước và cleanup | Không bỏ qua lỗi hạ tầng để ép pass |
| Probe engine | Nguồn/đích thực tế + điều kiện đo → attempts và evidence | Không tự sinh đáp án ground truth |
| Diff engine | TAM + OAM → phân loại từng relation | Không kết luận cho quan hệ ngoài TAM |
| CI gate | Report + trạng thái thực thi → trạng thái kiểm thử PR | Không dùng exit 0 của lệnh lập kế hoạch làm bằng chứng toàn hệ thống đúng |

### 5.2. Probe Pod và revision policy giải quyết điều gì?

Probe là phép thử kết nối chủ động. Pod probe chuyên dụng giúp công cụ không phụ thuộc container ứng dụng có cài curl hay công cụ mạng hay không. Nhưng probe phải đại diện đúng nguồn cần đo. Nếu nguồn thật thuộc nhóm bị chặn mà probe thuộc nhóm được phép, kết quả sẽ gây hiểu nhầm.

Runtime hiện kiểm tra namespace, label, node và Cilium identity của nguồn/probe trong phạm vi hỗ trợ. Nó còn kiểm tra Service/EndpointSlice để Pod thử không trở thành backend ready của ứng dụng. Những kiểm tra này quan trọng vì công cụ đo không nên làm thay đổi chính hệ thống đang được đo. Có giới hạn với sidecar/mesh và các ngữ cảnh chưa hỗ trợ.

Revision policy giải quyết vấn đề thời điểm: API đã nhận cấu hình mới nhưng backend mạng có thể chưa áp dụng xong. Đo quá sớm có thể thấy hành vi cũ rồi kết luận sai về cấu hình mới. Trong runtime hiện tại, barrier chờ policy được import vào Cilium, lấy revision repository và kiểm tra endpoint đã realized revision đạt yêu cầu; sau đo kiểm tra lại trạng thái và identity.

Có ba dấu hiệu khác nhau: Git commit xác định bản cấu hình trong mã nguồn; Kubernetes resourceVersion theo dõi thay đổi đối tượng API; Cilium policy revision giúp kiểm tra trạng thái xử lý/thực thi phía backend. Không dùng resourceVersion như bằng chứng dataplane đã sẵn sàng. Cách kiểm tra đang dùng là cơ chế cụ thể của lab Cilium, không phải bảo đảm cho mọi CNI. Xem src/netpolguard/runtime/dedicated.py và docs/runtime-controls.md.

### 5.3. Control giống kiểm tra dụng cụ đo trước khi đo

Giả sử muốn xác định một cửa bị khóa. Nếu chìa khóa thử đã hỏng, việc không mở được cửa không chứng minh ổ khóa hoạt động đúng. Tương tự, probe cần kiểm tra listener đích và các đường mạng đối chứng trước/sau phép thử.

Runtime Sprint 2 có control listener và control mạng allow/deny gắn với từng attempt. Negative control cần bằng chứng policy drop phù hợp. Nếu control không hoạt động, kết quả phải giữ là chưa kết luận. Riêng pilot mutation Sprint 3 dùng đường đo độc lập và localhost listener control; mức bảo đảm khác với runtime chính, nên không xuất dữ liệu pilot như một OAM đã đủ control của detector.

### 5.4. CI phải xử lý kết quả ra sao?

Runtime hiện phân biệt khớp, có drift, đầu vào lỗi và thiếu bằng chứng. Mã thoát tương ứng thường là 0, 1, 2, 3; report giữ chi tiết từng loại. Lỗi cleanup có thể làm mã thoát điều phối khác mã connectivity. Một pipeline hoàn chỉnh phải sử dụng kết quả đúng ngữ cảnh, không coi “không phát hiện drift vì chưa đo được” là đạt.

Phần còn phải thống nhất khi tích hợp change-aware là điều kiện chấp nhận kết quả chọn một phần: relation bị bỏ qua hiện vẫn là untested. Không được âm thầm đổi untested thành match để pipeline hiện màu xanh. Cần mô tả rõ phạm vi đã kiểm tra và chính sách dùng baseline/fallback; đây là công việc điều phối và đánh giá còn lại.

## 6. Full-matrix và change-aware: tiết kiệm bằng cách nào?

Full-matrix đo toàn bộ relation được khai báo trong TAM, gồm cả allow và deny. “Toàn bộ” ở đây là toàn bộ đặc tả đã khai báo, không phải tất cả cặp Pod và tất cả cổng trên cluster. Nó là chiến lược tham chiếu; nếu bộ đo có lỗi thì full-matrix cũng có thể kết luận sai.

Change-aware dùng thay đổi trong PR để chọn một tập relation có khả năng bị ảnh hưởng. Nếu chỉ policy ở namespace shop thay đổi, planner hiện chọn các relation có nguồn hoặc đích ở shop. Quan hệ qua namespace vẫn được xét. Thay đổi namespace hoặc tài nguyên chưa hỗ trợ có thể khiến planner chọn toàn bộ.

Ví dụ minh họa: TAM có 100 relation, planner chọn 30. Điều này chỉ cho biết giảm 70% relation trong kế hoạch. Chưa biết giảm bao nhiêu socket vì replica/retry, chưa biết giảm thời gian tổng vì còn dựng cụm và chờ policy, cũng chưa biết có bỏ sót lỗi trong 70 relation còn lại hay không.

Planner hiện dùng heuristic namespace-endpoints-v1, tức một quy tắc chọn phạm vi thực dụng. Dependency graph lưu liên hệ tài nguyên/namespace/workload/selector để giải thích quyết định; nó chưa phải mô hình chứng minh đầy đủ mọi kết nối. Những cạnh candidate không khẳng định một selector thực sự khớp.

Đánh giá đúng phải chạy hai chiến lược trên cùng case, cùng môi trường và cấu hình đo, có lặp lại và giữ toàn bộ nhãn làm chuẩn. Nếu một relation lỗi bị bỏ qua, đó là bỏ sót trong đánh giá end-to-end. Không được chỉ chấm trên những relation chiến lược đã chọn, vì làm vậy sẽ che phần bị bỏ qua.

## 7. Mutation và ground truth: vì sao phải tự tạo lỗi?

### 7.1. Cần một bộ đề có đáp án trước khi chấm công cụ

Nếu chỉ chạy NetPolGuard trên ứng dụng rồi thấy báo “không có lỗi”, ta chưa biết công cụ tốt hay ứng dụng chưa chứa lỗi nào có thể phát hiện. Mutation tạo một thay đổi có kiểm soát từ baseline để đặt ra một tình huống mà tác động dự kiến được phân tích trước.

Taxonomy là cách chia lỗi thành nhóm. Operator là phép biến đổi cụ thể. Case là operator áp dụng vào một baseline với tham số và ngữ cảnh cụ thể. Ground truth là nhãn chuẩn được xác lập cho case. Một operator đổi cổng có thể tạo ra nhiều case; không nên gọi tất cả các trường hợp là các operator độc lập.

### 7.2. Một ví dụ thật trong corpus hiện tại

Ca S3-006 đổi grant từ TCP/8080 sang TCP/8081, giữ TAM nguyên. Nhãn dự kiến: r1 và r3 thiếu quyền, r5 thừa quyền; các relation khác không đổi. Đích có listener ở cả hai cổng để việc mất kết nối không đơn giản do cổng mới không có ứng dụng lắng nghe.

Nhãn được ghi trước phép đo. Sau đó kiểm tra manifest qua API và dùng pilot độc lập để đối chiếu tác động. Evidence nằm ở results/s3-pilot-20261014-05/S3-006/mutant/measurement.json; case và lập luận ở benchmarks/mutations/v2/S3-006/case.json. Pilot đã hỗ trợ nhãn dự kiến này; review độc lập của bộ ca vẫn pending.

### 7.3. Không phải sửa YAML nào cũng tạo một lỗi connectivity

| Loại case | Ý nghĩa | Cách sử dụng |
|---|---|---|
| Valid-changing | API hợp lệ và đổi quyền trên tập TAM | Dùng đánh giá phát hiện sai lệch khi nhãn được chấp nhận |
| Equivalent-on-F | Thay manifest nhưng quyền không đổi trên tập relation F | Đối chứng để kiểm tra báo động giả |
| Invalid | API từ chối cấu hình | Kiểm tra xử lý đầu vào; không giả làm lỗi connectivity |
| Inconclusive khi đo | Chưa đủ bằng chứng runtime | Giữ lại nguyên nhân; không ép thành pass hoặc bỏ âm thầm |

Ví dụ một policy mở quyền có thể che tác động của policy khác; xóa một rule chưa chắc chặn kết nối. Vì vậy expected drift phải xét cả baseline, không suy máy móc từ tên operator. Equivalent-on-F chỉ nói không đổi trên tập TAM đang xét, không chứng minh tương đương trên mọi kết nối có thể có.

### 7.4. Đáp án độc lập khác đáp án lấy từ chính detector

Nếu chạy detector rồi dùng kết quả của nó làm ground truth, sau đó so detector với ground truth đó, phép đánh giá sẽ tự xác nhận chính nó. Quy trình cần lập luận trước, rà soát độc lập, lưu snapshot/hash và phép đo hỗ trợ. Model tham chiếu do cùng nhóm viết giúp bắt lỗi nhất quán, nhưng không tự thay thế review độc lập.

Corpus hiện có 25 ca: 20 valid-changing, 3 equivalent-on-F và 2 invalid. Nó được xây dựng từ đặc tả, trên một micro-fixture có hai namespace, bảy Pod và chín relation. Đây là bộ khởi đầu để kiểm chứng phương pháp xây case, chưa đại diện đầy đủ lỗi vận hành thực tế hay các ứng dụng lớn trong đề cương.

Đề cương yêu cầu catalog có cơ sở từ các nhóm lỗi nghiên cứu thực nghiệm. Vì thế ngoài review nhãn, bước mở rộng còn cần nối từng nhóm/case với bằng chứng nghiên cứu phù hợp và nêu rõ trường hợp nào chỉ là suy dẫn đặc tả. Không đổi tên provenance của bộ hiện tại thành empirical nếu chưa có nguồn chứng minh.

## 8. Đo kết quả nghiên cứu và đánh giá AI như thế nào?

### 8.1. Bốn chỉ số độ chính xác, bằng ví dụ dễ tính

Giả sử một tập minh họa có 10 relation thật sự sai và 90 relation đúng. Detector báo đúng 8 relation sai, bỏ sót 2 relation sai, đồng thời báo nhầm 3 relation đúng. Khi đó TP=8, FN=2, FP=3, TN=87. Đây là số giả định để giải thích công thức, không phải số liệu NetPolGuard.

| Chỉ số | Câu hỏi dễ hiểu | Tính trong ví dụ |
|---|---|---|
| Precision | Trong những chỗ bị báo lỗi, bao nhiêu chỗ thực sự sai? | 8/(8+3) ≈ 72,7% |
| Recall | Trong những chỗ thực sự sai, tìm được bao nhiêu? | 8/(8+2) = 80% |
| F1 | Đánh giá kết hợp precision và recall | 2×8/(2×8+3+2) ≈ 76,2% |
| FPR | Trong các quan hệ đúng, bao nhiêu bị báo nhầm? | 3/(3+87) ≈ 3,3% |

Nhầm over thành under cần được ghi riêng. Thiếu dữ liệu hoặc không chọn đo phải xuất hiện trong coverage và số bỏ sót tương ứng; mẫu số bằng không thì ghi không xác định. Trong cách chấm không-cảnh-báo, một relation đúng nhưng chưa đo có thể không tạo FP, song điều đó không phải bằng chứng connectivity đã được kiểm chứng.

### 8.2. Đo chi phí phải tính công việc thật

Cần giữ số socket, retry, thời gian lập kế hoạch, triển khai, chờ readiness/revision, thăm dò và toàn pipeline. Chỉ đo thời gian socket rồi tuyên bố pipeline nhanh hơn sẽ bỏ qua những khâu có thể chiếm phần lớn thời gian.

Số mẫu và số lần lặp phải được định nghĩa trước. Lặp nhiều socket trong một lượt không thay cho những lượt thiết lập/thực thi độc lập. Kết quả cần tách theo nhóm lỗi và ứng dụng để tránh một nhóm dễ chi phối điểm trung bình.

Các ngưỡng như precision/recall 0,95 hoặc giảm probe 30% trong tài liệu thiết kế là mục tiêu/giả thuyết để kiểm chứng, chưa phải kết quả đã đạt. Nếu không đạt, vẫn có thể phân tích nguyên nhân và giới hạn một cách có giá trị; không sửa đáp án hoặc bỏ các ca khó để ép đạt ngưỡng.

### 8.3. AI nằm sau bước phát hiện và trước bước duyệt của con người

Khi có sai lệch, AI được cung cấp TAM, report, policy liên quan, labels/namespace và diff. Nó đề xuất patch cùng giải thích. Ví dụ, khi r1 bị chặn vì selector sai, patch hợp lý có thể sửa selector; còn mở tất cả lưu lượng tuy giúp r1 hoạt động nhưng có thể làm r2/r4 thừa quyền.

Patch cần qua bốn kiểm tra: YAML hợp lệ; API chấp nhận; lỗi mục tiêu được sửa; toàn tập TAM kiểm chứng không phát sinh sai lệch mới. Sau đó mới đưa gợi ý để người phát triển duyệt. Kết luận “không phát sinh sai lệch” chỉ có giá trị trong phạm vi đã kiểm chứng, không phải bảo đảm an toàn tuyệt đối.

Đề cương gửi kèm dự kiến mô hình chạy cục bộ làm cấu hình chính và mô hình đám mây để đối chiếu. Tài liệu thiết kế trong repo còn đề xuất đối chiếu rule-based, tức cách sửa theo quy tắc định sẵn. Đây là những trục so sánh khác nhau; cần thống nhất trước thí nghiệm. Hiện chưa có mô-đun AI hay kết quả kiểm chứng patch trong phạm vi mã nguồn/evidence đã đọc.

## 9. Đã làm đến đâu, và các con số thực sự nói gì?

### 9.1. Trạng thái theo thành phần tại mốc đối chiếu

| Thành phần | Đã có | Còn thiếu để kết luận toàn đề tài |
|---|---|---|
| TAM/OAM và comparator | Schema, validator, phân loại, báo cáo | Đặc tả/baseline được rà soát trên ứng dụng benchmark |
| Probe và revision barrier | Runtime cùng control; chạy lab Cilium một node | Mở rộng phạm vi đo và E0 phù hợp các trường hợp đánh giá chính |
| Change Analyzer/Planner | Phân tích/lập kế hoạch offline, full-matrix/change-aware | Nối thực thi change-aware đầy đủ và chốt ý nghĩa CI khi bỏ qua relation |
| Offline orchestration | run-offline xử lý OAM đã có | Không tự triển khai hoặc tạo quan sát mới |
| Taxonomy và corpus | 25 ca, guard, nhãn trước đo, pilot và scorer | Review độc lập; mở rộng theo ứng dụng/nguồn lỗi thực nghiệm |
| CI/CD | CLI và mã thoát; các kiểm tra chạy local | Chưa có bằng chứng pipeline GitHub Actions toàn luồng cho PR |
| AI remediation | Định hướng và tiêu chí trong đề cương | Mô-đun, sandbox patch, tích hợp và số liệu đánh giá |
| Kết luận RQ1/RQ2/RQ3 | Có cơ sở thiết kế và pilot | Chưa có bộ thực nghiệm chính để khẳng định các giả thuyết |

Đẩy mã lên GitHub main chỉ là đưa sản phẩm vào repository chung. Nó không tự biến thành CI đang chạy trên mỗi PR, cũng không tự chứng minh khóa luận đã hoàn tất.

### 9.2. Ba loại bằng chứng hiện có

129 unit test đạt cho biết các trường hợp kiểm thử phần mềm hiện có đã qua. Một phần dùng dữ liệu mô phỏng để kiểm tra logic; con số này không đồng nghĩa 129 thí nghiệm Kubernetes hay độ chính xác 100%.

Sprint 2 có bảy ca cluster đúng kỳ vọng, 93 mẫu chính và 465 control. “Đúng kỳ vọng” gồm cả phát hiện drift và trả inconclusive khi cần; không có nghĩa cả bảy ca đều pass connectivity. Ca UDP bị chặn còn giữ inconclusive theo hợp đồng hiện tại. Đây là bằng chứng runtime trong phạm vi lab được hỗ trợ. Xem docs/sprint-2/ket-qua-tich-hop-20261014.md.

Sprint 3 có 23/23 ca hợp lệ phù hợp nhãn dự kiến, hai ca invalid bị API từ chối; 936 socket chính và 600 localhost listener controls. Đây là pilot kiểm chứng nhãn bằng đường đo độc lập, không phải phép đánh giá detector full-matrix/change-aware trên toàn corpus. Vì vậy không được diễn giải thành “NetPolGuard recall 100%”. Xem results/s3-pilot-20261014-05/summary.json.

1.295 kiểm tra acceptance đạt cho biết artifact, hash, nội dung nhãn và liên kết tài liệu đã được đối chiếu theo script. Chúng không phải 1.295 lỗi policy độc lập hay 1.295 xác nhận độ chính xác ngoài thực tế. Xem results/s3-acceptance-20261015/acceptance.json.

### 9.3. Phần tuần 3–6 đóng góp gì vào bức tranh lớn?

Probe, control và revision barrier tạo ra phép đo có căn cứ. Taxonomy, operator và ground-truth candidates tạo ra bộ đề có đáp án để đánh giá phép đo/detector. Hai phần nối nhau ở chỗ: muốn biết công cụ phát hiện đúng, vừa cần dụng cụ đo đáng tin vừa cần đáp án độc lập.

Hai chuyên đề mutation-operators.md và ground-truth-cases.md đã bao phủ nội dung triển khai của các mục tuần 5–6 trong phạm vi micro-fixture. Điều này không có nghĩa mục tiêu MT3 của toàn đề cương đã hoàn thành. MT3 còn bao gồm bộ chuẩn được chấp nhận, triển khai trên ứng dụng và số liệu đánh giá định lượng.

## 10. Những điểm chưa thống nhất giữa đề cương và repo

Tài liệu này dùng đề cương người đọc vừa cung cấp làm mốc để giải thích phạm vi. Các khác biệt dưới đây cần được nhóm thống nhất; không tự sửa đề cương hoặc tự chọn thêm phạm vi chỉ vì một file khác ghi như vậy.

| Nội dung | Đề cương được cung cấp | Tài liệu repo hiện có | Cách hiểu trong tài liệu này |
|---|---|---|---|
| Ứng dụng benchmark | Online Boutique và Sock Shop | Bản research-design ghi TeaStore, Online Boutique, Train Ticket | Theo hai ứng dụng trong đề cương để giải thích mục tiêu; cần đồng bộ thiết kế |
| Hạ tầng bắt buộc | Cloud/đa-CNI là mở rộng nếu đủ tiến độ | Bản research-design ghi NC Cloud/OpenStack và cụm nhiều worker | Không coi kế hoạch hạ tầng đó là bắt buộc đã thống nhất hoặc đã triển khai |
| TAM deny | Đề cương có đoạn mô tả TAM bằng kết nối được phép, nhưng yêu cầu kiểm tra cả deny | Hợp đồng hiện tại yêu cầu khai báo allow/deny rõ ràng | Dùng hợp đồng v1alpha1; làm rõ cách diễn đạt khi chỉnh tài liệu |
| Cơ sở mutation | Nhóm lỗi từ nghiên cứu thực nghiệm | Corpus hiện hành ghi spec-derived | Không gọi corpus hiện tại là tập lỗi thực tế; bổ sung truy vết nguồn khi mở rộng |
| So sánh AI | Mô hình cục bộ và mô hình đám mây | Thiết kế còn có đối chiếu rule-based | Chốt cấu hình đối chiếu trước khi thu số liệu |
| Tiến độ | Thời gian 10/09/2026–10/01/2027; bảng có tuần 1–20 | Sheet chia sprint theo mốc riêng | Cần thống nhất lịch; không suy mọi dòng tuần đã khớp lịch ngày |

Đây là các điểm dễ bị che khi chỉ tập trung viết code. Đồng bộ chúng giúp biết thí nghiệm nào thực sự cần cho bảo vệ và tránh xây quá nhiều phần không phục vụ câu hỏi nghiên cứu.

## 11. Từ đây tới lúc hoàn thành cần làm gì?

Thứ tự dưới đây là lộ trình theo phụ thuộc công việc, không phải một lịch deadline mới thay thế sheet.

| Bước tiếp theo | Việc phải làm | Bằng chứng đủ để chuyển bước |
|---|---|---|
| 1. Chốt phạm vi | Thống nhất hai ứng dụng, hạ tầng, quan hệ TAM, trục so sánh AI | Tài liệu thiết kế và đề cương không mâu thuẫn ở các quyết định chính |
| 2. Chốt baseline/nhãn | Rà soát độc lập; pin manifest/image; giữ các ca khó và lý do loại | Baseline phù hợp TAM; case có nguồn/lập luận và quyết định review thực |
| 3. Hoàn thiện điều phối | Nối planner với runtime; quản lý UID/IP, readiness, revision, OAM, cleanup | Demo cả hai chiến lược, không giả dữ liệu và không coi untested là match |
| 4. Xây experiment runner | Reset baseline, tiêm mutation, chạy lặp, lưu kết quả theo case/strategy | Một lệnh tái lập được lượt thử và không ghi đè raw |
| 5. Đánh giá RQ1/RQ2 | Chạy trên ứng dụng đã chọn, cùng nhãn/cấu hình, có đối chứng | Metric, coverage, chi phí, bỏ sót và phân tích lỗi truy được về raw |
| 6. Tích hợp CI thực tế | Dựng/chạy/dọn trong PR; xuất report và mã thoát đúng | Các PR minh họa match, over, under, lỗi dữ liệu/hạ tầng |
| 7. Hiện thực và đánh giá AI | Sinh patch, kiểm tra bốn điều kiện, so sánh cấu hình đã chốt | Tỷ lệ thành công/thất bại có mẫu số đầy đủ và bản vá truy vết được |
| 8. Chốt luận văn/demo | Đối chiếu từng kết luận với bằng chứng, nêu giới hạn | Báo cáo, code, dữ liệu và demo cùng một câu chuyện nhất quán |

Với nhánh công việc mutation, việc kế tiếp có ý nghĩa nhất là chuyển bộ micro-fixture thành quy trình tiêm/chạy/thu kết quả trên baseline ứng dụng đã chốt, đồng thời hoàn tất review nhãn. Viết thêm nhiều operator mà chưa có baseline và đáp án đáng tin chưa chắc giúp đánh giá tốt hơn.

## 12. Cách tự kiểm tra đã hiểu, thay vì chỉ chạy lệnh

### 12.1. Bài tập đọc một ca từ đầu tới cuối

Mở TAM của corpus và tìm r1/r3/r5. Tự ghi kỳ vọng ba relation trước khi xem kết quả. Mở case S3-006, xác định trường duy nhất được thay và tự suy quan hệ nào bị tác động. Sau đó mới so với expected labels, measurement và report liên quan. Nếu không giải thích được tại sao r5 thừa quyền, quay lại xem baseline ingress, egress và listener của cổng 8081.

Tiếp theo mở một ca control lỗi của Sprint 2. Tìm vì sao kết quả là inconclusive chứ không phải under-permission. Hai bài tập này giúp phân biệt lỗi ứng dụng/policy với lỗi phép đo — phần cốt lõi của đề tài.

### 12.2. Năm câu hỏi nên hỏi trước mỗi lần nhờ sinh code

1. Khối này nhận đầu vào nào và tạo đầu ra nào trong luồng tổng thể?
2. Điều gì được coi là đúng, và đáp án đó đến từ đâu?
3. Nếu dữ liệu thiếu, policy chưa hội tụ hoặc control hỏng, chương trình phải làm gì?
4. Bằng chứng nào cho thấy phần vừa viết hoạt động: unit test, replay hay thực nghiệm mới?
5. Phần này giúp trả lời RQ nào hoặc đáp ứng mục nào của đề cương?

Nếu chưa trả lời được câu 2 và 4 thì nên dừng lại hiểu thiết kế trước khi thêm tính năng. Một chương trình chạy không lỗi chưa đủ nói rằng nó đang đo đúng thứ cần đo.

### 12.3. Một đoạn giới thiệu có thể tự nói lại

“Đề tài của nhóm xây dựng NetPolGuard để kiểm thử hồi quy NetworkPolicy trên Kubernetes theo ý định kết nối do người phát triển khai báo. Công cụ so kết quả thăm dò thực tế với TAM để phát hiện mở thừa quyền hoặc chặn quyền cần thiết. Nghiên cứu so sánh đo toàn bộ relation với đo theo thay đổi về chi phí và nguy cơ bỏ sót, dùng bộ mutation có nhãn độc lập để đánh giá. AI hỗ trợ đề xuất bản vá, nhưng bản vá phải được kiểm chứng trong môi trường cô lập và do con người quyết định áp dụng. Hiện prototype và micro-fixture đã có bằng chứng lab; các thí nghiệm ứng dụng, CI toàn luồng và đánh giá AI còn phải hoàn thiện.”

### 12.4. Những câu cần tự trả lời được

Tại sao cần TAM khi đã có NetworkPolicy? Vì policy là cơ chế đang thực thi, còn TAM là yêu cầu độc lập để phát hiện cơ chế đó làm sai.

Tại sao không lấy full-matrix làm ground truth? Vì full-matrix vẫn dùng một bộ đo có thể sai hoặc thiếu bằng chứng; chiến lược tham chiếu không tự trở thành đáp án chuẩn.

Tại sao cần revision barrier? Vì API nhận policy và backend thực thi policy là hai thời điểm khác nhau; đo trong khoảng chưa hội tụ có thể phản ánh trạng thái cũ.

Tại sao không pass khi planner chọn rỗng? Vì chưa đo được quan hệ nào; điều đó tự nó không chứng minh kết nối đúng.

Tại sao patch “allow all” không phải sửa tốt? Vì có thể phục hồi một đường hợp lệ đồng thời mở thêm đường bị TAM cấm. Cần kiểm chứng toàn tập TAM sau sửa.

## 13. Bản đồ file và nguồn đối chiếu

Các đường dẫn tương đối dưới đây tính từ thư mục gốc KLTN. Bản Word là tài liệu đọc; bản Markdown cùng tên là nguồn nội dung để bảo trì. Mọi kết quả được dẫn là bằng chứng đã lưu, không phát sinh trong quá trình viết tài liệu này.

| Muốn hiểu phần nào | Đọc file nào |
|---|---|
| Phạm vi chính thức được cung cấp | KLTN_DeCuong_23521696_23521782.docx, mục 1–9 và kế hoạch; bản nguồn tại Desktop/KLTN-VIKKO-HUUTU |
| RQ và phương pháp đề xuất | research-design/research-design.md; research-design/research-design-details-2026-09-28.md |
| Nghiên cứu liên quan | literature/related-work-matrix.md |
| TAM/OAM | docs/tam-v1alpha1.md; docs/oam-v1alpha1.md |
| Phân tích và chọn quan hệ | docs/change-analyzer.md; docs/probe-planner.md |
| Probe, control và revision | docs/runtime-controls.md; src/netpolguard/runtime/dedicated.py; runner.py; controls.py |
| Taxonomy/case | docs/mutation-operators.md; docs/ground-truth-cases.md; benchmarks/mutations/v2/corpus.json |
| Bộ nhãn còn chờ review | docs/sprint-3/review-protocol.md |
| Kết quả runtime Sprint 2 | results/s2-final-verification-20261014/runtime-summary.json; docs/sprint-2/ket-qua-tich-hop-20261014.md |
| Kết quả pilot Sprint 3 | results/s3-pilot-20261014-05/summary.json; docs/sprint-3/README.md |
| 129 test và kiểm tra tĩnh | results/s3-verification-20261014-04/tests.txt; planner-compatibility.json |
| Hash và đối chiếu bằng chứng | results/s3-acceptance-20261015/acceptance.json |
| Cách chấm điểm | src/netpolguard/mutations/scoring.py; tests/test_mutation_scoring.py |
| Ngữ nghĩa NetworkPolicy | https://v1-33.docs.kubernetes.io/docs/concepts/services-networking/network-policies/ |

Tài liệu không lặp lại các con số thống kê từ paper trong đề cương như kết quả đã kiểm chứng ở đây. Khi dùng chúng trong luận văn, cần đối chiếu bài gốc, định nghĩa loại lỗi và phạm vi dữ liệu. Quan hệ giữa khảo sát, giả thuyết, prototype và bằng chứng thực nghiệm cần luôn được giữ rõ ràng.
