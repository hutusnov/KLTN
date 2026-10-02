# Dàn ý báo cáo NetPolGuard và kế hoạch demo

Ngày rà soát: 02/10/2026. Mục tiêu: chuẩn bị dàn ý để đưa vào mẫu báo cáo KLTN và trình diễn phần của Tú đã có bằng chứng trong workspace. Đây là kế hoạch viết, không phải báo cáo kết quả thực nghiệm hoàn chỉnh.

## 1. Tài liệu đối chiếu

- Đề cương: `KLTN_DeCuong_23521696_23521782.docx`, mục 2–8 và kế hoạch thực hiện; bản văn bản `docs/DeCuong.txt`.
- Quy định: `HinhThucTrinhBayKLTN.docx`, các phần Cấu trúc, Bố cục và Hình thức trình bày.
- Mẫu: `phuluc3_maubaocao.docx`.
- Báo cáo hiện tại: `D:/OneDrive/Tài liệu/NT505 - Báo cáo Khóa luận tốt nghiệp.docx`, được truy cập qua shortcut trong workspace. Rà soát nội dung và cấu trúc Word; chưa kiểm tra bố cục từng trang qua bản render.
- Minh chứng thực hiện: `literature/related-work-matrix.md`, `research-design/research-design.md`, `docs/tam-v1alpha1.md`, `docs/oam-v1alpha1.md`, mã nguồn và kiểm thử hiện có.

## 2. Nhận xét mục lục hiện tại

Khung tổng quan → lý thuyết → thiết kế → thực nghiệm → kết luận phù hợp về hướng tiếp cận, nhưng chưa đủ chi tiết để xác định nội dung cần viết. Nên thống nhất thành 6 chương như phần mô tả bố cục đã dự kiến, tách hiện thực khỏi thiết kế và kết quả.

| Vị trí hiện tại | Vấn đề | Sửa đề xuất |
|---|---|---|
| Tóm tắt bài báo cáo | Chỉ giới thiệu 6 chương; không tóm tắt bài toán, phương pháp, kết quả | Đổi thành TÓM TẮT KHÓA LUẬN; chuyển mô tả chương xuống mục 1.6 |
| Mục lục và thân bài | Chỉ có 5 chương, trong khi mô tả bố cục có 6 | Thêm chương 4 Hiện thực hệ thống; chuyển thực nghiệm thành chương 5, kết luận thành chương 6 |
| Chương 1 | Thiếu mục tiêu và câu hỏi nghiên cứu rõ ràng | Thêm mục tiêu, RQ1–RQ3, đóng góp dự kiến và cấu trúc báo cáo |
| 1.2 Các nghiên cứu liên quan | Chưa có nội dung; dễ lẫn tổng quan đề tài với khảo sát chuyên sâu | Chuyển khảo sát sang chương 2; chương 1 chỉ tóm tắt động cơ và vấn đề cần giải quyết |
| Chương 2 | Mới có tên chương | Đổi thành Cơ sở lý thuyết và nghiên cứu liên quan, chia nền tảng và khảo sát thành hai nhóm rõ ràng |
| Chương 3 | Mới có tên chương và mục rỗng | Bổ sung TAM/OAM, điều kiện đo, quy tắc phân loại, hai chiến lược và thiết kế kiểm chứng bản vá |
| Chương thực nghiệm | Chưa thể hiện cách trả lời RQ | Tách thiết lập, ground truth, chỉ số, RQ1, RQ2, RQ3 và đe dọa tính hợp lệ |
| Các mục dấu chấm, 1.1.1.1, hình/bảng ví dụ | Nội dung mẫu còn sót; làm mục lục có mục vô nghĩa | Xóa mục rỗng và placeholder; giữ tối đa 3 cấp đánh số theo quy định |
| Danh mục hình/bảng | Có thông báo No table of figures entries found | Chỉ cập nhật sau khi có caption thực tế; không để thông báo lỗi trong bản nộp |
| Lời cảm ơn | Nội dung đang dùng style Title | Giữ Title cho tiêu đề, dùng style thân bài cho đoạn cảm ơn |

