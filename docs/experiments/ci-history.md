# E3 – Phạm vi kiểm chứng cổng hồi quy

Hai phiên GitHub Actions đã lưu đều do người dùng khởi chạy. Chương trình [đối chiếu](../../scripts/audit_ci_history.py) kiểm tra SHA-256 gói mã và gói bằng chứng rồi tính lại phân loại từ TAM và OAM trong từng gói. [Kết quả](ci-history.json) ghi theo phiên, tách khỏi 180 cặp EC2.

| Phiên | Phạm vi | Thời gian bộ kiểm tra | Từ lúc chạy tới lần cập nhật cuối |
|---|---|---:|---:|
| [43217015148](https://github.com/hutusnov/KLTN/actions/runs/43217015148) | Kiểm tra tích hợp | 616,869 giây | 945 giây |
| [43598058782](https://github.com/hutusnov/KLTN/actions/runs/43598058782) | PR số 2, mã 95da5c7f | 628,470 giây | 907 giây |

Cột cuối lấy updated_at trừ run_started_at trên GitHub, chỉ là số đo gần đúng thời lượng quy trình. Hai lượt chưa đủ để ước lượng hiệu năng CI. Hồ sơ [43597964257](https://github.com/hutusnov/KLTN/actions/runs/43597964257) cho thấy bước kiểm tra mã PR thất bại và bước tạo môi trường được bỏ qua. Không tính đây là lỗi kết nối.

## Thời gian từng giai đoạn của hai phiên đã lưu

Ngày 18/12/2026, nhóm đọc lại bootstrap/nodes.json và runtime/verification.json từ hai gói bằng chứng đã đối chiếu mã băm. Các số dưới đây tính bằng giây theo thời điểm UTC của từng bước, làm tròn đến hai chữ số thập phân.

| Phiên | Từ khi ghi nhận nút đến Ready | Triển khai đến sẵn sàng | Lệnh kiểm tra nền | Lệnh kiểm tra thiếu quyền | Lệnh kiểm tra thừa quyền |
|---|---:|---:|---:|---:|---:|
| 43217015148 | 55 | 14,19 | 203,42 | 204,39 | 194,35 |
| 43598058782 | 39 | 16,75 | 204,35 | 214,43 | 192,34 |

- **Nút Kubernetes.** Lấy thời điểm chuyển sang Ready trong status.conditions trừ metadata.creationTimestamp của Node. Gói cũ thiếu thời điểm bắt đầu tạo cụm kind nên trường clusterCreationSeconds để trống. Số đo này cũng không bao gồm khởi động máy ảo.
- **Triển khai.** Tính từ đầu bước apply-app.yaml đến khi readiness kết thúc, gồm cả triển khai thành phần đối chứng. Hai phiên dùng ứng dụng kiểm thử nhỏ tại examples/runtime. Không dùng các số này làm thời gian triển khai TeaStore, Online Boutique hoặc Train Ticket.
- **Kiểm tra.** Đo toàn bộ từng lệnh probe, gồm cả chuẩn bị và thu dọn Pod. Các lệnh này và thời gian triển khai đã nằm trong thời gian bộ kiểm tra ở bảng trên. Không cộng lại vào tổng và không so trực tiếp với riêng khoảng thăm dò của S2.

### Đo thời gian dựng cụm ở phiên CI tiếp theo

[Tập lệnh khởi tạo](../../infra/aws/bootstrap-lab.sh) ghi ba mốc trên cùng máy bằng time.monotonic_ns() vào bootstrap/cluster-timing.json trong gói bằng chứng. Mốc đầu nằm ngay trước lệnh tạo cụm kind, mốc thứ hai sau khi lệnh này hoàn tất và mốc cuối sau khi lệnh chờ tất cả các nút Ready thành công.

| Trường trong clusterTiming của báo cáo CI | Phạm vi |
|---|---|
| kindSeconds | Từ mốc đầu đến mốc thứ hai, bao gồm thời gian tải ảnh nút nếu có |
| ciliumAndReadinessSeconds | Từ mốc thứ hai đến mốc cuối, gồm chuẩn bị kho Helm, cài Cilium và chờ nút |
| clusterCreationSeconds | Từ mốc đầu đến mốc cuối, đã bao gồm cả hai phần trên |

Các khoảng này không bao gồm khởi động máy ảo, cài công cụ trước khi tạo cụm, triển khai ứng dụng hoặc thu hồi tài nguyên. [Bộ tổng hợp](../../scripts/render_ci_summary.py) để clusterTiming ở giá trị null nếu thiếu tệp hoặc thứ tự mốc không hợp lệ. Chỉ số này không quyết định kết quả cổng hồi quy.

Đã kiểm tra ngoại tuyến đoạn đo với lệnh kind, helm và kubectl giả lập. Khi chờ nút thất bại, đoạn đo không xuất thời gian hoàn tất. Cần xác minh gói bằng chứng của phiên mới thực sự chứa ba mốc, đối chiếu với báo cáo CI và ghi lại mã phiên trước khi sử dụng số đo trong khóa luận. Không điền ngược vào hai phiên cũ.

## Vì sao kiểm thử có mã 1 nhưng bộ kiểm tra đạt?

Mỗi phiên có ba cấu hình cố định. Từng cấu hình đo ba quan hệ với 18 lần thử chính. Trạng thái nền phải khớp cả ba quan hệ và trả mã 0. Ca blocked phải phát hiện thiếu quyền frontend tới api. Ca open phải phát hiện thừa quyền outsider tới api. Cả hai ca gây lỗi phải trả mã 1 và hai quan hệ còn lại phải khớp.

Trong bộ kiểm tra chức năng, phát hiện đúng hai lỗi cố ý là hành vi mong đợi. Kết quả đạt chỉ xác nhận phiên bản NetPolGuard đã xử lý đúng các mẫu. Nó không xác nhận mọi chính sách do PR thay đổi đều đạt. Với một cấu hình ứng dụng được kiểm tra trực tiếp, mã 1 vẫn báo sai lệch, mã 2 báo đầu vào không hợp lệ, mã 3 báo thiếu bằng chứng. Kế hoạch rỗng hoặc chỉ khớp một phần TAM không được báo đạt toàn bộ.

## Đối chiếu trước khi công bố trạng thái PR

Trong [cổng PR](../../scripts/pr_gate.py), bộ điều khiển dùng TAM của bộ mẫu trong phiên bản điều khiển và tính lại kết quả từ OAM toàn ma trận của từng lượt. Các trường do hàm so sánh tạo ra phải khớp báo cáo, kể cả mã lần chạy, mã băm TAM, kết quả từng quan hệ và mã thoát. Bước này bổ sung cho kiểm tra trạng thái thực thi, mã nguồn PR và biên nhận thu hồi lab. Khi chủ động đổi TAM mẫu, cần cập nhật bản tham chiếu trong bộ điều khiển trước khi dùng bộ mẫu mới.

Ngày 17/12/2026, cả sáu lượt đã lưu đều khớp khi tính lại (controllerReplay). Hai phiên cũ đã áp dụng lại chính sách nền nhưng thiếu phép đo xác nhận sau khôi phục. Cả hai vì thế có fourCaseReplay bằng false. Giữ nguyên trạng thái lịch sử. Chưa chạy phiên GitHub Actions mới với thay đổi này. Việc tính lại chỉ xác nhận tính nhất quán của hồ sơ, không chứng minh nguồn gốc độc lập của dữ liệu đo.

### Phát lại từ dữ liệu thăm dò gốc

Đối chiếu ngày 18/12/2026 cho thấy cả hai gói lưu trữ đều chứa evidence.json cho ba lượt nền, chặn nhầm và mở nhầm. Mỗi lượt có 18 mẫu, tổng cộng 108 mẫu và sáu mã quan sát riêng biệt. Công cụ kiểm tra dữ liệu trong gói trùng với bản giải nén, xác nhận danh sách Pod ổn định và việc thu hồi Pod thăm dò, sau đó dựng lại OAM từ các mẫu. Cả sáu OAM và kết quả so sánh đều khớp bản lưu. Trường rawReplay ghi kết quả của bước này.

Hai phiên cũ đều thiếu phép đo sau khôi phục. Việc khôi phục cấu hình thành công chưa xác nhận kết nối trở về trạng thái nền. Do đó fourCaseReplay vẫn bằng false. Các kiểm tra trên dùng lại dữ liệu lịch sử, không tăng số lần chạy E3.

## Tách kết quả khắc phục

Hai phiên trên diễn ra trước thay đổi cổng PR. Từ phiên bản sửa trong nhánh này, bước chuẩn bị kiểm tra mã nguồn cho cả ba bộ nhưng chỉ bộ regression ghi trạng thái chờ và kết quả cổng hồi quy. Khi công bố kết quả, mã nguồn đã chạy phải trùng mã PR đang xét. Hai bộ remediation và remediation-model giữ bằng chứng riêng. Bản vá được xác minh không thể thay cho kết quả hồi quy. Việc kiểm tra ngoại tuyến dùng cùng tùy chọn --selection-rule để tái tạo kế hoạch S1 hoặc S2. OAM hiện chưa tự ràng buộc với mã băm cấu hình nên phải giữ kế hoạch và dữ liệu gốc.

Đã kiểm tra cục bộ logic công bố, các nhánh từ chối và cấu hình quy trình. Chưa chạy phiên GitHub Actions mới cho bản sửa. Đánh giá E3 còn cần ít nhất ba lần cho từng mẫu PR theo thiết kế, bao gồm lỗi đầu vào và lỗi hạ tầng. Phải báo riêng thời gian từng bước và trạng thái cuối. Không suy ra số đo trên cụm từ kiểm thử mô phỏng.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.audit_ci_history ../../KLTN/results ci-local.json
Compare-Object (Get-Content docs/experiments/ci-history.json) (Get-Content ci-local.json) -SyncWindow 0
python -m unittest discover -s tests -p test_pr_gate.py
python -m unittest discover -s tests -p test_ci_history.py
python -m unittest discover -s tests -p test_selector_cli.py
~~~

Lệnh đối chiếu cần thư mục cục bộ chứa hai phiên đã tải. Các bài kiểm thử dùng tệp trong kho và không gửi trạng thái lên GitHub.

## Lập kế hoạch từ hai phiên bản Git ở máy cục bộ

Chọn hai mã commit SHA-1 đầy đủ đã xác nhận. Mỗi phiên bản cần có TAM và một tệp chứa toàn bộ tài nguyên trong phạm vi đánh giá tại cùng đường dẫn tương ứng. Ví dụ dưới đây dùng biến PowerShell và giả định đã đặt PYTHONPATH trỏ tới src.

~~~powershell
python scripts/plan_git_change.py --repo $repo --base $base --head $head --tam tam.json --bundle bundle.json --rule relation-endpoints-v1
python -m unittest discover -s tests -p test_git_plan.py -v
~~~

Đầu ra ghi hai mã commit, mã đối tượng Git của từng tệp và kế hoạch chọn quan hệ. Khi bỏ tham số --rule, công cụ dùng S1. Người chạy phải kiểm tra phạm vi tệp và quan hệ giữa hai commit. Công cụ so sánh đúng hai phiên bản được chỉ định, chưa tự tìm điểm phân nhánh hoặc phát hiện tài nguyên nằm ngoài tệp đã khai báo.

Trong ca remove với tên đã đổi, S2 chọn 4 quan hệ dù bản làm việc của tệp đã bị thay bằng dữ liệu sai sau khi ghi hai phiên bản. Phép thử cần Git có thông tin tác giả và dùng kho tạm. Kết quả chỉ chứng minh việc đọc đúng đầu vào trong ca này. Chưa chạy thăm dò, chưa gửi trạng thái kiểm tra cho yêu cầu hợp nhất mã.

## Kiểm tra bằng chứng của từng ca CI

Bộ thử cố định trong examples/runtime có ba nguồn, mỗi nguồn một bản sao, và hai bản sao API. Mỗi ca cần sáu cặp Pod và ba lần thử trên mỗi cặp. Hàm complete_fixture trong scripts/run_s2_lab.py đối chiếu các mã Pod, số thứ tự lần thử, kết quả kết nối và bốn điều kiện kiểm tra ghi trong báo cáo. Chỉ áp dụng cho ba ca baseline, blocked và open. Không áp dụng số lượng này cho các ứng dụng đánh giá RQ1 và RQ2.

Ngày 17/12/2026, khi phát lại hai phiên đã lưu, các phân loại và số lần thử không thay đổi. Trong kiểm thử giả lập, từng báo cáo có một trong sáu sai lệch sau đều bị từ chối dù vẫn giữ nguyên nhãn tổng hợp của ca blocked.

- Chiến lược chỉ kiểm tra một phần thay cho toàn ma trận.
- Thiếu một lần thử.
- Hai phép thăm dò cùng trỏ tới một bản sao API.
- Đối chứng không đạt.
- Có kết nối thành công trong quan hệ được báo là bị chặn.
- Mã phép thăm dò bị dùng lại.

Kiểm tra này chỉ xác nhận tính nhất quán bên trong báo cáo. Khi phát lại dữ liệu lịch sử, audit_ci_history còn so sánh lại TAM và OAM từ gói lưu trữ. Chưa chạy phiên GitHub Actions mới trên cụm với phiên bản đã sửa.

## Xác nhận kết nối sau khi khôi phục cấu hình nền

Trong phiên bản mới, nếu cả ba ca đạt kỳ vọng và lệnh áp dụng lại chính sách nền thành công, chương trình chạy thêm một lượt toàn ma trận trong thư mục restored. Ba nguồn và hai bản sao API tạo sáu cặp Pod, mỗi cặp thử ba lần. Một phiên thành công do đó có 72 lần thử chính thay vì 54. Lượt cuối dùng cùng TAM với ca nền, yêu cầu cả ba quan hệ khớp và mã lần đo khác ba lượt trước. Đây là bước xác minh cuối của bộ CI, không phải một ca đột biến mới.

Nếu một ca trước đó thất bại, chương trình vẫn cố khôi phục khi đã bắt đầu triển khai và giữ trạng thái thất bại. baselineRestoreSucceeded cho biết kết quả lệnh áp dụng lại chính sách. restoredBaselineProbed cho biết đã gọi bước đo lại. restoreCheck.passed ghi kết quả kiểm tra lần đo này. Bản tóm tắt khi chạy thực tế còn đọc lại báo cáo và kiểm tra thứ tự thực hiện.

Hai phiên lịch sử ở trên chỉ có ba lượt. Chế độ historical-replay giữ kết quả theo quy trình cũ và không xác nhận kết nối sau khôi phục. Không gộp thời gian của phiên ba lượt với phiên bốn lượt. Chưa đo chi phí thực tế của lượt bổ sung trên cụm.

Kiểm thử cục bộ với PYTHONPATH=src

~~~text
python -m unittest discover -s tests -p test_lab_acceptance.py
python -m unittest discover -s tests -p test_ci_summary.py
~~~

## Kiểm thử tích hợp bằng dữ liệu mô phỏng

Chạy `python -m unittest discover -s tests -p test_gate_integration.py` với PYTHONPATH trỏ tới src. [Kịch bản](../../tests/test_gate_integration.py) tạo bốn lượt trong thư mục tạm, dùng TAM mẫu và OAM tổng hợp. Cổng nhận đủ hồ sơ thì đạt, từ chối khi thiếu từng tệp trong 12 tệp của bốn lượt, đối chứng không đạt, tráo OAM, thiếu gói xuất hoặc gói không khớp. Cổng kiểm tra số byte, SHA-256 và nội dung 12 tệp cùng verification.json trong gói cục bộ. Chưa kiểm tra tải lại từ GitHub. Đây là kiểm thử phần mềm, không cộng vào số phiên CI hay số đo RQ1.

## Đối chiếu lịch sử công bố trạng thái PR ngày 18/12/2026

[Danh sách 24 phiên](ci-status-history.json) của aws-runtime-lab.yml gồm 15 phiên thành công, 7 thất bại và 2 bị hủy. Tất cả do người dùng khởi chạy. Có năm phiên lưu biên nhận trạng thái PR. Với mỗi phiên, nhóm kiểm tra trạng thái GitHub theo mã commit, tên cổng và đường dẫn phiên chạy. Thời gian dưới đây tính từ lúc GitHub ghi nhận pending tới khi nhận trạng thái cuối cùng. Khoảng này bao gồm cả công việc ngoài thăm dò.

| Phiên | Bước chạy lab | Trạng thái PR | Thời gian chờ (giây) |
|---|---|---|---:|
| [43598058782](https://github.com/hutusnov/KLTN/actions/runs/43598058782) | Đạt | Đạt | 885 |
| [44004421617](https://github.com/hutusnov/KLTN/actions/runs/44004421617) | Lỗi | Không đạt | 1.495 |
| [44039653230](https://github.com/hutusnov/KLTN/actions/runs/44039653230) | Đạt | Đạt | 1.781 |
| [44660099443](https://github.com/hutusnov/KLTN/actions/runs/44660099443) | Đạt | Đạt | 1.191 |
| [45544745976](https://github.com/hutusnov/KLTN/actions/runs/45544745976) | Đạt | Không đạt | 2.091 |

Ở phiên cuối, GitHub ghi nhận trạng thái failure với mã 59838652570 trùng biên nhận pr-status.json. [Mã cổng tại phiên đó](https://github.com/hutusnov/KLTN/blob/85aed08c4a97a8322970d6223bf72e4d77b44a29/scripts/pr_gate.py) trả mã 1 sau khi đã công bố kết quả không đạt. Gói lab ghi passed=true tại remediation-multiport/verification.json. Nhánh xét khắc phục của cổng lại đọc remediation/verification.json và đòi đủ blocked, open. Gói không có tệp này. Do đó [kết quả kiểm tra hai cổng TCP](port-history.md) không đủ để cổng chấp nhận phiên. Không kết luận đây là lỗi kết nối hoặc lỗi gửi trạng thái.

Năm phiên gồm nhiều mục đích và phiên bản. Phiên 43598058782 đã có ở bảng đầu. Không cộng trùng, không dùng tỷ lệ 3/5 làm độ chính xác của NetPolGuard hoặc xem đây là ba lượt lặp cùng kịch bản E3. Các phiên này chưa kiểm chứng phiên bản cổng hiện tại.

[Tính lại](../../scripts/ci_status_history.py) từ thư mục chứa runs.json (danh sách workflow_runs), {id}.json (job runtime) và status-{id}.json (hai trạng thái của commit có cùng context và target_url). Nguồn lần lượt là các đường dẫn GitHub REST actions/workflows/aws-runtime-lab.yml/runs, actions/runs/{id}/jobs và commits/{sha}/statuses trong kho hutusnov/KLTN. Mã băm SHA-256 gói PR của phiên cuối là f0ee51d557c2ae890fc8a2c24c852a4efa8ebb6abbbfa92767cbc2d36f8d8e62, gói lab là 814833f373145575c6f8bea9494ca5dfc38ec0e5bd8308f92432ff45c837d886.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.ci_status_history ../ci-job-1812 ci-local.json
~~~


## Xác nhận kết nối sau khôi phục trên kind

[Phiên 50444975840](https://github.com/hutusnov/KLTN/actions/runs/50444975840) chạy bộ examples/runtime tại b00b3f79 trên GitHub Actions, Ubuntu 24.04, kind một nút, Kubernetes 1.33.0 và Cilium 1.18.3. Không cấp EC2, không gửi trạng thái về PR. Mã nguồn chạy kiểm thử và bản sao chính sách dùng để khôi phục cùng lấy từ một commit. Phiên này kiểm tra đường chạy hồi quy và khôi phục, chưa kiểm tra việc tách mã điều phối khỏi mã PR.

Mỗi trạng thái gồm ba nguồn kết nối đến hai bản sao api qua TCP 8080. Mỗi cặp Pod được thử ba lần, thời gian chờ 1,5 giây và khoảng cách 0,2 giây giữa các lần thử. [Kết quả phát lại](ci-kind-50444975840.json) lưu bốn mã lượt đo khác nhau và tổng cộng 72 lần thử chính.

| Trạng thái | Kết quả so với TAM | Mã thoát | Thời gian lệnh thăm dò (giây) |
|---|---|---:|---:|
| Nền | Khớp 3/3 | 0 | 229,513 |
| Chặn nhầm | frontend thiếu quyền tới api | 1 | 240,471 |
| Mở thừa | outsider thừa quyền tới api | 1 | 219,388 |
| Khôi phục | Khớp 3/3 | 0 | 233,463 |

Dựng cụm tới khi nút sẵn sàng mất 101,291 giây. Bộ kiểm thử mất 939,705 giây, gồm triển khai, chờ ứng dụng, đổi chính sách và đo lại sau khôi phục. Hai mã 1 là kết quả dự kiến khi chủ động gây lỗi. Phiên đạt vì cả bốn trạng thái đều đúng kỳ vọng. Bước xóa cụm thành công theo nhật ký Actions. Không cộng các lượt này vào RQ1 hoặc RQ2 trên ứng dụng mẫu.

Gói NetPolGuard-regression-50444975840-1.zip có SHA-256 `428f6b9819628b051586deb1538085a8fbb992e6b3c47ac138ec472757455bb8`. Bản tổng hợp gốc dùng mẫu AWS, nên tra commit.txt và nhật ký Actions thay cho các tệp thu hồi AWS. Sau khi giải nén, chạy từ gốc kho mã để dựng lại OAM từ dữ liệu từng lần thử, so sánh TAM và kiểm tra thứ tự áp chính sách.

~~~powershell
python -m scripts.audit_kind_gate ../ci-50444975840 ci-kind-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ci-kind-50444975840.json ci-kind-local.json
~~~

## Kiểm tra phiên bản trước khi gửi trạng thái

Sau khi đối chiếu bằng chứng, cổng đọc lại PR để kiểm tra trạng thái mở, kho mã nguồn, nhánh đích main và hai mã commit đã lưu khi bắt đầu. Khi PR đổi đích, đóng, chuyển nguồn hoặc một trong hai commit thay đổi, kết quả gửi về commit nguồn ban đầu là error. Cần chạy lại trên cặp phiên bản mới. Đây là thay đổi bối cảnh kiểm thử, không tính là sai lệch kết nối. Biên nhận pr-status.json lưu baseSha, headSha, observedBaseSha và observedHeadSha để truy vết.

Kiểm thử test_publish_rechecks_pr_after_evidence_replay dùng phản hồi mô phỏng cho sáu tình huống, gồm một trường hợp giữ nguyên và năm thay đổi. Không tính vào số lần chạy E3 thực tế. Đọc lại PR và gửi trạng thái là hai yêu cầu riêng, nên vẫn có thể phát sinh thay đổi giữa chúng.

## Năm tình huống trên ba cụm tạm

[Lượt 50699326478](https://github.com/hutusnov/KLTN/actions/runs/50699326478) tại 4bb21605 chạy ba công việc song song trên GitHub Actions. Mỗi công việc dùng một cụm kind riêng, một nút, Kubernetes 1.33.0 và Cilium 1.18.3. Đây là ba lần kiểm tra lệnh trên cùng phiên bản mã nguồn. Chưa kiểm tra việc lấy mã từ PR và gửi trạng thái về đúng commit trong loạt này.

| Tình huống | Kết quả mỗi lần | Mã thoát | Số lần đúng dự kiến |
|---|---|---:|---:|
| TAM trỏ tới đích không tồn tại | Dừng trước khi thăm dò | 2 | 3/3 |
| Ứng dụng chưa triển khai | Hết hạn chờ frontend, ba quan hệ chưa đo | 3 | 3/3 |
| Chính sách nền | Khớp cả ba quan hệ | 0 | 3/3 |
| Chặn nhầm frontend | Một quan hệ thiếu quyền | 1 | 3/3 |
| Mở nhầm cho outsider | Một quan hệ thừa quyền | 1 | 3/3 |
| Kiểm tra sau khôi phục | Khớp cả ba quan hệ | 0 | 3/3 |

Trường hợp thiếu ứng dụng giới hạn chờ năm giây, kiểm tra mỗi giây. Đây là lỗi điều kiện sẵn sàng, chưa đại diện cho lỗi mất kết nối với API Kubernetes. Bốn bước có thăm dò dùng ba nguồn, hai bản sao API và ba lần thử TCP 8080 mỗi cặp Pod, tổng cộng 216 lần thử chính qua ba công việc. Báo cáo GitHub màu xanh nghĩa là mã thoát và phân loại đúng dự kiến cho từng tình huống.

| Lượt | Dựng cụm và Cilium | Triển khai ứng dụng và đối chứng | Chờ ứng dụng | Bốn lệnh thăm dò | Ghi trạng thái và dọn cụm | Toàn công việc |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 72,685 | 1,472 | 13,834 | 1.036,220 | 2 | 1.152 |
| 2 | 65,202 | 1,497 | 15,017 | 1.053,274 | 3 | 1.168 |
| 3 | 74,054 | 0,899 | 8,576 | 714,208 | 1 | 830 |

Đơn vị giây. Hai cột cuối dùng mốc thời gian của GitHub, không tính thời gian chờ cấp máy. Tổng công việc còn gồm chuẩn bị công cụ, hai ca không thăm dò, áp dụng chính sách, kiểm tra bằng chứng và tải tệp. Không cộng ba công việc chạy song song thành thời gian chờ của một PR.

[Lượt đầu 50699029805](https://github.com/hutusnov/KLTN/actions/runs/50699029805) bị loại vì mã kiểm tra nhầm trạng thái chung chưa thể kết luận với trạng thái từng quan hệ chưa đo. Cả ba công việc dừng trước triển khai. Gói dữ liệu giữ riêng các lượt này.

Giải nén NetPolGuard-E3-50699326478.zip, SHA-256 `2601346ea98e9d0719b70a4248edc6f3646d37ddeb39558af01d5eff2ebeccc7`, vào thư mục raw và giữ nguyên sáu ZIP con cùng tệp thời gian GitHub. Đặt PYTHONPATH gồm src và thư mục gốc rồi chạy `python -m scripts.replay_e3_series raw e3-new.json`. Đối chiếu với [bảng kết quả](e3-series.json).

## Điều kiện công bố kết quả kiểm thử hồi quy

Trạng thái thành công chỉ áp dụng cho bộ `examples/runtime` ở phiên bản được kiểm tra. Ví dụ, với ca cố ý chặn frontend, mã 1 và kết quả thiếu quyền là hành vi mong đợi của công cụ. Việc bộ thử đạt không cho biết mọi chính sách ứng dụng khác trong PR đều phù hợp với TAM.

Trước khi công bố thành công, bộ điều phối đọc TAM tham chiếu từ bản mã điều phối. Với từng bước nền, chặn nhầm, mở nhầm và khôi phục, chương trình [dựng lại OAM](../../src/netpolguard/runtime/audit.py) từ danh sách Pod, mẫu kết nối và đối chứng, kiểm tra thu hồi Pod thăm dò, rồi tính lại báo cáo. [Cổng PR](../../scripts/pr_gate.py) yêu cầu bốn mã lượt đo khác nhau, mã thoát lần lượt 0, 1, 1, 0 và bản xuất chứa đủ bốn tệp evidence.json trùng với dữ liệu đã đối chiếu. Các điều kiện về phiên bản PR và dọn hạ tầng vẫn được giữ nguyên.

Phát lại ngoại tuyến ba bộ thử của [phiên 50699326478](https://github.com/hutusnov/KLTN/actions/runs/50699326478) cho cùng kết quả trên 216 lần thử chính. [Kiểm thử tích hợp](../../tests/test_gate_integration.py) xác nhận cổng từ chối khi mất một mẫu dù gói xuất đã được đóng lại, khi gói thiếu tệp mẫu hoặc khi thay kết quả sau khôi phục bằng lượt nền. Phép phát lại kiểm tra tính nhất quán nội bộ của dữ liệu. Chưa kiểm chứng việc công bố trạng thái lên PR thật bằng phiên bản này.

## Đối chiếu sự kiện GitHub Actions ngày 24/12/2026

[Danh sách truy vấn](ci-events-20261224.json) gồm 77 phiên do sự kiện pull_request kích hoạt, đều thuộc Python tests, và 24 phiên AWS runtime lab, đều do workflow_dispatch kích hoạt. Trong nhóm thứ hai có 15 phiên thành công, 7 phiên thất bại và 2 phiên bị hủy. Đây là trạng thái của quy trình GitHub Actions. Không dùng chúng để tính độ chính xác phát hiện sai lệch.

Một phiên chạy thủ công vẫn có thể kiểm tra mã của PR. Năm phiên có bằng chứng trạng thái PR đã được ghi ở bảng trên. Tên gói lưu trữ hiện còn trên GitHub không đủ để xác định toàn bộ lịch sử. Phiên 45544745976 đã được tính, không bổ sung thành lần đo mới. Chưa có cơ sở để xác nhận ba lần lặp cho từng tình huống E3.

Để đối chiếu, truy vấn GitHub REST API của hutusnov/KLTN với actions/runs?event=pull_request và actions/workflows/aws-runtime-lab.yml/runs. Đọc đủ các trang, đối chiếu mã phiên với trường workflow_run.id của actions/artifacts. Danh sách gói thay đổi theo thời hạn lưu trữ.

## E3 trên PR số 9

Sau lần thống kê ở trên, [PR nháp số 9](https://github.com/hutusnov/KLTN/pull/9) kích hoạt [phiên 51481506270](https://github.com/hutusnov/KLTN/actions/runs/51481506270) qua sự kiện pull_request. Ba công việc chạy song song trên ba cụm kind riêng. Mã kiểm thử ở cả ba cụm trùng với đầu nhánh 22d9189f, nhánh đích ở 68196db7. Đây là một PR thử nghiệm trên nhánh nghiên cứu, chưa đánh giá quy tắc bảo vệ main hoặc ba PR độc lập.

| Lượt | Dựng cụm và chờ sẵn sàng (giây) | Bộ kiểm tra kết nối (giây) | Tổng công việc (giây) |
|---|---:|---:|---:|
| 1 | 84,581 | 1.136,212 | 1.250 |
| 2 | 82,301 | 885,801 | 995 |
| 3 | 63,444 | 1.101,916 | 1.192 |

Mỗi tình huống cho kết quả dự kiến ở cả ba lượt. TAM có đích không tồn tại trả mã 2. Khi chưa triển khai ứng dụng, hệ thống trả mã 3. Chính sách nền trả mã 0. Hai thay đổi chặn nhầm và mở nhầm đều trả mã 1 với đúng hướng sai lệch. Sau khôi phục, cả ba lần đều trả mã 0. Trạng thái xanh của công việc cho biết các kết quả khớp kỳ vọng thử nghiệm, kể cả các tình huống cố ý tạo lỗi. Tổng công việc gồm cả chuẩn bị và thu dọn, không tính thời gian xếp hàng. Không cộng thời gian ba lượt song song.

[Bảng đối chiếu](pr9-e3.json) lưu 12 mã lượt thăm dò riêng biệt của bốn giai đoạn kết nối trên ba cụm. Hai tình huống đầu được kiểm tra riêng. Cả ba bước thu hồi cụm đều báo thành công. Gói NetPolGuard-E3-PR9-51481506270.zip lưu ngoài Git, SHA-256 `aa3198750516eabf64dbb0524bced70fb2f705ffd9b106c26c22261d60f986e9`. Giải nén vào thư mục pr9 rồi chạy từ thư mục gốc.

~~~powershell
$env:PYTHONPATH='src;.'
python -m scripts.replay_pr9 pr9 replay-pr9.json
git diff --no-index --ignore-cr-at-eol docs/experiments/pr9-e3.json replay-pr9.json
~~~
