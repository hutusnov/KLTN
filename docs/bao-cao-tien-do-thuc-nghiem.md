# Báo cáo tiến độ thực nghiệm NetPolGuard

**Kết quả tổng hợp mới nhất:** [sáu cặp TeaStore](sprint-6/tong-hop-sau-cap-teastore.md) đã xử lý xong, cả sáu cặp được chấp nhận, loại lượt làm nóng. Trung vị thời gian full-matrix/change-aware: 97,371/96,190 giây; trung vị mức giảm trong từng cặp: 0,648%; cả hai vẫn dùng 21 probe. Chưa có bằng chứng tăng tốc đáng kể.

Trạng thái mới nhất: đã hậu kiểm riêng **6/6 cặp đo** theo môi trường khóa phiên bản; xem [kết quả cặp 6](sprint-6/ket-qua-cap-6-moi-truong-khoa.md). Cặp 6 đã xuất bằng chứng, mã băm khớp; kiểm kê độc lập xác nhận máy và ổ đã thu hồi (`results/teastore-locked-pair-6-48097466022/cleanup-independent.json`). Bộ tổng hợp đã kiểm tra dữ liệu thô và chấp nhận cả sáu cặp.

Khắc phục TeaStore: [lượt đầu](sprint-6/khac-phuc-teastore-luot-dau.md) đo đúng nền và lỗi nhưng hết thời hạn trước khi xác minh bản vá. [Lượt hai](sprint-6/khac-phuc-teastore-luot-hai.md) hết thời hạn dựng cụm khi tải gói Ubuntu, chưa chạy ứng dụng. Máy và ổ của cả hai lượt đã thu hồi; hai lượt này chưa xác minh được bản vá.

[Lượt ba](sprint-6/khac-phuc-teastore-luot-ba.md) đã xác minh bản vá quy tắc cho ca thiếu quyền TeaStore: trước sửa 20 khớp/1 thiếu quyền, sau sửa 21 khớp; không có sai lệch mới trong TAM. Đã xuất bằng chứng và có biên nhận EC2 terminated; kiểm kê EC2/EBS độc lập xác nhận không còn máy và ổ của lượt này. Đây là một ca phát triển, chưa hoàn tất đánh giá RQ3.

Tra cứu thao tác thực tế: [nhật ký lệnh và script](nhat-ky-lenh-thuc-nghiem.md), gồm tham số các lượt chạy, hậu kiểm, tải bằng chứng và thu hồi lab.

Bảng đối chiếu ở mốc bốn cặp: [tổng hợp tạm bốn cặp TeaStore](sprint-6/tong-hop-tam-bon-cap-teastore.md). Đây là mốc lịch sử, chưa chứa cặp 5 và 6 đã hoàn tất sau đó; không dùng bảng này làm thống kê toàn bộ sáu cặp.

Bản tạm cập nhật ngày 10/12/2026. Đây là đầu mối để đọc và trình bày tiến độ; các báo cáo chi tiết và dữ liệu gốc được dẫn ở cuối từng phần. Chỉ ghi hoàn tất khi có kết quả đã kiểm tra. Lượt đang chạy không được tính là kết quả đạt.

## 1. Đã làm đến đâu?

NetPolGuard đã chạy thăm dò kết nối thật trên Kubernetes/Cilium trong lab AWS, tạo kết quả quan sát và so sánh với yêu cầu kết nối. Đã xác minh khắc phục theo quy tắc trên ca nhiều cổng; hồ sơ mô hình cục bộ cũng có hai ca phát triển đã được xác minh runtime. Với TeaStore, đã hậu kiểm sáu cặp đo theo môi trường khóa phiên bản, ngoài một cặp làm nóng không tính vào thống kê. Hai cặp chẩn đoán cũ khác môi trường được lưu riêng. Ca khắc phục thiếu quyền TeaStore đã được xác minh ở lượt ba, sau hai lượt có lỗi thời hạn ở các giai đoạn khác nhau. Ca thừa quyền TeaStore chưa chạy.

Đã hoàn tất phép đo có lặp cho một ca TeaStore; chưa hoàn thành đánh giá trên nhiều ca/quy mô hoặc đánh giá độ chính xác với nhãn được duyệt độc lập. Chưa đủ bằng chứng kết luận change-aware nhanh hơn đáng kể, mô hình tốt hơn quy tắc, hoặc hiệu quả chi phí trong doanh nghiệp.