Mẫu Phụ lục 3 minh họa cả cấp 4, nhưng văn bản quy định yêu cầu mục/tiểu mục theo hai hoặc ba chữ số. Đề xuất chỉ dùng đến 1.1.1 để tránh mâu thuẫn. Số chương trong mẫu là minh họa, không bắt buộc báo cáo chỉ có ba chương.

## 3. Dàn ý đưa vào báo cáo

### Phần đầu

Giữ thứ tự mẫu: bìa chính → bìa phụ → thông tin hội đồng → lời cảm ơn → mục lục → danh mục hình → danh mục bảng → danh mục từ viết tắt → tóm tắt khóa luận.

Tóm tắt dài 1–2 trang theo quy định. Bản tiến độ chỉ ghi kết quả thực sự có: khảo sát, thiết kế nghiên cứu, nguyên mẫu kiểm tra và so sánh offline. Bản cuối cập nhật số liệu sau thực nghiệm. Không thay tóm tắt bằng danh sách chương.

### Chương 1 Tổng quan đề tài

- **1.1 Lý do chọn đề tài:** rủi ro thay đổi policy/nhãn/cổng làm kết nối sai ý định; một ví dụ minh họa thừa quyền hoặc thiếu quyền, không gán số liệu chưa kiểm chứng.
- **1.2 Mục tiêu và câu hỏi nghiên cứu:** mục tiêu tổng quát, mục tiêu cụ thể; RQ1 độ chính xác, RQ2 chi phí và bỏ sót của chọn lọc probe, RQ3 chất lượng bản vá được kiểm chứng. Nêu RQ1/RQ2 là trọng tâm.
- **1.3 Đối tượng và phạm vi nghiên cứu:** L3/L4, Kubernetes NetworkPolicy, Cilium, ba ứng dụng; giới hạn TAM, giới hạn môi trường và quy mô thí nghiệm dự kiến.
- **1.4 Phương pháp nghiên cứu:** khảo sát → thiết kế → hiện thực → bộ chuẩn đột biến → thực nghiệm đối chứng → phân tích.
- **1.5 Kết quả và đóng góp dự kiến:** nguyên mẫu, quy trình/dữ liệu đánh giá, đánh đổi heuristic và cơ chế kiểm chứng bản vá. Bản cuối thay bằng đóng góp đã có bằng chứng.
- **1.6 Cấu trúc báo cáo:** giới thiệu vai trò sáu chương.

Nguồn soạn: đề cương mục 1–8 và `research-design/research-design.md` mục 2–4. Có thể viết ngay.

### Chương 2 Cơ sở lý thuyết và nghiên cứu liên quan

- **2.1 Kubernetes và mô hình kết nối:** Pod, workload, namespace, label/selector, Service/EndpointSlice; chỉ trình bày phần cần cho bài toán.
- **2.2 NetworkPolicy và Cilium:** ingress/egress, isolation/default-deny, tập hợp quyền cho phép, podSelector/namespaceSelector, cổng/giao thức, giới hạn đo L3/L4. Dẫn đặc tả khi viết chi tiết.
- **2.3 Kiểm thử hồi quy theo ý định:** oracle, đo runtime, mutation, ground truth độc lập và phân biệt kết nối với lỗi ứng dụng.
- **2.4 Các nghiên cứu và công cụ liên quan:** kiểm chứng tĩnh; thăm dò runtime; sinh chính sách theo ý định; lỗi cấu hình/bộ chuẩn; hỗ trợ sửa cấu hình. Phân biệt paper và công cụ.
- **2.5 So sánh và vấn đề nghiên cứu còn mở:** bảng vấn đề, đầu vào, phương pháp, oracle, runtime, CI, đánh giá, giới hạn; dẫn từng nhận định quan trọng về paper tới trang/mục đã có trong ma trận.

Nguồn soạn: `literature/related-work-matrix.md` và PDF tương ứng. Không chép nhận định “chưa có hướng tập trung…” từ đề cương thành tuyên bố tuyệt đối; dùng phát biểu có giới hạn corpus ở thiết kế nghiên cứu. Không coi TAM, active probing, CI hay giảm probe tự thân là mới.

### Chương 3 Phương pháp đề xuất và thiết kế NetPolGuard

