# Nhật ký lệnh và thao tác thực nghiệm

## Khởi chạy lượt ba 48559125805

Đã đẩy nguồn `7b9de2cd`, STS đúng project và kiểm kê EC2 theo tag CI không có máy pending/running/stopping/stopped. GET mười lượt workflow gần nhất đều completed, quyền môi trường không còn nhánh tạm; remote branch SHA khớp HEAD. POST quyền nhánh tạm nhận `70359821`, dispatch đúng một lần suite=teastore-remediation-under, pair_index=0, các trường PR/recovery để trống. Yêu cầu lưu `results/teastore-remediation-dispatch-20261210-03.json`.

GET xác nhận lượt `48559125805` in_progress, đúng commit nguồn; DescribeInstances theo tag Run=48559125805-1 xác nhận máy `i-0bfa82a14fdbee644` và ổ `vol-090efd67e7a99e8ec`. Đã lưu script đọc trạng thái/thu artifact theo đúng định danh lượt này, rồi chạy `python results/teastore-remediation-under-48559125805/observe.py`. Không khởi chạy lại lượt cũ; không gọi mô hình. Kết quả và cleanup tiếp tục theo dõi ở [báo cáo lượt ba](sprint-6/khac-phuc-teastore-luot-ba.md).

## Giảm chỉ mục phụ khi dựng lab