| Phần việc | Trạng thái có bằng chứng | Giới hạn |
|---|---|---|
| Luồng TAM → thăm dò → OAM → phân loại | Đã chạy trong lab thực | Không phải thử nghiệm trên hệ thống sản xuất |
| Khắc phục theo quy tắc, bảo toàn quyền ở cổng khác | Đã xác minh ca TCP/8080 và TCP/9090 | Một ca phát triển, không phải tỷ lệ thành công tổng quát |
| Mô hình cục bộ đề xuất bản vá | Có hai ca phát triển đã qua xác minh runtime | Không phải tập kiểm tra độc lập; chưa huấn luyện mô hình riêng |
| Nền TeaStore | Hiệu chuẩn 21/21 quan hệ khớp; các cặp đo có baseline trước/sau | TAM là tập kết nối khai báo, không bao phủ toàn bộ nghiệp vụ |
| So sánh full-matrix/change-aware | Sáu cặp mới đã hậu kiểm riêng; mỗi chiến lược đều dùng 21 probe | Chưa giảm số probe; trung vị mức giảm thời gian theo cặp là 0,648%. Hai cặp cũ khác môi trường không tính chung |
| Môi trường mới | Snapshot Ubuntu + khóa Python; 14 bản ghi của làm nóng và cặp 1–6 khớp | Chưa chứng minh toàn bộ máy chủ tương đương |
| Kiểm thử phần mềm | 273 kiểm thử cục bộ đạt; mã đã đẩy tại `1760e910` | Không đồng nghĩa 273 ca thực nghiệm trên cụm; đầu ra `results/local-tests-remediation-budgets-20261210-01.txt` |

## 2. Thử trên nền nào, cấu hình bao nhiêu?

### Hạ tầng lab

Thông số chi tiết và nguồn đối chiếu: [phụ lục cấu hình đầy đủ TeaStore](thong-so-day-du-teastore.md), gồm topology, phiên bản, từng Deployment/Service, replica, cổng, tài nguyên, readiness, ảnh container, cấu hình thăm dò và lịch đo.

Các lượt TeaStore dùng EC2 tạm loại `m7i-flex.large`, 2 vCPU, RAM danh nghĩa 8 GiB, ổ gốc gp3 30 GiB. Trên máy chạy kind với **một nút control-plane**, Kubernetes **v1.33.0**, Cilium **1.18.3**. Đây là lab nhỏ trên AWS thay thế tạm NC Cloud, chưa phải cụm đánh giá 1 control-plane + 3 worker trong đề cương.

Máy chỉ bật cho lượt đo, xuất bằng chứng trước khi thu hồi. Các lượt đã báo cáo hoàn tất có biên nhận thu hồi; riêng lượt đang chạy chưa được tính là đã dọn.

### Ứng dụng và cổng

**TeaStore: 10 Deployment, mỗi Deployment 1 replica = 10 Pod nền** (7 ứng dụng + 3 đối chứng). Bằng chứng cửa sổ mutant của lượt làm nóng xác nhận **7 Pod thăm dò**; tổng khi cùng tồn tại là **17 Pod trong namespace**, chưa cộng Pod hệ thống. Cụm có **1 control-plane, 0 worker riêng**; control-plane cũng chạy ứng dụng. Quan sát 3 Pod thăm dò trong lúc lượt mới đang tạo/xóa Pod không phải tổng số Pod của toàn cửa sổ đo.

**Ca khắc phục hai cổng: 5 Deployment, 6 Pod nền** (frontend/control/outsider mỗi loại 1, API 2, sentinel 1), thêm 3 Pod thăm dò, tổng 9 Pod trong namespace khi cùng tồn tại, chưa gồm Pod hệ thống. Không trộn quy mô ca này với TeaStore.

| Bộ thử | Thành phần và bản sao | Cổng/phạm vi |
|---|---|---|
| Ca khắc phục hai cổng | frontend, control, outsider: mỗi thành phần 1 bản sao; API: 2; sentinel: 1 | API TCP/8080, TCP/9090; 6 quan hệ TAM |
| TeaStore 1.4.2, ảnh kèm digest | 7 Deployment ứng dụng, mỗi thành phần 1 bản sao; thêm witness, outsider, sentinel, mỗi thành phần 1 | DB TCP/3306; registry, persistence, auth, image, recommender, webui TCP/8080; 21 quan hệ TAM |
| Đối chứng TeaStore | Sentinel cho phép kiểm tra đường được phép và đường bị chặn | TCP/8090 và TCP/8091, tách khỏi 21 quan hệ ứng dụng |

