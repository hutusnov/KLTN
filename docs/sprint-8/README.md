# 8.3 · Kiểm chứng bản vá và giới hạn của phép thử một quan hệ

**Trạng thái ngày 18/12/2026 — đang thực hiện.** Đã đối chiếu dữ liệu phát triển và rà soát cấu hình E4. Chưa có bộ đánh giá độc lập được khóa. Mã NetPolGuard dùng để kiểm tra là [f70626f9](https://github.com/hutusnov/KLTN/commit/f70626f9).

## Bổ sung ngày 18/12/2026

[Thực nghiệm Kubernetes cục bộ](local-lab/README.md) xác minh đủ bốn lượt trên hai ca phát triển. Sau sửa, cả bốn lượt khớp toàn TAM. Sau hoàn tác, cả bốn tái hiện đúng lỗi gốc. Tổng cộng 14 ma trận, 252 lần thử chính và 1.260 phép đối chứng. Đề xuất mô hình được dùng lại, đề xuất quy tắc được tạo mới. Các kết quả này tách khỏi dữ liệu lịch sử và bộ đánh giá E4.

## Yêu cầu và cơ sở đánh giá

Một bản vá có thể sửa đúng quan hệ được chỉ định nhưng vẫn để lại sai lệch ở quan hệ khác. Cần báo cáo riêng bốn kết quả gồm API chấp nhận, sửa mục tiêu, không tạo sai lệch mới và khôi phục toàn TAM. Đánh giá cuối cùng còn cần bằng chứng sau hoàn tác. Quan hệ ngoài TAM chưa có kỳ vọng. Thiếu dữ liệu hoặc lỗi hạ tầng phải được ghi nhận riêng.

## Nội dung đã kiểm tra

### Bản vá mô hình trên hai ca phát triển

[Chương trình đối chiếu](audit_model_runtime.py) dùng TAM dựng từ ví dụ tại phiên bản mã đã ghim. Với mỗi lần đo, chương trình gọi [audit_runtime](../../src/netpolguard/runtime/audit.py) để dựng lại OAM từ bằng chứng thô và tính lại báo cáo. Sau đó kiểm tra mã băm của đề xuất, OAM, chính sách và các trường xác minh của phiên [44660099443](https://github.com/hutusnov/KLTN/actions/runs/44660099443) ngày 20/11/2026.

| Ca | Trước sửa | Sau sửa | API chấp nhận | Sai lệch mới | Đã đo sau hoàn tác |
|---|---|---|---|---|---|
| blocked | frontend-to-api thiếu quyền | 3/3 khớp | Có | 0 | Chưa |
| open | outsider-to-api thừa quyền | 3/3 khớp | Có | 0 | Chưa |

[Bốn hồ sơ](runtime-44660099443.json) đều dựng lại được, mỗi hồ sơ có 18 lần thử. 72 lần thử TCP thuộc hai ca lịch sử và đã nằm trong [tổng hợp 8.3](8.3-danh-gia-ban-va.md). Hồ sơ xác nhận khôi phục chính sách, chưa xác nhận lại kết nối sau khôi phục. Hai ca đã qua bước chọn đề xuất, vì vậy không lấy 2/2 làm tỷ lệ thành công đầu cuối.

[Phép phát lại bổ sung](8.3-do-on-dinh-ban-va.md) cho thấy bộ quy tắc cho cùng nội dung chính sách qua ba OAM phân biệt của mỗi ca. Không có lần suy luận hay lần đo Kubernetes mới.

### Phạm vi một lần cấp quyền

Trong trường hợp thiếu quyền, [propose_rule](../../src/netpolguard/remediation/core.py) thêm một luật chọn nhãn của nguồn mục tiêu tại cổng và giao thức được khai báo. Hai nguồn có thể cùng thỏa một bộ chọn. Vì vậy, [phân tích phạm vi](grant_scope.py) đối chiếu từng bộ chọn với nhãn Deployment thực trong manifest, đồng thời kiểm tra đích, cổng và giao thức. Phép kiểm tra chỉ xét 15 ca thiếu quyền. Mười lăm ca thừa quyền yêu cầu thao tác thu hẹp nguồn nên không thuộc mẫu số này.

| Ứng dụng | Ca thiếu quyền | Ca có quan hệ nằm ngoài luật mục tiêu | Lượt quan hệ thiếu quyền dự kiến | Lượt ngoài phạm vi luật |
|---|---:|---:|---:|---:|
| TeaStore | 5 | 3 | 13 | 8 |
| Online Boutique | 5 | 2 | 8 | 3 |
| Train Ticket | 5 | 2 | 17 | 12 |
| Tổng | 15 | 7 | 38 | 23 |

[Chi tiết theo từng ca](grant-scope-01.json) cho thấy ở ts-station-service có 11 quan hệ dự kiến thiếu quyền. Luật gắn với nguồn mục tiêu chỉ bao phủ một quan hệ. Mười quan hệ còn lại cần được kiểm tra riêng. Đây là giới hạn theo cấu hình của một lần cấp quyền, chưa phải kết quả áp bản vá trên cụm. Không suy ra tám ca còn lại đều thành công.

## Tái lập

Dùng Python 3.12 và requirements.lock. Chạy từ gốc kho mã với các đường dẫn đầu ra mới. Kiểm tra SHA-256 của gói aws-lab-44660099443-1.zip trước khi giải nén. Giá trị đối chiếu từ hồ sơ tải về là `5e2045f96c01bb50e17936c8dd71ce460ebade0fa38fe9849324f28c6f21edeb`. Nếu thiếu gói gốc thì chỉ có thể kiểm tra bản tổng hợp và cấu hình.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.prepare_remediation_fixture --namespace npg-remediation-runtime --output ../tam-replay
$raw = '../aws-lab-44660099443-1/evidence/runtime/remediation'
python docs/sprint-8/audit_model_runtime.py ../tam-replay/tam.yaml $raw ../runtime-check.json
python docs/sprint-8/grant_scope.py ../scope-check.json
python -m unittest discover -s docs/sprint-8
python -m unittest discover -s tests -p test_rq3_same_input.py
python -m unittest discover -s tests -p 'test_e4*.py'
python -m unittest discover -s tests -p test_runtime_integration.py
~~~

Bốn nhóm kiểm thử đạt lần lượt 12, 2, 6 và 24. [Kiểm thử bổ sung](test_scope_runtime.py) gồm trường hợp thiếu quan sát, lỗi hạ tầng, đảo chiều sai lệch, phát sinh sai lệch mới và nhãn nguồn chồng lấp.

## Điều kiện chốt số liệu và tài liệu tham khảo

- [Giao thức E4](../../research-design/e4-protocol.md) xếp 30 ca vào nhóm khảo sát. Chưa có vị trí chưa dùng nếu tách theo toàn bộ thí nghiệm. Cần xác định phạm vi đánh giá trước khi chạy và có hai lượt rà soát độc lập. Phiếu RQ1 thuộc bộ khác.
- [Thiết kế nghiên cứu](../../research-design/research-design-details-2026-09-28.md) yêu cầu giữ cả đề xuất thất bại. Cần khóa mô hình và cùng đầu vào, đo nền, đo lỗi, kiểm chứng bản vá và đo sau hoàn tác trong môi trường cô lập.
- [Kết quả phát lại trên cùng đầu vào](../experiments/rq3-same-input.json) bổ sung cho [hồ sơ xác minh](../experiments/rq3-history.md). Khi công bố, tách tỷ lệ sửa mục tiêu và khớp toàn TAM theo số quan hệ bị ảnh hưởng.
