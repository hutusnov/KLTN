# Kịch bản báo cáo và demo nhóm tuần 1–4

Đối chiếu ngày 02/10/2026 với tab Task của KLTN - Sync-up, dòng 6–15 và các sản phẩm trong workspace. Sheet ghi job 1.1–1.3, 2.1–2.4 Completed; job 2.5 Báo cáo Sprint tháng đầu Not started, hạn 03/10/2026. Trạng thái task không thay thế bằng chứng chạy.

## Sản phẩm của hai thành viên

| Job | Người phụ trách | Sản phẩm đã đọc | Cách trình bày |
|---|---|---|---|
| 1.1 | Tú | literature/related-work-matrix.md | Giải thích công trình đã giải quyết gì, giới hạn nào liên quan; dẫn trang/mục nguồn |
| 1.2 | Việt | docs/networkpolicy-mutation-research.md | Taxonomy, 30 operator ứng viên, 6 đối chứng, 4 biến thể ngữ cảnh; trình bày một ví dụ có ground truth |
| 1.3 | Tú | research-design/research-design.md | TAM là oracle, RQ1/RQ2 cốt lõi, RQ3 hỗ trợ, phạm vi và cách đánh giá |
| 2.1 | Tú | Schema, validator, docs/tam-v1alpha1.md, tests/test_tam.py | Chạy kiểm tra TAM hợp lệ và giải thích lỗi tham chiếu/mâu thuẫn |
| 2.2 | Tú | OAM schema, comparator, docs/oam-v1alpha1.md, tests/test_oam_diff.py | Chạy match, over/under, invalid và inconclusive qua CLI |
| 2.3 | Việt | docs/NetPolGuard_Probe_Readiness_Policy.docx, mục 3 và 7 | Trình diễn Pod probe chuyên dụng trên lab nếu mã/môi trường đã sẵn sàng |
| 2.4 | Việt | Cùng tài liệu, mục 4 và 7 | Trình diễn chờ readiness/policy, timeout/retry, mẫu đo và cleanup nếu có bằng chứng runtime |

Tuần 1–2 trình bày kết quả nghiên cứu; không cần biến mỗi tài liệu thành một thao tác chạy chương trình. Tuần 3–4 mới là trọng tâm demo phần mềm.

## Bằng chứng runtime hiện có và còn thiếu

Mục 7 của tài liệu probe ghi nguyên mẫu đã chạy ngày 23/09/2026 trên kind/Kubernetes 1.33.0, Cilium 1.18.3, một node: 24 mẫu TCP baseline, 24 mẫu chặn nhầm, 24 mẫu mở thừa và 6 mẫu UDP echo. Đây là kết quả được tài liệu báo cáo, chưa được chạy lại hay đối chiếu raw artifact trong lượt rà soát này. Không gọi 24 mẫu là 24 mutation độc lập.

Workspace hiện chưa có mã probe, manifest lab và raw OAM/log tương ứng. Cần Việt cung cấp đường dẫn repo/thư mục, revision, lệnh chạy và artifact để xác nhận có thể demo live. Không kết luận Việt chưa làm; chỉ chưa đủ dữ liệu để xác minh tính sẵn sàng demo.

Phần của Tú đã chạy lại 35 unit test và script demo offline đạt các kết quả mong đợi trong lượt chuẩn bị trước. Các file ví dụ là dữ liệu tổng hợp, không phải OAM của lần chạy kind nêu trên.

## Kịch bản chung khoảng 15 phút

| Phút | Người | Nội dung | Màn hình/bằng chứng |
|---|---|---|---|
| 0–2 | Tú | Bài toán, khảo sát, RQ và phạm vi | Một bảng related work và sơ đồ TAM → probe → OAM → diff |
| 2–4 | Việt | Nhóm lỗi và một mutation cụ thể | Policy trước/sau; quan hệ bị ảnh hưởng; expected over/under; giải thích nhãn độc lập |
| 4–6 | Tú | TAM và bộ kiểm tra đầu vào | File TAM; chạy validate; chỉ ra source/destination/port/protocol/expected |
| 6–10 | Việt | Probe thực tế và readiness | Trạng thái cluster/Pod, labels/namespace nguồn, log chờ, lần đo, OAM/raw output; baseline rồi một ca thay đổi policy |
| 10–13 | Tú và Việt | Đối chiếu ý định với quan sát | Nếu hợp đồng đã tích hợp: dùng OAM vừa sinh với comparator; nếu chưa: demo hai mô-đun riêng và công bố rõ chưa nối luồng |
| 13–14 | Tú | Xử lý lỗi/thiếu bằng chứng và kiểm thử | Demo exit 2/3; kết quả 35 test, không gọi đó là độ chính xác runtime |
| 14–15 | Cả hai | Đã hoàn thành, hạn chế và bước tiếp | Phân biệt nghiên cứu, mã đã kiểm thử và phần chưa xác minh tích hợp |

