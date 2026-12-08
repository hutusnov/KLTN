# Mục 6.1 — Chuẩn bị phép đo hiệu năng có lặp

## Trạng thái thực hiện và cách đọc tài liệu

Cập nhật ngày 08/12/2026: đã hậu kiểm 5/6 cặp theo môi trường khóa phiên bản; cặp 6 đang chạy, chưa được tính hoàn tất. Xem [báo cáo cặp 5](ket-qua-cap-5-moi-truong-khoa.md) và [tiến độ tổng hợp](../bao-cao-tien-do-thuc-nghiem.md). Lượt làm nóng bị loại khỏi thống kê; hai cặp cũ khác môi trường được giữ riêng. Chưa kết luận ưu thế hiệu năng hoặc nghiệm thu độ chính xác khi nhãn độc lập còn pending.

Các mục thiết kế và ghi chép hiện thực bên dưới giữ bối cảnh chuẩn bị ban đầu. Hiện đã có [lượt hiệu chuẩn TeaStore](ket-qua-hieu-chuan-teastore.md) với 21/21 quan hệ khớp và [cặp làm nóng](ket-qua-cap-lam-nong-teastore.md). Cặp làm nóng không được đưa vào thống kê chính thức. Cặp đo số 1 đã [phục hồi dữ liệu và kiểm tra bằng bộ tổng hợp](phuc-hoi-cap-1-teastore.md), được chấp nhận ở mức chẩn đoán; cả hai chiến lược dùng 21 probe. Vì vậy mục này chưa hoàn tất sáu cặp đo, chưa xác nhận ưu thế hiệu năng hoặc độ chính xác của change-aware.

Số đo CPU/RSS tiến trình điều phối đã có trong lượt hiệu chuẩn; chúng không đại diện tài nguyên toàn cụm. Các câu “chưa chạy” trong ghi chép chuẩn bị dưới đây mô tả thời điểm chuẩn bị, không thay thế các báo cáo kết quả được dẫn ở trên.

## Yêu cầu

Đo chi phí full-matrix và change-aware trên cùng ứng dụng, phiên bản, TAM và thay đổi chính sách. Phải báo cáo số quan hệ được chọn, số cặp Pod thực đo, số lần kết nối và thời gian; đặt mức giảm chi phí cạnh khả năng phát hiện lỗi. Đây là thiết kế chuẩn bị, chưa phải kết quả thực nghiệm.

## Hiện trạng khi chuẩn bị ngày 30/11/2026

- CLI `probe` và `src/netpolguard/runtime/runner.py` có hai chiến lược; quan hệ không được chọn không được coi là match.
- `scripts/run_s4_experiment.py` hỗ trợ lặp baseline, không có tùy chọn chiến lược hoặc chạy ghép cặp. Lặp baseline không phải lặp phép so sánh mutant giữa hai chiến lược.
- Tài liệu cũ dẫn tới `run_s6*.py`, `summarize_s6.py` và `verify_extended_cases.py` dạng local. Rà soát tên file trong workspace ngày 30/11/2026 chưa tìm thấy các script này. Cần khôi phục hoặc bổ sung giao diện điều phối trên runner hiện có trước khi chạy.
- Ca remediation hai cổng đã có bằng chứng AWS, nhưng không so sánh hai chiến lược, không đo lặp và không phải ứng dụng benchmark. Không sử dụng số đo đó thay kết quả mục 6.1.

## Thiết kế pilot đề xuất

### Kiểm soát môi trường cho lượt tiếp theo