Số Pod trên chưa cộng Pod hệ thống và Pod thăm dò tạm thời. Số bản sao là cấu hình thử nghiệm của nhóm, không phải quy mô mặc định hoặc sản xuất của ứng dụng gốc. Chi tiết từng thành phần: [cấu hình nền](cau-hinh-nen-thu-nghiem.md).

## 3. Dựa vào đâu để nói đúng hoặc sai?

**TAM là yêu cầu mong đợi:** mỗi quan hệ khai báo nguồn, đích, cổng, giao thức và cho phép/từ chối. NetPolGuard đo kết nối thực để tạo OAM. Kỳ vọng từ chối mà kết nối được là thừa quyền; kỳ vọng cho phép mà bị chặn là thiếu quyền. Chỉ phân loại khi đủ bằng chứng; lỗi hạ tầng hoặc thiếu quan sát không được coi là khớp.

**Baseline là cấu hình nền dùng làm mốc:** triển khai ứng dụng, áp dụng chính sách nền, đo toàn TAM. Trong phép đo ghép cặp, mỗi lượt chiến lược đo ba baseline đầu, kiểm tra trước gây lỗi, đo cấu hình lỗi, rồi khôi phục và kiểm tra lại. Vì vậy một cặp có hai lượt chiến lược, mỗi lượt sáu cửa sổ đo. Lượt hiệu chuẩn riêng chỉ có một baseline, không tự thay thế quy trình này.

**Ground truth là nhãn lỗi dự kiến được khai báo trước phép đo:** ca TeaStore hiện dùng `peer-mismatch` (M08), đổi bộ chọn nguồn của chính sách ingress tới auth từ nhãn ứng dụng hợp lệ sang `nonexistent`. Nhãn dự kiến là thiếu quyền ở `r010`: webui → auth, TCP/8080; 20 quan hệ còn lại khớp. Nhãn nằm trong `benchmarks/applications/teastore/generated/cases.json`, không lấy đầu ra full-matrix để tạo nhãn cho change-aware. Tuy nhiên trạng thái duyệt độc lập vẫn `pending`, nên chưa dùng để công bố precision/recall/F1 chính thức.

Chính sách nền TeaStore cho phép nội bộ rộng trên các cổng khai báo; không khẳng định đó là chính sách nghiệp vụ tối thiểu quyền. Đã thêm readiness TCP và điều chỉnh heap Java, Service webui thành ClusterIP; chưa chứng minh đầy đủ giao dịch nghiệp vụ chỉ từ readiness TCP.

## 4. Thông số phép đo TeaStore

| Thông số | Giá trị |
|---|---|
| Timeout kết nối | 1 giây |
| Lần thử mỗi cặp đầu cuối | 1 |
| Khoảng giữa lần thử | 0,2 giây |
| Chờ sẵn sàng tối đa | 600 giây |
| Baseline đầu mỗi lượt | 3 lần, luôn full-matrix |
| Seed điều phối | 20261130 |
| Giới hạn CPU Pod thăm dò | 1000m; đây là giới hạn, không phải CPU tiêu thụ |
| Môi trường mới | Snapshot Ubuntu `20261203T000000Z`; Python 3.12.3 bản dựng 25/11/2026; PyYAML 6.0.3; jsonschema 4.25.1 |

Lưu cấu hình, hash đầu vào/mã nguồn, kết quả từng lần thử và biên nhận thu hồi. CPU/RAM đo riêng tiến trình điều phối; chưa gồm kubectl, Pod ứng dụng/thăm dò hoặc toàn cụm.

## 5. Kết quả đã kiểm tra