Nếu thời gian ngắn, ưu tiên baseline, một ca under-permission và một ca over-permission. UDP là phần bổ sung nếu môi trường sẵn sàng. Không cần AI, change-aware, GitHub Actions hay benchmark lớn để chứng minh phạm vi tuần 1–4.

## Các ca live cần chuẩn bị với Việt

1. Baseline: TAM được xác định trước; listener và điều kiện đo đạt; OAM khớp các quan hệ được thử.
2. Chặn nhầm: thay đổi policy khiến một quan hệ TAM allow bị chặn; giữ nguyên TAM; thu kết quả và bằng chứng nguyên nhân.
3. Mở thừa: thay đổi policy cho phép một quan hệ TAM deny; giữ nguyên TAM; thu kết nối thành công.
4. Readiness hoặc phép đo lỗi: workload chưa sẵn sàng/listener lỗi hoặc hết thời hạn chờ; cho thấy không tự kết luận policy deny.
5. Dọn tài nguyên: thu hồi Pod probe và khôi phục baseline; giữ raw artifact theo từng lượt.

Mỗi ca cần lưu lệnh chạy, manifest/policy, TAM, cấu hình timeout/retry, log readiness, raw samples/OAM và kết quả. Chuẩn bị bản ghi màn hình và artifact từ lần chạy thành công làm dự phòng; không trình bày bản ghi như đang chạy live.

## Những điểm phải chốt trước demo nối hai mô-đun

| Điểm | Tài liệu probe của Việt | Mã/hợp đồng hiện tại của Tú | Việc cần chốt |
|---|---|---|---|
| Outcome và schema | Có đề xuất confirmed-policy-deny, socket-error, execution-error và bằng chứng CNI | Schema nhận connected, response, timeout, refused, error; cần tamSha256, plan, attempts, checks | Lấy một OAM thật, kiểm tra validator; thống nhất mapping, không chỉ đổi tên trường cho pass |
| Các lần thử trái nhau | Mục 4.6: một mẫu connected đủ chứng minh mở thừa khi TAM deny; vẫn ghi bất ổn | Các lần thử mixed trong cùng probe trở thành indeterminate, không tự báo drift | Chọn quy tắc chung, thêm test cho tình huống mixed nếu đổi hành vi; chưa coi hai phía đã tương thích |
| Bằng chứng deny | Mục 3.4 nhấn mạnh timeout/refused không đủ khẳng định policy chặn; đề xuất verdict CNI | Timeout TCP có đủ bốn checks được chuẩn hóa thành deny theo quy ước đo | Thống nhất mức bằng chứng và cách producer xác nhận checks; không tự điền true |
| Readiness/policy | Mô tả barrier theo nội dung/revision CNI | Validator offline chỉ đọc checks do producer cung cấp | Demo log/chứng cứ producer đã thực hiện điều kiện, không chỉ chỉ ra boolean |

Không tự sửa thuật toán hoặc triển khai adapter trong đợt rà soát này. Tích hợp cần mã và OAM thực tế của producer trước.

## File nộp và buổi báo cáo

- Assignment Nộp báo cáo lần 1: file dàn ý Word theo mẫu, bao quát toàn đề tài và cả hai thành viên.
- Buổi định kỳ: trình bày nghiên cứu tuần 1–2 và demo chức năng tuần 3–4 của cả hai.
- Trước khi nộp, cập nhật mục 4.4 của dàn ý: đã có tài liệu thiết kế probe/readiness và kết quả runtime được tài liệu báo cáo; mã/raw artifact và tích hợp với comparator cần xác minh. Không giữ cách diễn đạt khiến người đọc hiểu cả nhóm chỉ có phần offline.
- Kịch bản demo-offline.py vẫn dùng được cho phần của Tú, nhưng không thay thế phần demo probe/readiness của Việt.