- **3.1 Phát biểu bài toán và yêu cầu:** đầu vào, đầu ra, ranh giới hệ thống; TAM là kỳ vọng, OAM là quan sát.
- **3.2 Kiến trúc tổng thể:** sơ đồ thành phần và sơ đồ tuần tự TAM → validate → deploy/readiness → probe → OAM → diff → report; đánh dấu rõ các nhánh hỗ trợ.
- **3.3 Mô hình TAM và OAM:** định danh workload/quan hệ, namespace, cổng/giao thức, expected, metadata, plan, attempts và truy vết TAM bằng hash.
- **3.4 Thiết kế phép đo runtime:** Pod thăm dò chuyên dụng, danh tính nguồn, endpoint/node, readiness/listener/control/policy settle, timeout/retry; kiểm tra nhiễu do probe.
- **3.5 Chuẩn hóa và phân loại sai lệch:** bảng allow/deny, match/over/under; indeterminate, inconclusive, untested; quy tắc tổng hợp và mã thoát.
- **3.6 Hai chiến lược thăm dò:** full-matrix; Change Analyzer, đồ thị phụ thuộc, Probe Planner, fallback; giải thích heuristic có thể bỏ sót.
- **3.7 Thiết kế tích hợp CI/CD:** phạm vi kiểm thử PR, cụm tạm, artifact, điều kiện pass/fail và dọn tài nguyên.
- **3.8 Thiết kế hỗ trợ khắc phục:** đầu vào/đầu ra AI và rule-based; sandbox; sửa sai lệch mục tiêu, không thêm sai lệch trong TAM; người dùng duyệt.

Nguồn soạn: `research-design/research-design.md`, hợp đồng TAM/OAM. Có thể trình bày thiết kế ngay, nhưng 3.4 và 3.6–3.8 không được mô tả là đã hiện thực đầy đủ.

### Chương 4 Hiện thực hệ thống

- **4.1 Công nghệ và tổ chức mã nguồn:** Python, thư viện/schema, cấu trúc package và giao diện giữa các mô-đun.
- **4.2 Hiện thực TAM và kiểm tra đầu vào:** YAML/JSON, cấu trúc, tham chiếu, trùng/mâu thuẫn; ví dụ hợp lệ và lỗi.
- **4.3 Hiện thực OAM và bộ so sánh:** kiểm tra hash/plan/attempts, chuẩn hóa phép đo, phân loại, JSON/Markdown và exit code.
- **4.4 Hiện thực thăm dò và điều kiện sẵn sàng:** bổ sung từ mã và bằng chứng tích hợp được bàn giao; chưa có minh chứng trong workspace hiện tại.
- **4.5 Hiện thực phân tích thay đổi và lập kế hoạch:** bổ sung khi hoàn thành các job tương ứng.
- **4.6 Hiện thực bộ điều phối và CI/CD:** phân biệt CLI offline hiện có với CLI điều phối toàn quy trình dự kiến.
- **4.7 Hiện thực hỗ trợ khắc phục và sandbox:** bổ sung sau khi có mô-đun.
- **4.8 Kiểm thử chức năng và khả năng tái lập:** danh sách nhóm test, kết quả kiểm thử, môi trường/cách chạy, hạn chế hiện tại.

Viết ngay 4.1–4.3 và phần đã kiểm chứng của 4.8. Các mục còn lại giữ trong dàn ý để hoàn thiện; ghi trạng thái trong bản tiến độ, không bịa nội dung. Không triển khai phần việc của Việt chỉ để lấp báo cáo.

### Chương 5 Thực nghiệm đánh giá và bàn luận