| Phần hoàn tất | Kết quả | Có thể kết luận gì? |
|---|---|---|
| Khắc phục hai cổng | Baseline khớp; lỗi mở quyền outsider ở 8080; bản vá quy tắc được API chấp nhận, sửa lỗi, không thêm sai lệch; 9090 giữ quyền hợp lệ | Luồng sửa và kiểm chứng hoạt động trên ca này |
| Hiệu chuẩn TeaStore | 21/21 quan hệ khớp; 109,156 giây cho cửa sổ baseline | Triển khai và đo được ứng dụng TeaStore trong lab |
| Cặp chẩn đoán cũ 1 | Full/change: 99,795 / 98,768 giây; mỗi bên 21 probe | Không giảm probe; một cặp không chứng minh tăng tốc |
| Cặp chẩn đoán cũ 2 | Full/change: 98,822 / 97,870 giây; mỗi bên 21 probe | Cùng giới hạn; không trộn với môi trường mới |
| Làm nóng môi trường mới | Full/change: 96,816 / 95,953 giây; mỗi bên 21 probe; môi trường khớp khóa | Đã kiểm chứng cách dựng và chạy với điều kiện mới; loại khỏi thống kê chính thức |

Thời gian trong bảng là cửa sổ đo, **không phải tổng thời gian thuê máy**, thời gian tạo bản vá hay CPU time. Không dùng các con số này để suy phí AWS.

Lượt làm nóng mới ghi RSS tiến trình điều phối khoảng 33,1–33,4 MiB ở các thời điểm đầu/cuối; CPU user/system lần lượt 0,46/0,11 giây (full) và 0,50/0,09 giây (change). Đây không phải RAM đỉnh hoặc tài nguyên toàn hệ thống.

Nguồn: [ca hai cổng](ket-qua-hai-cong-45544745976.md), [hiệu chuẩn](sprint-6/ket-qua-hieu-chuan-teastore.md), [cặp cũ 1](sprint-6/phuc-hoi-cap-1-teastore.md), [cặp cũ 2](sprint-6/ket-qua-cap-2-teastore.md), [làm nóng mới](sprint-6/ket-qua-lam-nong-moi-truong-khoa.md). Hồ sơ khắc phục cục bộ: [thiết kế và chi phí](khac-phuc-cuc-bo-va-chi-phi.md).

## 6. Đang làm và còn thiếu

Đối chiếu trực tiếp Chương 1 của báo cáo Word NT505 đang mở (mục 1.1–1.6) và đề cương ngày 10/12/2026: trọng tâm là đánh giá phát hiện hồi quy và đánh đổi của thăm dò nhận biết thay đổi. Hạ tầng, quản lý chi phí và công cụ thu bằng chứng chỉ phục vụ các phép đo; không coi là hướng nghiên cứu hoặc đóng góp độc lập.

Ưu tiên sau khi kết thúc/thu hồi lượt khắc phục đang chạy:

1. RQ1: hoàn thiện bộ đột biến và rà soát nhãn độc lập; đánh giá theo nhóm lỗi trên các ứng dụng trong phạm vi đã nêu.
2. RQ2: sáu cặp TeaStore đã hoàn tất nhưng vẫn 21 probe mỗi chiến lược. Cần các ca thay đổi/quy mô theo thiết kế để đánh giá khả năng chọn phạm vi và sai lệch bị bỏ sót; không lặp thêm cùng một ca chỉ để tăng số lượt.
3. RQ3: kiểm chứng và đối chiếu bản vá mô hình cục bộ với bản vá theo quy tắc trên cùng ca/điều kiện. Quy tắc là phương pháp tham chiếu, không thay thế toàn bộ đánh giá AI. Không mặc định cần huấn luyện mô hình mới, RAG hoặc tác nhân tự vận hành.
4. Phạm vi ứng dụng vẫn gồm TeaStore, Online Boutique, Train Ticket. Lab AWS một nút chỉ là môi trường thử chức năng/sơ bộ; không tự thay thế đánh giá nhiều nút/quy mô đã ghi trong Chương 1. Thay đổi thiết kế đánh giá chính cần giải trình và thống nhất với giảng viên.

Chương 1 nêu TCP/L3–L4 và Cilium là trọng tâm, UDP khi có phản hồi/đối chứng phù hợp; không mở rộng sang L7, quét toàn mạng, dữ liệu sản xuất hoặc tự động áp dụng bản vá. Chi phí tiền và bài toán vận hành doanh nghiệp không phải câu hỏi nghiên cứu mới. Chưa sửa nội dung hoặc định dạng Word trong đợt rà soát này.

### Các cập nhật lịch sử trước khi đủ sáu cặp