Bootstrap lab đã chuyển hai lệnh APT sang cùng snapshot Ubuntu `20261203T000000Z`, ghi mốc trong `bootstrap/ubuntu-snapshot.txt` của gói bằng chứng. Endpoint `noble/InRelease` trả HTTP 200 khi kiểm tra; đây chưa phải bằng chứng cài gói thành công trên EC2. Cơ chế và cú pháp dựa trên [Ubuntu Snapshot Service](https://snapshot.ubuntu.com/) và [hướng dẫn Ubuntu Server](https://ubuntu.com/server/docs/how-to/software/snapshot-service/). Giữ kiểm tra chữ ký kho gói, không tự quay về kho mới nhất nếu snapshot lỗi. AMI, phần mềm có sẵn trên AMI và cập nhật nền vẫn cần đối chiếu; không gọi đây là bảo đảm toàn bộ môi trường bất biến. Lượt AWS kế tiếp phải kiểm tra bản dựng Python với khóa hiện có trước phép đo.

Bộ tổng hợp cũng đối chiếu `environment.json` đã được kiểm tra hash với `environmentLock` của manifest. Nếu thiếu tệp trong danh sách hash hoặc phiên bản thực tế khác khóa, cặp bị loại và ghi lý do. Kiểm thử bao phủ cả trường hợp khớp, thiếu hash và khác bản dựng; không chỉ tin vào kiểm tra trước khi chạy.

`run_teastore_pair.py` dùng `scripts/teastore-runtime-lock.json`, lấy bản dựng Python và phiên bản PyYAML/jsonschema từ bằng chứng cặp 2. `run_paired_experiment.py --environment-lock FILE` kiểm tra khớp trước khi tạo thư mục thí nghiệm hoặc gọi triển khai; khác phiên bản thì từ chối chạy. Cấu hình môi trường nằm trong hash định nghĩa thí nghiệm, vì vậy đây là định nghĩa mới, không ghép với các cặp cũ. 13 kiểm thử ghép cặp/tổng hợp đạt, gồm từ chối phiên bản khác và kiểm tra hash định nghĩa thay đổi.

Đây là điều kiện kiểm tra, không phải cơ chế cài lại phiên bản yêu cầu: chưa khóa toàn bộ gói hệ điều hành, kernel hoặc mức tranh chấp máy chủ. Chưa chạy AWS với điều kiện mới; nếu kho gói cung cấp bản dựng khác thì lượt phải dừng, không tự cập nhật tệp khóa để vượt kiểm tra. Để đánh giá trong môi trường cố định, vẫn cần ảnh máy hoặc nguồn gói được cố định và lưu bằng chứng của cohort mới.

Chọn một ứng dụng TeaStore với bundle đã khóa để kiểm tra khả năng vận hành trước. Sau đó mở rộng Online Boutique và các mức quy mô đã nêu trong đề cương; pilot một ứng dụng không hoàn tất RQ2.

Mỗi cặp gồm full-matrix và change-aware trên cùng mutant. Chuẩn bị sáu cặp đo, thứ tự cân bằng ba cặp full→change và ba cặp change→full, xáo trộn bằng seed cố định trước khi chạy. Một cặp làm nóng tách riêng khỏi sáu cặp đo. Sáu cặp chỉ phục vụ pilot và ước lượng độ biến thiên, không đủ để khẳng định p95 ổn định.

Trước mỗi lượt chiến lược: phục hồi baseline, kiểm tra full-matrix khớp TAM rồi áp dụng đúng mutant. Sau lượt: phục hồi và kiểm tra baseline lại. Ghi riêng thời gian triển khai, chờ sẵn sàng/chính sách, lập kế hoạch, thăm dò và dọn; không trộn thời gian dựng EC2 vào thời gian probe.

Giữ nguyên số bản sao, image digest, node/CNI, timeout, attempts và giới hạn tài nguyên giữa hai chiến lược. Không thêm hoặc chọn lại mutation chỉ vì nó tạo số liệu giảm probe. Chốt input hash, thứ tự, seed và commit trong manifest trước lượt đầu.

## Đầu ra và quy tắc phân tích

- Mỗi lượt có thư mục mới chứa cấu hình, inventory thực tế, logical-plan, OAM, report, dấu thời gian và mã thoát.
- Ghép cặp chỉ khi hash input và môi trường phù hợp; lượt thiếu bằng chứng được ghi vào bảng hao hụt, không gán thời gian bằng 0.
- Báo cáo từng cặp và median/IQR; mức giảm bằng `(full − change) / full`, mẫu số bằng 0 là không xác định. Không gọi mức giảm âm là tiết kiệm.
- CPU/RAM phải có số đo giám sát thực tế, không dùng requests/limits làm mức tiêu thụ. Chưa có bộ thu thì ghi thiếu dữ liệu; không ước đoán.
- Báo cáo recall cần nhãn đã được kiểm tra độc lập. Khi còn pending, chỉ công bố diagnostic và số đo chi phí, không nghiệm thu accuracy.
- Nếu change-aware vẫn chọn toàn TAM, giữ kết quả giảm bằng 0; không chỉnh thuật toán sau khi xem kết quả của cohort rồi tính chung.

## Công việc tiếp theo và điều kiện chạy

### Cập nhật hiện thực ngày 30/11/2026

Đã bổ sung `--strategy` vào runner hiện có và `scripts/run_paired_experiment.py` để điều phối thứ tự cân bằng. Baseline trước/sau vẫn full-matrix. Kết quả lưu riêng `selectedMeasurementComplete` (đủ phạm vi chọn) và `qualified` (đủ toàn TAM); giá trị đầu không thay cho giá trị sau hoặc quyết định CI. Cặp có dữ liệu hợp lệ nhưng bỏ sót quan hệ vẫn phải giữ sai lệch phát hiện trong phân tích.

Chuẩn bị cấu hình, không truy cập Kubernetes:

```powershell
$env:PYTHONPATH = 'src'
python scripts/run_paired_experiment.py --bundle benchmarks/applications/teastore/generated --case peer-mismatch --output results/paired-teastore-NEW
```

Lượt kiểm tra chuẩn bị đã lưu tại `results/paired-teastore-preparation-20261130-01`: manifest gồm seed, thứ tự, hash bundle/mã nguồn, một cặp làm nóng và sáu cặp đo. Chưa có OAM mới. Toàn bộ 244 kiểm thử trong workspace đạt; đây là kiểm thử phần mềm, không phải số ca thực nghiệm.

Chỉ khi đã xác định đúng cụm thử nghiệm mới thêm `--execute --context TEN_CONTEXT --kubeconfig DUONG_DAN` và dùng output mới. Runner tạo manifest mới trước khi chạy, kiểm tra hash trước từng lượt, dừng nếu đo/khôi phục/dọn namespace không đạt. Runner này không quản lý vòng đời EC2; người điều phối phải bảo đảm xuất bằng chứng và thu hồi hạ tầng riêng.

Mỗi lượt chiến lược hiện tái triển khai ứng dụng và đo ba baseline đầu, baseline trước mutant, mutant, baseline phục hồi: sáu cửa sổ đo. Mặc định 14 lượt chiến lược tương ứng 84 cửa sổ, trong đó hai lượt làm nóng có 12 cửa sổ. Chưa có dự toán thời gian đủ tin cậy để đưa toàn đợt vào workflow 55 phút. Chưa có bộ tổng hợp ghép cặp hoặc số đo CPU/RAM; chưa đánh dấu mục 6.1 hoàn tất.

1. Kiểm tra bundle, xác định ca và bổ sung điều phối hai chiến lược trên `experiments.runner`, giữ cơ chế baseline/reset hiện có.
2. Thêm kiểm thử thứ tự, hash ghép cặp, lỗi thiếu quan sát và lưu lượt bị ngắt.
3. Chốt manifest bất biến và dự toán thời gian từ pilot trước khi tạo tài nguyên. Không đưa cả sáu cặp vào workflow 55 phút nếu dự toán vượt giới hạn.
4. Chạy lab theo yêu cầu; xuất raw và xác nhận thu hồi EC2/EBS. Cụm CI một node chỉ hỗ trợ pilot, không thay cụm đánh giá nhiều node theo đề cương.

## Nguồn đối chiếu trong dự án

Workflow đã có `teastore-pair` và `pair_index` từ 0 đến 6. Mỗi lượt chỉ chạy một cặp theo lịch; giới hạn thực thi 30 phút trước khi xử lý lỗi/cleanup. Để trống PR number: đây là phép đo diagnostic, không phải PR gate. Chưa chạy cặp cloud. Bộ ghép `scripts/merge_paired_evidence.py --input GOI_1 --input GOI_2 --output THU_MUC_MOI` sao chép bằng chứng, từ chối trùng cặp hoặc khác hash định nghĩa và giữ biên nhận nguồn; không xác nhận tương đương môi trường. Sau ghép cần chạy bộ tổng hợp để kiểm tra nội dung từng cửa sổ. Không ghép dữ liệu hiệu chuẩn một baseline vào lịch cặp.

Sau hiệu chuẩn, runner hỗ trợ `--pair-index N` để chạy riêng một cặp trong lịch đã xác định (0 là cặp làm nóng). Manifest vẫn giữ toàn bộ thứ tự, đồng thời ghi `executionPairs` và `definitionSha256` của cấu hình/bundle/mã nguồn. Một cặp xong trả `measured-pair-diagnostic`, không trả trạng thái hoàn tất toàn pilot. Phải dùng output mới cho mỗi lượt; chưa có tự động ghép các gói AWS, và hash định nghĩa giống nhau không thay thế kiểm tra tính tương đương môi trường. Kiểm thử điều phối hiện có 5 ca đạt; chưa chạy cặp ghép thực trên cloud.

Đã thêm lựa chọn AWS `teastore-calibration`: đo đúng một baseline, không mutation và không công bố PR gate đạt. Để trống `pr_number`. Runner dành cho Linux/context lab tạm, phát timeout sau 30 phút để chuyển sang xử lý lỗi và dọn namespace; workflow vẫn giữ xuất bằng chứng và dọn EC2/EBS. Thời gian dọn nằm ngoài ngân sách tín hiệu này. Một mẫu hợp lệ được ghi `calibrationAccepted=true`, nhưng `benchmarkAccepted=false` và trạng thái Experiment vẫn `incomplete` vì chưa đủ ba baseline. Chưa chạy lượt hiệu chuẩn; các kiểm thử hiện tại chỉ kiểm tra điều phối và điều kiện chấp nhận.

Bộ tổng hợp bước đầu: `scripts/summarize_paired_experiment.py --input THU_MUC_PILOT --output TEP_JSON_MOI`. Kiểm tra hash đầu vào/mã nguồn và từng tệp quan sát bắt buộc, đối chiếu lại TAM/OAM, kiểm tra ba baseline và các cửa sổ trước/sau, loại lượt làm nóng, ghi từng cặp bị loại. Số probe và attempts trong summary phải trùng OAM. Kết quả là diagnostic; chưa xác nhận tính tương đương môi trường máy chủ, chưa có thống kê CPU/RAM. Thời gian lấy từ đồng hồ của runner, không được suy từ thời gian kết nối TCP.

Runner đã bổ sung `controller-resources.json` cho từng cửa sổ, kể cả khi lỗi: CPU user/system của riêng tiến trình điều phối và RSS tại đầu/cuối trên Linux procfs. RSS không phải giá trị đỉnh; không hỗ trợ hoặc đọc lỗi thì lưu null kèm lý do. Không bao gồm tiến trình kubectl, Pod thăm dò, ứng dụng hoặc dịch vụ cụm. Chưa có số đo tài nguyên từ lượt benchmark thực; bộ tổng hợp chưa dùng các giá trị này để kết luận tiết kiệm tài nguyên toàn hệ thống. Kiểm thử bộ thu và runner: 23 kiểm thử đạt.

Kiểm thử bộ tổng hợp dùng các bản sao dữ liệu lịch sử trong thư mục tạm, không phải lượt đo mới. Hồ sơ chuẩn bị TeaStore khi tổng hợp trả `no-complete-pairs`, đúng vì chưa chạy cụm. Không có số liệu speedup thực nghiệm được tạo từ kiểm thử này.

- `docs/runtime-planner-integration.md`: hợp đồng chọn quan hệ và runtime.
- `docs/sprint-6/ke-hoach-cloud-6-2.md`: điều kiện môi trường và nhãn.
- `docs/ket-qua-hai-cong-45544745976.md`: giới hạn bằng chứng remediation.
- `scripts/run_s4_experiment.py`, `src/netpolguard/experiments/runner.py`: điểm tích hợp cần bổ sung.


### Quy ước thống kê mô tả

Bộ tổng hợp ghi count, median, Q1, Q3 và IQR cho chi phí từng chiến lược và mức giảm theo cặp. Tứ phân vị dùng nội suy tuyến tính inclusive (`statistics.quantiles`, method=inclusive); IQR=Q3−Q1. Với ít hơn hai quan sát, Q1/Q3/IQR để null; không gán dữ liệu thiếu bằng 0. Đây là thống kê mô tả, không phải kiểm định ý nghĩa thống kê hoặc ước lượng p95. Chỉ đưa các cặp qua hậu kiểm vào tính toán; không thay đổi định nghĩa phép đo đang chạy.