- **5.1 Mục tiêu và thiết kế thực nghiệm:** ánh xạ RQ → thí nghiệm → đối chứng → chỉ số.
- **5.2 Môi trường và ứng dụng:** NC Cloud, topology, version, tài nguyên; TeaStore/Online Boutique/Train Ticket; số Pod ứng dụng tách Pod hệ thống/probe. Cấu hình đề cương là dự kiến tới khi được triển khai và ghi nhận.
- **5.3 TAM nền và bộ chuẩn đột biến:** quy trình chấp nhận baseline; nguồn/rationale mutation; nhãn độc lập, đối chứng không đổi, case lỗi/không kết luận được.
- **5.4 Quy trình đo và chỉ số:** số lần lặp, kiểm soát nhiễu, lưu raw, precision/recall/F1/FPR, chi phí probe/thời gian, chất lượng bản vá; mẫu số và trường hợp N/A.
- **5.5 Kết quả RQ1:** confusion matrix, kết quả theo ứng dụng/nhóm lỗi và phân tích sai.
- **5.6 Kết quả RQ2:** full-matrix/change-aware cùng case, số probe/thời gian, recall bị mất, fallback và ảnh hưởng quy mô.
- **5.7 Kết quả RQ3:** AI so với rule-based, các tầng xác minh, latency và giới hạn CPU.
- **5.8 Bàn luận và đe dọa tính hợp lệ:** TAM thiếu, ground truth vòng tròn, danh tính probe, timeout, giới hạn CNI/app/scale, thiên lệch mutation và mô hình.

Hiện viết được kế hoạch 5.1–5.4. Chưa điền bảng kết quả 5.5–5.7. 35 unit test đạt không phải precision/recall hay bằng chứng vận hành trên Kubernetes.

### Chương 6 Kết luận và hướng phát triển

- **6.1 Kết quả đạt được:** đối chiếu mục tiêu và bằng chứng, trả lời RQ sau thực nghiệm.
- **6.2 Hạn chế:** phạm vi thực tế đã hỗ trợ và kết quả chưa đạt.
- **6.3 Hướng phát triển:** mở rộng có căn cứ; không hứa tất cả CNI/cloud hoặc mọi dạng chính sách.

Sau chương 6: Tài liệu tham khảo; Phụ lục A hợp đồng TAM/OAM và ví dụ; B lệnh cài/chạy/demo; C danh mục mutation và cấu hình tái lập; D kết quả chi tiết khi có.

## 4. Những hình và bảng cần chuẩn bị trước

1. Bảng so sánh nghiên cứu liên quan có nguồn trang/mục.
2. Sơ đồ thành phần NetPolGuard và sơ đồ tuần tự phép đo.
3. Bảng hợp đồng TAM/OAM và một cặp dữ liệu minh họa.
4. Bảng phân loại kết quả và bảng mã thoát 0/1/2/3.
5. Sơ đồ cụm cố định và môi trường CI tạm, ghi là thiết kế khi chưa dựng.
6. Bảng RQ–thí nghiệm–đối chứng–chỉ số.
7. Bảng trạng thái các mô-đun, dẫn file kiểm chứng; không lấy trạng thái task thay cho kết quả chạy.

## 5. Nội dung demo có thể trình bày ngay

Phạm vi đã kiểm tra ngày 02/10/2026: mã trong workspace có TAM/OAM validator, comparator và CLI offline; chạy 35 test đều đạt. Chưa thấy probe engine, Change Analyzer, Planner, CI workflow hay kết quả benchmark runtime trong cây mã đã kiểm tra. Không suy ra các phần này chưa tồn tại ở nơi khác.

Kịch bản 8–10 phút:

| Thời lượng | Nội dung | Bằng chứng và thông điệp |
|---|---|---|
| 1 phút | Bài toán và RQ | TAM là ý định, OAM là quan sát; xác định đúng thừa/thiếu quyền |
| 1 phút | Khảo sát và thiết kế | Mở related-work matrix và research-design; giải thích phạm vi, không tuyên bố novelty tuyệt đối |
| 1 phút | TAM | Mở minimal.yaml: frontend → database cho phép TCP/5432, chiều database → frontend TCP/8080 bị cấm |
| 1 phút | Validate TAM/OAM | Chạy validator; giải thích cấu trúc, tham chiếu và hash |
| 2 phút | Phân loại | Dữ liệu mẫu match; dữ liệu demo đổi outcome để có cả under/over; exit 0 và 1 |
| 1 phút | Không đủ bằng chứng và input sai | Thiếu attempt → exit 3; hash khác TAM → exit 2; không biến lỗi dữ liệu thành lỗi policy |
| 1 phút | Kiểm thử và giới hạn | 35 test đạt; đây là demo logic offline trên dữ liệu tổng hợp, chưa đo kết nối cụm |
| 1–2 phút | Tiếp theo | Tích hợp producer, triển khai Analyzer/Planner và testbed theo kế hoạch; nêu rõ phần Tú phụ trách |