Cập nhật 07/12/2026: đã hậu kiểm [cặp 3](sprint-6/ket-qua-cap-3-moi-truong-khoa.md), nâng lên **3/6 cặp đo mới**. Full/change 102,865/102,590 giây, cùng 21 probe và 1 thiếu quyền. Tám bản ghi môi trường Python/thư viện của làm nóng và ba cặp khớp; chưa kết luận tăng tốc. Dữ liệu đã tải và kiểm tra hash; workflow xác nhận cleanup, quyền nhánh tạm đã gỡ. Các số lượng “còn thiếu” trong cập nhật trước dưới đây là trạng thái lịch sử.

Đã hậu kiểm thêm [cặp 2 môi trường khóa](sprint-6/ket-qua-cap-2-moi-truong-khoa.md): full/change 99,599/99,805 giây, 21 probe mỗi bên, cùng phát hiện 1 thiếu quyền. Change-aware chậm hơn 0,207% ở cặp này; chưa có bằng chứng tăng tốc. Tổng hiện có **2/6 cặp đo mới**, còn 4 cặp. Gói dữ liệu và biên nhận cleanup đã tải, quyền triển khai nhánh tạm đã gỡ. Sáu bản ghi môi trường của làm nóng và cặp 1–2 khớp trong phạm vi Python/thư viện.

Cập nhật 06/12/2026: [lượt 47471042379](https://github.com/hutusnov/KLTN/actions/runs/47471042379) đã kết thúc thành công và qua hậu kiểm cặp 1. Hai chiến lược đều phát hiện 1 thiếu quyền, 20 quan hệ khớp, dùng 21 probe; thời gian full/change là 96,827/96,612 giây. Không giảm probe; chưa kết luận tăng tốc từ một cặp. Đã tải dữ liệu, đối chiếu hash và đọc biên nhận thu hồi EC2/EBS; đã gỡ quyền nhánh tạm. Xem [báo cáo cặp 1 mới](sprint-6/ket-qua-cap-1-moi-truong-khoa.md). Còn năm cặp đo trong kế hoạch mới; phiên AWS CLI hết hạn, chưa kiểm kê độc lập lại tài nguyên.

Quan sát trực tiếp lúc khoảng 10:14 ngày 05/12/2026 (UTC+7): ba báo cáo `pair-01/change-aware/raw/baseline-01..03/report.json` đều ghi 21/21 quan hệ khớp, không có quan hệ chưa kiểm tra hoặc chưa thể kết luận. Các cửa sổ nền này dùng full-matrix dù nằm trong lượt chiến lược change-aware. Đây là kết quả trung gian đọc trên máy lab; cần xuất gói, kiểm tra hash và hậu kiểm toàn cặp trước khi chấp nhận. Không dùng ba baseline này thay ba cặp so sánh chiến lược.

Sáu cặp đo đã hoàn tất và báo cáo độ biến thiên ở phần đầu tài liệu; các ghi chú thiếu cặp phía trên chỉ là lịch sử. Phần còn thiếu và thứ tự ưu tiên hiện tại nằm ở đầu mục 6.

## 7. Đoạn có thể dùng khi báo cáo miệng

“Nhóm đã hiện thực và chạy thử luồng kiểm thử hồi quy chính sách mạng trên Kubernetes/Cilium. Với TeaStore, sáu cặp đo cho thấy hai chiến lược đều phát hiện sai lệch trong ca đã chọn, nhưng chưa giảm số phép thăm dò. Kết quả hiện mới là thực nghiệm sơ bộ, chưa thay thế đánh giá độ chính xác trên bộ lỗi có nhãn độc lập và nhiều quy mô. Nhóm đang hoàn thiện phần xác minh bản vá, sau đó ưu tiên bổ sung bằng chứng cho RQ1/RQ2 và đối chiếu khắc phục bằng mô hình với phương pháp theo quy tắc.”

## Quy tắc cập nhật báo cáo

Sau mỗi phần hoàn tất, cập nhật một dòng trạng thái, bảng kết quả và liên kết bằng chứng ở đây; ghi rõ ứng dụng/cấu hình, oracle và nhãn dự kiến, thông số chạy, giới hạn kết luận và tình trạng thu hồi. Giữ báo cáo chi tiết riêng và không sửa dữ liệu gốc. Phân biệt hoàn tất triển khai, kiểm thử phần mềm, phép đo runtime và đánh giá nghiên cứu.