Sau lỗi bootstrap của lượt 48472572632, cập nhật `infra/aws/bootstrap-lab.sh`: tắt tải bản dịch, chỉ mục command-not-found (CNF) và siêu dữ liệu ứng dụng desktop (DEP-11) trong lệnh apt-get update. Giữ snapshot 20261203T000000Z, các kho/chỉ mục Packages, danh sách gói cài, kiểm tra chữ ký và giới hạn dựng cụm 20 phút. Ghi tham số vào bootstrap/apt-index-options.txt để xuất cùng bằng chứng. Tham khảo [apt.conf](https://manpages.debian.org/trixie/apt/apt.conf.5.en.html), phần Languages và IndexTargets.

Đã kiểm tra cú pháp bằng bash -n trong WSL. Lệnh thử định dạng indextargets ban đầu bị shell hiểu ký hiệu định dạng như lệnh; không tải/cài gói. Thay bằng script gọi subprocess với danh sách đối số, không qua shell: `python results/bootstrap-index-check-20261210/check.py`. Kết quả trên Ubuntu 22.04 cục bộ: 44 chỉ mục còn 14, toàn bộ 14 URI Packages giữ nguyên, chỉ còn loại Packages. Script chỉ đọc cấu hình/cache, không chạy update/install. Đây chưa chứng minh tốc độ hoặc lựa chọn chỉ mục của Ubuntu 24.04 trên AWS; cần kiểm tra nhật ký lượt thực mới. `python -m unittest tests.test_aws_ci_lab -q`: 14 kiểm thử đạt. Không đổi hoặc gộp lại cohort sáu cặp đã hoàn tất.

## Hậu kiểm và thu hồi lượt 48472572632

Sau khi GET workflow xác nhận completed, đã chạy `./results/teastore-remediation-under-48472572632/collect.ps1`: tải artifact lab `16366284019` và cleanup `16367516668`, kiểm tra đúng commit `1760e910`, giải nén vào thư mục mới và đối chiếu SHA-256/kích thước gói xuất thành công. `failure.json` ghi Bootstrap deadline exceeded; `bootstrap.log` ghi 80,7 MB chỉ mục tải trong 13 phút 54 giây rồi còn tải gói cài đặt. Không có kết quả runtime.

Đã gọi STS đúng project, DescribeInstances lọc instance-id `i-080fa9d3b66ce30f8` trả terminated; DescribeVolumes lọc volume-id `vol-0cc020c9663a75d42` trả `[]`, cùng profile netpolguard-team/vùng ap-southeast-2. Lưu kết quả mới `cleanup-independent.json`. GET xác minh tên rồi DELETE `/repos/hutusnov/KLTN/environments/aws-lab/deployment-branch-policies/70298693`; chỉ gỡ quyền nhánh feature/remediation-multiport, giữ main. [Báo cáo lượt hai](sprint-6/khac-phuc-teastore-luot-hai.md) đã cập nhật thất bại hạ tầng và thu hồi, không tính là bản vá thất bại.

## Tổng hợp tự động bằng chứng khắc phục TeaStore

Thêm `scripts/summarize_teastore_remediation.py`, chỉ đọc dữ liệu thô và ghi tệp dẫn xuất mới (từ chối ghi đè). Script ghi số Pod quan sát tách biệt số replica mong muốn/sẵn sàng; lấy cổng, ảnh, requests/limits, phiên bản nút và thống kê bốn pha. Lưu mã băm nguồn; verdict trong dữ liệu chỉ được chép lại, không tự chứng nhận kết quả khắc phục.

Đã chạy với `PYTHONPATH=src`:

```powershell
python -m unittest tests.test_teastore_remediation_summary -q
python scripts/summarize_teastore_remediation.py --input results/teastore-remediation-under-48202052495/lab/evidence/runtime/teastore-remediation-under --output results/teastore-remediation-under-48202052495/descriptive-summary-20261210.json
```

Hai kiểm thử đạt; lệnh tổng hợp mã thoát 0. Hậu kiểm tệp kết quả: nền 21 khớp, lỗi 20 khớp/1 thiếu quyền, mỗi pha 63 lần thử; thiếu cả báo cáo trước/sau bản vá nên `allFourRuntimeReportsQualified=false`, verdict runner/verifier null. Inventory có 10 Pod trong namespace, chưa có số Pod toàn cụm. Đây là xử lý lại bằng chứng cũ, không tăng số ca thực nghiệm.

## Bổ sung số đo cho các lượt khắc phục tiếp theo

Runner TeaStore ghi chênh lệch bộ đếm `os.times().children_user/children_system` trước/sau từng lệnh vào `commands[].childProcessResources`. Phạm vi là CPU của tiến trình con đã được hệ điều hành thu hồi; gồm công cụ cục bộ của lệnh nhưng không gồm Pod từ xa, tiến trình cha hoặc toàn máy. Khi một nhánh tiến trình còn chạy, số đo này không bao phủ nhánh đó. Chưa đo RAM; nền tảng ngoài Linux ghi unavailable/null, không ghi số 0 giả. Bổ sung `kubectl ... get pods -A -o json` sau khi ứng dụng sẵn sàng, trước thăm dò, để ghi số Pod toàn cụm ở đúng một thời điểm; đây không phải số Pod cực đại.

Đã chạy `python -m unittest tests.test_teastore_remediation_runner tests.test_aws_ci_lab -q` với `PYTHONPATH=src`: 18 kiểm thử đạt. Có ca kiểm tra chênh lệch CPU theo từng lệnh khi thất bại và trường hợp không hỗ trợ đo. Các dòng từ chối context/dừng lab là đầu ra kiểm thử giả lập, không phải thao tác lên lab thật. Thay đổi này không có trong nguồn `1760e910` của lượt đang chạy `48472572632`, không bổ sung ngược số đo cho dữ liệu cũ.

## Khởi chạy lại ca thiếu quyền — 10/12/2026

Sau `aws login --profile netpolguard-team`, STS xác nhận project `121378765151`. Trước dispatch, kiểm kê không có lab CI đang tồn tại; không khởi động lại lượt thất bại. GET các lượt workflow xác nhận không có lượt đang chạy, tạo quyền môi trường tạm `70298693` cho `feature/remediation-multiport`, POST dispatch đúng một lần với suite=teastore-remediation-under, pair_index=0, các trường PR/recovery trống. Lượt `48472572632` chạy nguồn `1760e9106bf750e46209d1cfd8926a906412385e`.

Kiểm tra sau dispatch xác nhận máy `i-080fa9d3b66ce30f8`, ổ `vol-0cc020c9663a75d42`, tag Run=48472572632-1. Script quan sát đã chạy: `python results/teastore-remediation-under-48472572632/observe.py`; mỗi lần ghi file mới theo CommandId, chỉ đọc trạng thái. Chi tiết cấu hình và tiến độ tại [báo cáo lượt hai](sprint-6/khac-phuc-teastore-luot-hai.md).

Đã chạy các lệnh hậu kiểm độc lập sau với cùng profile/vùng:

```powershell
aws sts get-caller-identity --profile netpolguard-team --region ap-southeast-2
aws ec2 describe-instances --profile netpolguard-team --region ap-southeast-2 --filters Name=instance-id,Values=i-06d2f5ad78f64a022 --query 'Reservations[].Instances[].{Id:InstanceId,State:State.Name}' --output json
aws ec2 describe-volumes --profile netpolguard-team --region ap-southeast-2 --filters Name=volume-id,Values=vol-00c0e51a73730f01b --query 'Volumes[].{Id:VolumeId,State:State}' --output json
```

Hai truy vấn tài nguyên trả `[]`, xác nhận máy/ổ lượt đầu không còn. Bản ghi `cleanup-independent-20261210.json` đã chuyển danh sách rỗng thành null do PowerShell; giữ nguyên và lưu lần kiểm tra mới `cleanup-independent-20261210-02.json` với cả raw JSON và mảng đúng. Không dùng null thay cho kết quả truy vấn.

## Hồi quy đầy đủ sau sửa thời hạn — 10/12/2026

Chạy `python -m unittest discover -s tests -q` với `PYTHONPATH=src`: 273 kiểm thử đạt, 19,650 giây, mã thoát 0. Đầu ra: `results/local-tests-remediation-budgets-20261210-01.txt`. Kiểm thử mới giải mã UserData thực sự từ yêu cầu provision giả lập, xác nhận timer 90/120 phút, Persistent=true, được bật, shutdown giữ trạng thái stop và ổ tự xóa khi terminate. Không gọi AWS trong kiểm thử. STS qua CLI profile netpolguard-team trả phiên hết hạn; chưa chạy lại lab.

## Đồng bộ thời hạn tầng AWS — 10/12/2026

Hai suite teastore-remediation-under/over dùng trần SSM 5.100 giây (85 phút), chờ kết quả 5.190 giây, workflow 110 phút và timer dừng EC2 sau 120 phút. Các suite còn lại giữ SSM 2.100 giây, workflow 55 phút và timer 90 phút. Trần mới dành chỗ cho hai probe tối đa 900 giây, verifier tối đa 2.100 giây, triển khai và kiểm tra; workflow còn khoảng thời gian cho xuất bằng chứng và cleanup. Không bắt buộc chạy hết trần: workflow vẫn thu hồi ngay sau khi xuất xong. Nếu xuất thất bại, máy dừng giữ EBS để phục hồi; không gọi đó là đã hết chi phí.

Chạy `python -m unittest tests.test_aws_ci_lab tests.test_teastore_remediation_runner -q`: 16 kiểm thử đạt. Chưa triển khai thay đổi hoặc mở lab; AWS MCP không được cung cấp trong phiên hiện tại. Cần hậu kiểm timer và toàn bộ thay đổi trước lần dispatch tiếp theo.

## Đồng bộ tài nguyên probe và thời hạn xác minh — 10/12/2026

Đã thêm `--probe-cpu-limit` vào CLI thăm dò và xác minh, giữ mặc định chung 100m. Runner TeaStore chọn 1000m và truyền cùng giá trị cho baseline, fault, verify-before và verify-after; vẫn giữ 21 quan hệ, 3 lần thử, timeout kết nối 2 giây. Cấu hình được ghi trong bằng chứng và báo cáo xác minh. Thời hạn lệnh verify ngoài tăng từ 900 lên 2100 giây để chứa hai lượt probe tối đa 900 giây cùng thao tác kiểm tra/phục hồi. Runner ghi `progress.json` sau từng lệnh hoàn tất, gồm argv, thời gian và mã thoát, để lưu tiến độ khi tầng ngoài bị ngắt.

Đã chạy `python -m unittest tests.test_runtime_dedicated tests.test_runtime_integration -q`: 32 đạt; sau khi nối verifier, chạy `python -m unittest tests.test_remediation tests.test_teastore_remediation_runner tests.test_runtime_dedicated -q`: 28 đạt. Đây là kiểm thử cục bộ, chưa chứng minh tăng tốc trên cụm. **Chưa chạy lại AWS:** giới hạn SSM/workflow và cơ chế dừng dự phòng còn cần đồng bộ trước lượt tiếp theo.

## Hậu kiểm lượt khắc phục TeaStore đầu tiên — 10/12/2026

GET run `48202052495`: completed/failure. Tải artifact lab `16238499472`, cleanup `16238704270` bằng REST, Expand-Archive vào thư mục mới `results/teastore-remediation-under-48202052495`; Get-FileHash gói evidence.tar.gz khớp export-verified.json. Đọc ssm-runtime.json xác nhận ExecutionTimedOut sau 35 phút. Đọc report.json của baseline/fault và proposal.json; chưa có verified/verification.json. Lần đọc verification.json ở cấp runner trả file không tồn tại, không coi là lỗi tải gói. GET kiểm tra tên rồi DELETE quyền nhánh `70123542` thành công. [Báo cáo](sprint-6/khac-phuc-teastore-luot-dau.md) ghi rõ phần đã đạt và chưa xác minh. Chưa mở lượt chạy mới.

## Khởi chạy xác minh khắc phục thiếu quyền TeaStore — 09/12/2026

Sau đăng nhập lại, STS xác nhận project `121378765151`. DescribeInstances theo tag Project=NetPolGuard, Environment=github-ci trả rỗng; DescribeVolumes lọc ổ cặp 6 trả rỗng lúc 01:06:45 UTC. Biên nhận độc lập lưu `results/teastore-locked-pair-6-48097466022/cleanup-independent.json`; điểm chờ kiểm kê cặp 6 đã được giải quyết.

GET mười lượt workflow gần nhất đều completed; quyền triển khai chỉ còn main. Đã tạo quyền nhánh tạm `70123542`, dispatch đúng một lần với ref=feature/remediation-multiport, suite=teastore-remediation-under, pair_index=0, các trường PR/recovery để trống. Lượt [48202052495](https://github.com/hutusnov/KLTN/actions/runs/48202052495), nguồn `ac91b4c15f8725688372c651d02485cc5a2c2db9`, đã xác nhận in_progress. Chưa có kết quả khắc phục; phải tải bằng chứng, kiểm tra cleanup và gỡ quyền tạm sau lượt này. Không chạy mô hình hoặc tự động hợp nhất bản vá.

## Hoàn tất bộ tổng hợp sáu cặp

Tiến trình tổng hợp đã kết thúc mã 0; `results/teastore-locked-pairs-1-6-summary-20261209-01.json` chấp nhận đủ sáu cặp, `excluded=[]`, loại lượt làm nóng. Đã đọc thống kê count/median/Q1/Q3/IQR và ghi [báo cáo tổng hợp](sprint-6/tong-hop-sau-cap-teastore.md). Không chạy lại phép đo. Kiểm tra kết nối MCP riêng chỉ gọi initialize/tools-list, không thao tác AWS; chưa nhận được danh sách công cụ sử dụng được.

## Hậu kiểm cặp 6 và gộp sáu cặp — 09/12/2026

GET workflow `48097466022`: completed/success. Đã tải artifact lab `16188350593` và cleanup `16187971429`, giải nén vào `results/teastore-locked-pair-6-48097466022`. `Get-FileHash .../lab/evidence.tar.gz -Algorithm SHA256` khớp biên nhận. GET xác minh tên quyền nhánh tạm `70060746`, sau đó DELETE quyền này thành công.

Với `PYTHONPATH=src` và Python ở mục 5, đã chạy `python scripts/summarize_paired_experiment.py --input results/teastore-locked-pair-6-48097466022/lab/evidence/runtime/teastore-pair --output results/teastore-locked-pair-6-48097466022/paired-summary.json`: mã thoát 0, chấp nhận cặp 6.

Đã chạy `scripts/merge_paired_evidence.py` với bảy tham số `--input` lần lượt trỏ tới `lab/evidence/runtime/teastore-pair` của các thư mục làm nóng `47402106454`, cặp 1 `47471042379`, cặp 2 `47551567089`, cặp 3 `47651770782`, cặp 4 `47855627374`, cặp 5 `48036023099`, cặp 6 `48097466022` (tiền tố `results/teastore-locked-warmup-` hoặc `results/teastore-locked-pair-N-`). `--output results/teastore-locked-pairs-1-6-merged-20261209-01`: mã thoát 0, 14 bản ghi môi trường khớp. Không ghi đè nguồn.

Đã khởi chạy `python scripts/summarize_paired_experiment.py --input results/teastore-locked-pairs-1-6-merged-20261209-01 --output results/teastore-locked-pairs-1-6-summary-20261209-01.json`; đang xử lý tại thời điểm ghi. Báo cáo riêng: [cặp 6](sprint-6/ket-qua-cap-6-moi-truong-khoa.md). Biên nhận workflow xác nhận terminated, nhưng kiểm kê AWS độc lập chưa thực hiện được do MCP trả `Unknown tool`.

## Kiểm thử cục bộ trước lượt khắc phục TeaStore — 08/12/2026

Tại commit `ca7cc7c67258f90f9556db5ebd06f45c7fcd1c5c`, đã đặt `PYTHONPATH=src` và chạy `python -m unittest discover -s tests -v` bằng môi trường Python ở mục 5. Kết quả: **271 kiểm thử đạt**, 12,017 giây, mã thoát 0. Toàn bộ đầu ra lưu tại `results/local-tests-before-teastore-remediation-20261208-01.txt`. Đây là kiểm thử cục bộ; không thay thế xác minh bản vá trên Kubernetes. Những dòng JSON báo rejected/failed trong đầu ra thuộc các ca kiểm thử từ chối có chủ đích; kết luận của unittest là `OK`.

Trong cùng thời gian, đã xác minh STS đúng project và tag máy cặp 6 trước khi gửi lệnh chỉ đọc qua SSM (`9bfd2454-3f9a-4bfc-b8ec-c96e18d78927`). Lệnh đọc `pair-06/full-matrix/raw/**/report.json`, `progress.json`, `pilot.json` dưới `/opt/netpolguard-lab/runtime/teastore-pair`: ba baseline full-matrix đều khớp 21/21; change-aware đã passed; toàn lượt vẫn running. Chưa coi cặp 6 hoàn tất hoặc lab đã thu hồi.

## Bổ sung thống kê mô tả sau hậu kiểm

Đã bổ sung count/median/Q1/Q3/IQR vào `scripts/summarize_paired_experiment.py`, dùng tứ phân vị inclusive, không suy ý nghĩa thống kê. Đã chạy `python -m unittest tests.test_paired_distribution tests.test_paired_summary -q`: 7 kiểm thử đạt. Chưa ghi đè các summary đã lưu; bộ tổng hợp sáu cặp sẽ ghi tệp mới sau khi cặp 6 qua hậu kiểm. Không sửa mã thăm dò hoặc định nghĩa thực nghiệm.

## Tích hợp suite khắc phục TeaStore — kiểm thử cục bộ

Đã thêm `teastore-remediation-under` và `teastore-remediation-over`, chưa dispatch. Chạy `python -m unittest tests.test_aws_ci_lab tests.test_teastore_remediation_fixture tests.test_teastore_remediation_runner -q`: 18 kiểm thử đạt; `python -m unittest tests.test_calibration -q`: 3 đạt. Dùng PyYAML đọc workflow và xác nhận cả hai lựa chọn suite có trong workflow_dispatch. Đây là kiểm thử giả lập, không gọi AWS. Chi tiết tại báo cáo chuẩn bị khắc phục TeaStore.

Kiểm kê cặp 6 xác nhận máy `i-0f0c8713532ad49b6` running, ổ `vol-0d609ee682e2f2172`, DeleteOnTermination=true; chưa có biên nhận cleanup ở thời điểm ghi. Không mở lab xác minh bản vá song song với lượt đo.

## Khởi chạy cặp 6 — 08/12/2026

Sau khi hậu kiểm và thu hồi cặp 5, đã gọi STS xác nhận project `121378765151`, kiểm kê EC2 theo tag lab CI không có máy pending/running/stopping/stopped. GET các lượt workflow gần nhất đều completed; diff mã đo/src/bundle/bootstrap/requirements so với nguồn cặp 5 không có thay đổi.

Đã tạo quyền nhánh tạm `70060746`, POST dispatch một lần với ref=feature/remediation-multiport, suite=teastore-pair, pair_index=6, các trường PR/recovery để trống. Lượt `48097466022`, nguồn `b7174887f2fb6d8188db04a79710b3748de8caa6`, đã xác nhận in_progress. Chưa có kết quả hoặc cleanup; phải hậu kiểm artifact, thu hồi lab và gỡ quyền tạm sau lượt này.

## Hậu kiểm cặp 5 — 08/12/2026

GET workflow `48036023099`: completed/success. Đã tải artifact lab `16160650552`, cleanup `16159907154` bằng REST như mục 4 và giải nén vào `results/teastore-locked-pair-5-48036023099`. `Get-FileHash .../lab/evidence.tar.gz -Algorithm SHA256` khớp biên nhận.

Đã chạy `python scripts/summarize_paired_experiment.py --input results/teastore-locked-pair-5-48036023099/lab/evidence/runtime/teastore-pair --output results/teastore-locked-pair-5-48036023099/paired-summary.json` với PYTHONPATH=src và Python ở mục 5: mã thoát 0, chấp nhận cặp 5. `runtime_environment_review` trên làm nóng và cặp 1–5: 12 bản ghi khớp, không thiếu; lưu `environment-review.json`. Đã đọc controller-resources.json và report.json từng chiến lược, không lấy requests/limits làm tiêu thụ.

STS xác nhận project đúng; DescribeInstances/DescribeVolumes trả rỗng cho máy/ổ cặp 5. Lần xử lý đầu giả định Reservations có phần tử nên phát sinh IndexError; đã sửa phần đọc danh sách và gọi lại, kết quả lưu `cleanup-independent.json`. Đây là lỗi xử lý kết quả kiểm kê, không phải lỗi thực nghiệm. Đã GET xác minh tên rồi DELETE quyền nhánh tạm `70016063`. Báo cáo: [cặp 5](sprint-6/ket-qua-cap-5-moi-truong-khoa.md).

## Cách đọc

Thư mục thực hiện: `D:\STUDY\KLTN\tmp\reconcile-main`, nhánh `feature/remediation-multiport`. Nhật ký này tổng hợp lại các thao tác đã quan sát trong phiên làm việc; không phải bản ghi shell đầy đủ từ đầu dự án. Không suy rằng mọi lệnh hướng dẫn trong tài liệu khác đều đã được chạy.

Không lưu token GitHub, khóa AWS, URL đăng nhập tạm hoặc kubeconfig. `$headers` trong ví dụ REST là biến xác thực đã có trong phiên, cố ý không ghi giá trị. Lệnh tạo lab có tính phí: các đoạn bên dưới ghi lịch sử, không phải yêu cầu chạy lại toàn bộ.

## 1. Script nào làm việc gì?

| Tệp trong repo | Vai trò | Bằng chứng sử dụng |
|---|---|---|
| `.github/workflows/aws-runtime-lab.yml` | Nhận suite/pair_index, xác thực AWS, điều phối lab, tải artifact và cleanup | Các lượt trong bảng dưới |
| `scripts/aws_ci_lab.py` | Tạo EC2, chuyển mã nguồn, gọi SSM, xuất dữ liệu và quản lý thu hồi | Workflow và cleanup.json |
| `infra/aws/bootstrap-lab.sh` | Cài gói từ snapshot, dựng kind/Kubernetes/Cilium | bootstrap.log, nodes.json, ubuntu-snapshot.txt |
| `scripts/run_teastore_pair.py` | Chạy đúng một cặp theo lịch; giới hạn đo 30 phút | pilot.json, manifest.json |
| `scripts/run_paired_experiment.py` | Khóa đầu vào, lịch chiến lược, điều phối baseline/lỗi/khôi phục | manifest.json, progress.json |
| `scripts/summarize_paired_experiment.py` | Hậu kiểm hash, môi trường, baseline, TAM/OAM; tổng hợp số đo | paired-summary.json |
| `scripts/merge_paired_evidence.py` → `runtime_environment_review` | So sánh bản ghi môi trường sau kiểm tra hash | environment-review.json; không đồng nghĩa đã ghép toàn bộ dữ liệu |

## 2. Các lượt đã khởi chạy

Tất cả dùng workflow `aws-runtime-lab.yml`, suite `teastore-pair`; để trống `pr_number`, `expected_head_sha`, `recovery_run`. Không dùng kết quả diagnostic làm PR gate.

| pair_index | GitHub run | Commit nguồn thực nghiệm | Trạng thái đã kiểm tra |
|---:|---|---|---|
| 0 | 47402106454 | 770a4cc55fc0b0c8d28d7bf1cd8a7bab08a50a87 | Làm nóng, loại khỏi thống kê |
| 1 | 47471042379 | e1bfde9f3d367f3aa6e3bd75be3263e8cf33ee23 | Đã hậu kiểm, cleanup thành công |
| 2 | 47551567089 | a8eeae98ed9251c7a702c7f523e5dce29a559769 | Đã hậu kiểm, cleanup thành công |
| 3 | 47651770782 | 553e57ede86001c07044388e3ad790e468887080 | Đã hậu kiểm, cleanup thành công |
| 4 | 47855627374 | 93a1c1b334ff4d7360b2a96efe16d6163411d3ed | Đã hậu kiểm, cleanup workflow thành công; xem mục 9 |

Lệnh REST đã dùng để khởi chạy cặp 4 (biến xác thực được lược bỏ):

```powershell
Invoke-RestMethod -Method Post -Headers $headers -ContentType 'application/json' `
  -Uri 'https://api.github.com/repos/hutusnov/KLTN/actions/workflows/aws-runtime-lab.yml/dispatches' `
  -Body '{"ref":"feature/remediation-multiport","inputs":{"suite":"teastore-pair","pair_index":"4","pr_number":"","expected_head_sha":"","recovery_run":""}}'
```

Các lượt trước dùng cùng cấu trúc, thay pair_index theo bảng. Lịch trong manifest quyết định thứ tự hai chiến lược, không chọn lại thứ tự sau khi thấy kết quả.

## 3. Đăng nhập, xác minh và kiểm kê AWS đã thực hiện

```powershell
aws login --profile netpolguard-team
aws sts get-caller-identity --profile netpolguard-team --region ap-southeast-2 --output json
```

Chỉ tiếp tục khi project là `121378765151`. Phiên hết hạn được đăng nhập lại; không đổi sang profile cũ. Sau khi AWS MCP khả dụng, kiểm kê chuyển sang API qua MCP, ví dụ đã chạy:

```python
identity = await call_boto3(service_name='sts', operation_name='GetCallerIdentity',
                          region_name='ap-southeast-2')
assert identity['Account'] == '121378765151'
r = await call_boto3(service_name='ec2', operation_name='DescribeInstances',
    region_name='ap-southeast-2', params={'Filters': [
        {'Name': 'tag:Project', 'Values': ['NetPolGuard']},
        {'Name': 'tag:Environment', 'Values': ['github-ci']},
        {'Name': 'instance-state-name', 'Values': ['pending','running','stopping','stopped']}]})
```

Trước cặp 4, kết quả kiểm kê lab là rỗng; DescribeVolumes lọc `vol-0c0926f650d67ec97` cũng rỗng. Cặp 4 sau đó có máy `i-052dcdb8d44621760` Running. Đây là phạm vi lab gắn tag, không phải tuyên bố toàn project không phát sinh chi phí.

## 4. Theo dõi và tải bằng chứng đã thực hiện

Các REST endpoint đã gọi bằng GET:

```text
/repos/hutusnov/KLTN/actions/runs/{run_id}
/repos/hutusnov/KLTN/actions/runs/{run_id}/jobs
/repos/hutusnov/KLTN/actions/runs/{run_id}/artifacts
/repos/hutusnov/KLTN/actions/artifacts/{artifact_id}/zip
```

ZIP được tải bằng `Invoke-WebRequest`, giải nén bằng `Expand-Archive` vào thư mục kết quả mới. Không ghi đè raw. Các artifact cặp 3: lab `15990575233`, cleanup `15989488991`.

Các lệnh đọc trên EC2 qua SSM đã dùng trong quá trình theo dõi:

```bash
cat /opt/netpolguard-lab/bootstrap-status
tail -n 4 /var/log/netpolguard/bootstrap.log
tail -n 8 /opt/netpolguard-lab/runtime.log
kubectl --kubeconfig /root/.kube/netpolguard-aws get pods -n kltn-s4-teastore --no-headers
pgrep -af run_teastore_pair.py
```

Đã đọc thêm `manifest.json`, `progress.json`, `pilot.json` và các `raw/**/report.json` bằng Python, chỉ in hash định nghĩa, cặp được chọn và summary. Inventory Pod hệ thống cặp 2 được lưu tại `results/teastore-pair-2-system-inventory-20261206-01.json`. Lần đầu tải JSON đầy đủ qua SSM bị cắt đầu ra, parse thất bại; lần sau rút gọn trên máy từ xa trước khi trả về, không sửa dữ liệu phép đo.

## 5. Hậu kiểm cặp 1–3 đã thực hiện

Đường dẫn Python đã dùng:
`C:\Users\CHT\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\netpolguard-test-env\Scripts\python.exe`.

Ví dụ lệnh đã chạy cho cặp 3:

```powershell
$env:PYTHONPATH = 'src'
& 'C:\Users\CHT\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\netpolguard-test-env\Scripts\python.exe' `
  scripts/summarize_paired_experiment.py `
  --input results/teastore-locked-pair-3-47651770782/lab/evidence/runtime/teastore-pair `
  --output results/teastore-locked-pair-3-47651770782/paired-summary.json
```

Cặp 1–2 chạy cùng script với thư mục tương ứng. Script mở output bằng chế độ tạo mới: chạy lại cần tên output mới. Không xóa báo cáo cũ để vượt điều kiện này.

| Cặp | Thư mục trong results | Full / change (giây) | Probe mỗi bên |
|---:|---|---:|---:|
| 1 | teastore-locked-pair-1-47471042379 | 96,826562 / 96,611629 | 21 |
| 2 | teastore-locked-pair-2-47551567089 | 99,599205 / 99,805475 | 21 |
| 3 | teastore-locked-pair-3-47651770782 | 102,865027 / 102,589850 | 21 |

Đã tính SHA-256 `lab/evidence.tar.gz` bằng hashlib/Get-FileHash và so với `export-verified.json`; các gói khớp. Đã gọi `runtime_environment_review` cho làm nóng và cặp 1–3: 8 bản ghi khớp, không thiếu; biên nhận ở thư mục cặp 3. Không suy tính tương đương tài nguyên máy chủ từ việc Python/thư viện khớp.

## 6. Thu hồi và quyền nhánh

Workflow xuất artifact trước cleanup; đọc `cleanup/cleanup.json` và trạng thái bước cleanup để xác nhận. Cặp 1–3 đã có biên nhận exported=true và terminated. Kiểm kê độc lập cặp 3 trước cặp 4 xác nhận ổ đĩa không còn.

Đã tạo/xóa deployment branch policy qua REST `/environments/aws-lab/deployment-branch-policies`: cặp 1 `69585801`, cặp 2 `69662789`, cặp 3 `69744996` đã xóa. Cặp 4 dùng `69900667`, đang giữ trong thời gian lượt chạy; phải gỡ sau khi xử lý kết quả và cleanup. Chính sách nhánh main không bị xóa.

## 7. Quy tắc ghi từ các bước tiếp theo

Sau mỗi phần việc, bổ sung: mục đích → lệnh/script và tham số → trạng thái trả về → đường dẫn bằng chứng → giới hạn kết luận. Lỗi và lần thử lại cũng phải ghi khi ảnh hưởng kết quả. Chỉ ghi thao tác thực sự đã làm; lệnh đề xuất chưa chạy phải được đánh dấu rõ. Không cần ghi riêng từng lần polling không thay đổi trạng thái.

## 8. Quan sát cặp 4 lúc 16:02 UTC ngày 07/12/2026

Mục đích: kiểm tra phép đo change-aware và kết quả khôi phục trên máy lab. Lệnh đọc qua SSM `5e4b9b40-f96e-4523-bece-5b648784766a` trả về `Success`:

```python
import pathlib, json, datetime
print(datetime.datetime.now(datetime.timezone.utc).isoformat())
r = pathlib.Path('/opt/netpolguard-lab/runtime/teastore-pair')
for p in sorted(r.glob('pair-04/change-aware/raw/**/report.json')):
    d = json.loads(p.read_text())
    print(str(p.relative_to(r)), d.get('summary'))
for n in ['progress.json', 'pilot.json']:
    p = r / n
    if p.exists():
        print(n, p.read_text())
```

Bản ghi nguyên lệnh và đầu ra đã lưu tại `results/pair-4-observation-5e4b9b40.json`. Ba lượt baseline, lượt trước gây lỗi và lượt khôi phục đều có 21/21 quan hệ khớp. Lượt gây lỗi có 20 khớp, 1 thiếu quyền, không có quan hệ thiếu dữ liệu hoặc chưa kết luận. `pilot.json` ghi cả hai chiến lược passed, measurementUsable=true; mainEvaluationEligible=false.

Đây là quan sát trực tiếp, chưa thay thế hậu kiểm artifact: lần GET GitHub tiếp theo vẫn trả `in_progress`, chưa có artifact. Chưa xác nhận xuất dữ liệu và thu hồi cặp 4; không ghi cặp này hoàn tất hoặc tuyên bố đã dọn lab.

## 9. Hậu kiểm cặp 4 ngày 08/12/2026

Trạng thái mục 8 là lịch sử. Lần kiểm tra sau xác nhận workflow completed/success, có artifact lab `16079654126` và cleanup `16078594132`. Đã tải ZIP qua các endpoint mục 4 và giải nén vào thư mục mới `results/teastore-locked-pair-4-47855627374/{lab,cleanup}` bằng `Expand-Archive`. `Get-FileHash results/teastore-locked-pair-4-47855627374/lab/evidence.tar.gz -Algorithm SHA256` khớp `export-verified.json` (6.185.203 byte, 516 phần chuyển qua SSM).

Lệnh hậu kiểm đã chạy, mã thoát 0 (Python dùng đường dẫn đầy đủ tại mục 5):

```powershell
$env:PYTHONPATH = 'src'
python scripts/summarize_paired_experiment.py `
  --input results/teastore-locked-pair-4-47855627374/lab/evidence/runtime/teastore-pair `
  --output results/teastore-locked-pair-4-47855627374/paired-summary.json
```

Đã gọi `runtime_environment_review` với các đường dẫn tuyệt đối tới artifact làm nóng và cặp 1–4, cùng manifest tương ứng. Kết quả `matching-records`, 10 bản ghi, không thiếu; lưu mới thành `environment-review.json` trong thư mục cặp 4. Đã đọc `controller-resources.json`, `report.json` và `pilot.json` để đối chiếu chi phí, kết nối và thời điểm; không chạy lại thực nghiệm.

Đã GET rồi DELETE `/repos/hutusnov/KLTN/environments/aws-lab/deployment-branch-policies/69900667`, chỉ xóa sau khi tên trả về đúng `feature/remediation-multiport`. Biên nhận cleanup ghi exported=true và terminated. Kiểm kê độc lập thử gọi STS/DescribeInstances/DescribeVolumes qua công cụ AWS trả lỗi `Unknown tool`, lặp lại vẫn lỗi; chưa có kết quả độc lập để khẳng định ổ đĩa đã biến mất. Không dùng lỗi công cụ để kết luận lab còn chạy hoặc khởi chạy lại lab.

Kết quả chi tiết: [báo cáo cặp 4](sprint-6/ket-qua-cap-4-moi-truong-khoa.md). Đã sửa phần mở đầu báo cáo tổng hợp từ số liệu cũ sang 4/6 cặp hậu kiểm. `git diff --check` không báo lỗi khoảng trắng; không chạy lại kiểm thử phần mềm vì lần này chỉ cập nhật tài liệu.

## 10. Ghép bằng chứng cục bộ ngày 08/12/2026

Kiểm tra lại công cụ AWS tìm tài liệu vẫn trả `Unknown tool`; chưa mở lab cặp 5. Đã chạy lệnh ghép sau bằng Python ở mục 5, mã thoát 0:

```powershell
$env:PYTHONPATH = 'src'
python scripts/merge_paired_evidence.py `
  --input results/teastore-locked-warmup-47402106454/lab/evidence/runtime/teastore-pair `
  --input results/teastore-locked-pair-1-47471042379/lab/evidence/runtime/teastore-pair `
  --input results/teastore-locked-pair-2-47551567089/lab/evidence/runtime/teastore-pair `
  --input results/teastore-locked-pair-3-47651770782/lab/evidence/runtime/teastore-pair `
  --input results/teastore-locked-pair-4-47855627374/lab/evidence/runtime/teastore-pair `
  --output results/teastore-locked-pairs-1-4-merged-20261208-01
python scripts/summarize_paired_experiment.py `
  --input results/teastore-locked-pairs-1-4-merged-20261208-01 `
  --output results/teastore-locked-pairs-1-4-summary-20261208-01.json
```

Lệnh tổng hợp thứ hai kiểm tra lại hash và quan sát từng cửa sổ; không tạo phép đo mới. Bộ ghép lưu `merge.json` và các `source-receipts`, dữ liệu gốc không bị ghi đè. Bảng đọc nhanh: [tổng hợp tạm bốn cặp](sprint-6/tong-hop-tam-bon-cap-teastore.md).

Lệnh tổng hợp đã kết thúc mã 0: chấp nhận các cặp 1–4, chỉ thiếu 5–6; mainEvaluationEligible=false. Trung vị mức giảm thời gian theo cặp 0,24474518004153345%, giảm probe/lần thử 0%. Đây là hậu kiểm dữ liệu đã có, không tăng số lần thực nghiệm.

## 11. Kết nối lại và khởi chạy cặp 5 ngày 08/12/2026

Chẩn đoán khởi động kết nối xác định refresh token AWS hết hạn. Đã đăng nhập lại bằng `aws login --profile netpolguard-team`, xác nhận STS thuộc project `121378765151`. Sau khi nạp lại công cụ, đã gọi STS, DescribeInstances với tag Project=NetPolGuard, Environment=github-ci và trạng thái pending/running/stopping/stopped: không có lab. DescribeVolumes lọc volume-id `vol-0f51ffe67e54eefbd` trả danh sách rỗng, bổ sung kiểm kê độc lập cho cleanup cặp 4.

Đã kiểm tra các lượt workflow trước đều completed, chỉ còn quyền môi trường của main. `git diff 93a1c1b334ff4d7360b2a96efe16d6163411d3ed HEAD --stat -- src scripts infra benchmarks .github` không có thay đổi mã thực nghiệm.

Đã POST quyền nhánh tạm `feature/remediation-multiport`, nhận ID `70016063`; sau đó POST dispatch workflow với suite=teastore-pair, pair_index=5, ref=feature/remediation-multiport; pr_number/expected_head_sha/recovery_run để trống như mục 2. Chỉ gửi một lần. Lượt mới `48036023099`, nguồn `2a84dd8cec1e1d6a59d9b5cf39b88e142969182b`, đã xác nhận in_progress. Chưa có kết quả cuối; phải xuất bằng chứng, hậu kiểm, xác nhận cleanup và gỡ quyền nhánh tạm sau lượt này.

Đã kiểm kê máy cặp 5: `i-0d8d02677c3bb5f90`, ổ `vol-062db53a14acce478`, DeleteOnTermination=true. Máy running khi kiểm tra; không coi cấu hình tự xóa là bằng chứng đã thu hồi.

## 12. Chuẩn bị khắc phục TeaStore trong lúc chờ cặp 5

Đã chạy `results/teastore-remediation-preparation-20261208-01/prepare.py`, sau đó CLI `netpolguard.remediation auto` và `request`, cùng TAM/OAM thực cặp 4 và chính sách lỗi tái tạo đã kiểm tra hash. Cả ba mã thoát 0. Đường dẫn, tham số đầy đủ và kết quả ở [chuẩn bị khắc phục TeaStore](sprint-6/chuan-bi-khac-phuc-teastore.md). Đã lưu script, stdout, exit code, hash đầu vào, bản vá và yêu cầu mô hình. Không gọi mô hình hoặc Kubernetes; không can thiệp lab đang đo.

Tiếp theo đã chạy `scripts/prepare_teastore_remediation.py` từ bundle đóng băng cặp 4, namespace `npg-remediation-teastore`, đầu ra `results/teastore-remediation-sandbox-20261208-01`; mã thoát 0. `python -m unittest tests.test_teastore_remediation_fixture -v`: 2 kiểm thử đạt. Lệnh đầy đủ được lưu trong cùng báo cáo chuẩn bị; đây là tạo fixture cục bộ, không phải kết quả xác minh runtime.

Đã thêm runner `scripts/run_teastore_remediation.py` và chạy `python -m unittest tests.test_teastore_remediation_fixture tests.test_teastore_remediation_runner -v`, rồi `-q` sau khi bổ sung ghi lỗi lệnh và kiểm kê thành phần cụm: 5 kiểm thử đạt mỗi lần. Thông báo context bị từ chối trong đầu ra là ca kiểm thử âm dự kiến, không phải lỗi của phép đo AWS. Runner mới chưa được chạy trên cụm; câu lệnh hướng dẫn trong báo cáo được đánh dấu chưa chạy.

### Hậu kiểm lượt khắc phục TeaStore 48559125805

- Chạy `results/teastore-remediation-under-48559125805/collect.ps1` để tải artifact và đối chiếu mã băm gói bằng chứng.
- Chạy `python scripts/summarize_teastore_remediation.py --input results/teastore-remediation-under-48559125805/lab/evidence/runtime/teastore-remediation-under --output results/teastore-remediation-under-48559125805/descriptive-summary.json` để tổng hợp bốn pha; không thay đổi dữ liệu gốc.
- Kiểm tra kết quả xác minh: sửa được r010, sau sửa 21/21 quan hệ khớp; không có sai lệch mới trong TAM. Đây là ca phát triển của phương pháp theo quy tắc.
- Gỡ quyền nhánh tạm GitHub environment có ID 70359821 sau khi workflow kết thúc.
- Phiên AWS hết hạn ở lần hậu kiểm đầu. Sau `aws login --profile netpolguard-team`, chạy `aws sts get-caller-identity --profile netpolguard-team --region ap-southeast-2`, xác nhận project 121378765151.
- Chạy `aws ec2 describe-instances --filters Name=instance-id,Values=i-0bfa82a14fdbee644 --profile netpolguard-team --region ap-southeast-2 --output json` và `aws ec2 describe-volumes --filters Name=volume-id,Values=vol-090efd67e7a99e8ec --profile netpolguard-team --region ap-southeast-2 --output json`. Cả hai không còn tài nguyên đích; biên nhận độc lập tại `results/teastore-remediation-under-48559125805/cleanup-independent.json`.
- Đối chiếu Chương 1 báo cáo NT505 và đề cương: ưu tiên RQ1/RQ2; RQ3 so sánh mô hình với quy tắc, không mở rộng sang huấn luyện hay vận hành tác nhân tự động. Không chỉnh nội dung hoặc định dạng Word trong lần kiểm tra này.

### Gói rà soát nhãn bộ mở rộng v2

- Tạo bundle mới bằng `python scripts/prepare_extended_candidates.py --source benchmarks/applications/teastore/generated --output benchmarks/extended-candidates-v2/teastore` và lệnh tương ứng cho `online-boutique`; không khôi phục hoặc thay thế bằng chứng tháng 11.
- Chạy `python -m unittest discover -s tests -p test_extended_candidates.py -v`: hai kiểm thử đạt.
- Chạy `python -m unittest discover -s tests -p test_candidate_review.py -v`: kiểm thử tách nhãn, phiếu trống, mã băm và chống ghi đè đạt.
- Chạy `python scripts/prepare_candidate_review.py --source benchmarks/extended-candidates-v2 --output results/extended-v2-review-20261210-01`. Dùng `PYTHONPATH=src` trong các lệnh Python.
- Gói gồm 18 cấu hình sau biến đổi, đầu vào của hai ứng dụng, bốn phiếu trống (hai người × hai ứng dụng), bảng nhãn riêng và mã băm. Chưa có người rà soát hoặc quyết định chấp nhận. Không gọi AWS/Kubernetes.
