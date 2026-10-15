# Rà soát tích hợp với phần Hữu Tú — 13/10/2026

> Hồ sơ lịch sử trước sửa. Ba vấn đề dưới đây đã được xử lý trong [bản tích hợp kiểm chứng ngày 14/10](ket-qua-tich-hop-20261014.md). Kết quả và giới hạn của lượt audit 13/10 được giữ nguyên để truy vết; script audit cũ không thay cho bộ kiểm chứng runtime hiện tại.

## Yêu cầu và căn cứ

Kiểm tra sự hợp lý và tương thích với phần 2.1/2.2 của Hữu Tú. Căn cứ là bản TAM/OAM trong thư mục KLTN-VIKKO-HUUTU trên Desktop và code validator/comparator hiện có trong KLTN; không xác nhận được có bản mới hơn bên ngoài các thư mục này hay không.

## Kiến thức cần phân biệt

Schema hợp lệ chứng minh producer xuất đúng cấu trúc. Comparator dùng đúng quy tắc chứng minh bước phân loại tương thích. Nhưng ý nghĩa các checks do producer thu thập vẫn cần kiểm tra riêng: boolean đúng kiểu không chứng minh bằng chứng đo đủ mạnh. Pass các ca demo không chứng minh mọi trường hợp tích hợp đều đúng.

## Nội dung kiểm tra

So sánh nguyên văn phần thân hai đặc tả, bỏ dòng cập nhật được thêm đầu file KLTN. Đọc runner, validator, comparator và hợp đồng checks. Đọc lại bốn run đã lưu qua validate_oam/compare. Tạo hai ca biên tổng hợp offline từ evidence cũ; không gọi Kubernetes, không thay đổi raw artifact cũ.

Script: [audit_s2_compatibility.py](../../scripts/audit_s2_compatibility.py). Kết quả: [audit.json](../../results/s2-compatibility-review-20261013/audit.json). Script dùng thư mục output mới và không ghi đè kết quả đã tồn tại.

## Kết quả đã khớp

- Phần thân tam-v1alpha1.md và oam-v1alpha1.md giống hoàn toàn bản ở KLTN-VIKKO-HUUTU.
- Giữ relation ID, SHA-256 TAM, namespace, port/protocol và raw transport; chỉ chọn relations khai báo.
- Dùng trực tiếp validator/comparator KLTN, không dùng comparator cũ để quyết định báo cáo chính.
- Bốn OAM runtime đã lưu đều hợp lệ; exit code và summary tái tính giống report đã lưu.
- Mixed/missing/refused và UDP timeout không thành deny; drift có ưu tiên hơn phần thiếu coverage theo comparator hiện tại.

## Các điểm chưa hợp lý

### 1. Ưu tiên cao: listenerVerified phụ thuộc expected=allow

`runner.py` chỉ nhận kết nối thành công thuộc relation kỳ vọng allow làm bằng chứng listener. Khi toàn bộ relations của target là deny, dù socket thực tế đều connected thì listenerVerified vẫn false. Bộ phân loại đúng hợp đồng sẽ trả inconclusive vì check không đạt; producer đã làm mất khả năng phát hiện mở thừa trong trường hợp này.

Tái hiện: dùng 18 mẫu connected của ca open, tạo TAM tổng hợp với cả 3 relation expected=deny. Kết quả: 3 inconclusive, 0 over-permission, coverage=0. Đây là thử nghiệm logic offline, không phải run cluster mới.

Hướng sửa: tách bằng chứng listener khỏi kỳ vọng nghiệp vụ; định nghĩa control độc lập và cách công nhận thành công transport thực tế. Không đổi comparator để bỏ qua checks một cách tùy tiện.

### 2. Ưu tiên cao: bằng chứng controlsHealthy còn yếu

Hiện chỉ thực hiện TCP loopback trong container probe, sau đó gộp theo source UID cho cả run. Bằng chứng không ghi timestamp và liên kết tới từng probe/attempt. Nó xác nhận socket local nhưng chưa xác nhận sức khỏe đường mạng nguồn–đích, và dùng cùng control TCP cả cho UDP.

Đặc tả readiness yêu cầu control nào, lúc nào, kết quả gì trong cửa sổ liên quan. Với cách hiện tại, chưa đủ căn cứ suy rộng rằng TCP timeout đủ checks là lỗi policy trong mọi tình huống. Hubble verdict trong các run lab là bằng chứng hỗ trợ cho các ca cụ thể, không tự sửa hạn chế producer tổng quát này.

Hướng sửa: định nghĩa rõ loại control, phạm vi chứng minh, timestamp và liên kết attempt; kiểm thử network/listener/control failure riêng.

### 3. Ưu tiên vừa: kết quả runtime khác diff khi cleanup thất bại

Runner gọi compare rồi tự đổi status/exitCode từ pass/0 thành inconclusive/3 nếu runtimeStatus không complete. OAM không lưu thay đổi đó, nên diff đọc lại vẫn trả pass/0.

Tái hiện bằng cách giả lập cleanup-failed trên evidence baseline: runner exit=3, offline diff exit=0. Không phải lỗi đã xảy ra trong bốn run thật; tất cả run thật đều cleanup thành công.

Hướng sửa: giữ nguyên báo cáo connectivity của mục 2.2, tách trạng thái lifecycle và exit code orchestration thành trường/hợp đồng riêng có tài liệu, thay vì sửa ngầm kết luận compare.

## Kết luận và phạm vi

Tương thích về định dạng và phân loại cho bốn ca đã chạy; chưa đạt mức tích hợp hoàn chỉnh về ngữ nghĩa bằng chứng và xử lý lỗi lifecycle. 90 tests và 63 mẫu trước đó vẫn là kết quả thật trong phạm vi các ca đã chạy, nhưng chưa bao phủ các vấn đề trên.

Lần rà soát này chỉ thêm script/báo cáo kiểm tra, chưa sửa runtime. Cần xử lý ba điểm này và thêm kiểm thử hồi quy trước khi ghi nghiệm thu tích hợp hoàn toàn. Change-aware và workload/controller ngoài Deployment chưa được runtime lab này xác nhận.

## Tài liệu đối chiếu

[TAM](../tam-v1alpha1.md), [OAM](../oam-v1alpha1.md), [hợp đồng readiness/checks](../Muc_2_4_Readiness_Policy_Hieu_Luc.md), [runner](../../src/netpolguard/runtime/runner.py), [comparator](../../src/netpolguard/diff/comparison.py).