Chạy từ `D:\STUDY\KLTN`:

```powershell
.\.venv\Scripts\python.exe -m netpolguard validate-tam examples/tam/minimal.yaml
.\.venv\Scripts\python.exe -m netpolguard validate-oam --tam examples/tam/minimal.yaml --oam examples/oam/match.json
.\.venv\Scripts\python.exe -m netpolguard diff --tam examples/tam/minimal.yaml --oam examples/oam/match.json --format markdown
$LASTEXITCODE
.\.venv\Scripts\python.exe docs/demo-offline.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

`demo-offline.py` chỉ tạo bản sao trong bộ nhớ từ dữ liệu ví dụ và gọi CLI hiện có qua file tạm; không sửa dữ liệu gốc, không triển khai Kubernetes, không tạo kết quả thực nghiệm. Script kiểm tra đủ bốn trạng thái và in mã thoát do CLI trả về.

Câu giới thiệu demo: “Hiện tại chúng em đã hoàn thành khảo sát, thiết kế nghiên cứu và phần kiểm tra dữ liệu, phân loại TAM/OAM. Demo này sử dụng dữ liệu tổng hợp để minh họa logic và xử lý trường hợp không đủ bằng chứng. Việc thu OAM từ Kubernetes và đánh giá thực nghiệm sẽ được trình bày khi có kết quả tích hợp.”

## 6. Quy định trình bày cần áp dụng

- Nội dung bản cuối: tối thiểu 50 trang A4, không nên quá 100 trang, không tính phần bìa/lời cảm ơn/mục lục/tài liệu tham khảo… Không ép bản dàn ý tiến độ đủ số trang này.
- Times New Roman 13 pt; giãn dòng 1,5; lề trên 3 cm, dưới 3,5 cm, trái 3,5 cm, phải 2 cm. Chương đậm 14 pt; mục và tiểu mục đậm 13 pt.
- Không hiện số trang ở thông tin hội đồng, lời cảm ơn, mục lục và các danh mục; bắt đầu số Ả-rập từ Tóm tắt khóa luận, giữa cuối trang.
- Caption hình/bảng theo chương và thứ tự, kèm nguồn khi sử dụng hình/bảng từ tài liệu khác. Từ viết tắt xếp alphabet.
- Dùng Heading 1/2/3 và danh sách đa cấp; không gõ số chương/mục bằng tay rồi cập nhật riêng dòng mục lục. Cập nhật toàn bộ mục lục và danh mục trước khi nộp.
- Quy định ghi IEEE nhưng đồng thời yêu cầu tách tiếng Việt/Anh và sắp alphabet. Cần xác nhận với GVHD cách sắp danh mục; chưa tự kết luận quy tắc nào thay thế quy tắc nào.
- Hai section đầu của báo cáo hiện tại có lề khác phần thân; bốn section sau có số đo phù hợp lề quy định. Cần kiểm tra riêng bìa theo mẫu khi hoàn thiện hình thức; việc đọc cấu trúc chưa chứng nhận bố cục từng trang.

## 7. Thứ tự hoàn thành gấp

1. Thống nhất 6 chương; sửa tên tóm tắt, bỏ placeholder và cập nhật Heading/mục lục.
2. Đưa dàn ý chương 1–6 vào bản Word theo mẫu; mỗi mục ghi rõ câu hỏi cần trả lời, hình/bảng cần có và nguồn.
3. Viết trước chương 1, phần khảo sát chương 2, thiết kế TAM/OAM ở chương 3 và hiện thực 4.1–4.3/4.8.
4. Giữ chương 5 ở mức thiết kế thí nghiệm; để trống có chú thích các kết quả chưa có trong bản tiến độ.
5. Tập demo offline theo kịch bản; chuẩn bị output dự phòng từ lần chạy thật và giải thích rõ dữ liệu tổng hợp.
6. Nếu cần demo runtime của cả nhóm, nhận mã/lệnh chạy/log từ phần probe và kiểm tra tích hợp trước khi đưa vào lời trình bày. Không gán kết quả đó cho phần đã xác minh của Tú.
