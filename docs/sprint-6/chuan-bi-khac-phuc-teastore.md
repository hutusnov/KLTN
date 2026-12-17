# Chuẩn bị khắc phục ca lỗi TeaStore

Ngày 08/12/2026, đã dùng dữ liệu thực của cặp 4, lượt `47855627374`, để thử luồng ưu tiên quy tắc trên ứng dụng TeaStore. Đây là bước chuẩn bị cục bộ, không phải thực nghiệm xác minh bản vá trên Kubernetes.

## Đầu vào và thao tác

Nguồn: `results/teastore-locked-pair-4-47855627374/lab/evidence/runtime/teastore-pair/pair-04/full-matrix/`. TAM/OAM/report lấy nguyên từ cửa sổ mutant của ca `peer-mismatch`; mục tiêu r010, webui → auth TCP/8080, quan sát thiếu quyền. Chính sách lỗi được tái tạo từ baseline và mutation đã khóa bằng `compile_mutant`, kiểm tra hash baseline, TAM và kết quả mutation trước khi chọn `app-teastore-auth`. Không tự viết lại nhãn sau khi xem kết quả.

Script và biên nhận tại `results/teastore-remediation-preparation-20261208-01/prepare.py` và `preparation.json`; biên nhận ghi nguồn cùng SHA-256 từng đầu vào. Các lệnh thực tế chạy từ thư mục repo, dùng Python đã ghi trong nhật ký lệnh:

```powershell
$env:PYTHONPATH = 'src'
python results/teastore-remediation-preparation-20261208-01/prepare.py
$r = 'results/teastore-remediation-preparation-20261208-01'
python -m netpolguard.remediation auto --tam "$r/inputs/tam.json" --oam "$r/inputs/oam.json" --policy "$r/inputs/policy.json" --relation r010 --output "$r/rule-first"
python -m netpolguard.remediation request --tam "$r/inputs/tam.json" --oam "$r/inputs/oam.json" --policy "$r/inputs/policy.json" --relation r010 --output "$r/model-request"
```

## Kết quả và giới hạn

Các lệnh kết thúc mã 0. `rule-first/selection.json` ghi selected=rule, modelInvoked=false. Bản vá giữ bộ chọn đích auth, thêm một ingress cho nguồn có nhãn app=teastore và run=teastore-webui trên TCP/8080; quy tắc cũ trỏ tới nhãn nonexistent vẫn được giữ. Không tuyên bố bản vá tương đương toàn bộ chính sách baseline; mục tiêu là khôi phục yêu cầu khai báo trong TAM và phải kiểm chứng lại.

`model-request/request.json` chỉ là dữ liệu yêu cầu cho phương án mô hình, chưa gọi API hoặc mô hình cục bộ. Không có phí suy luận được phát sinh bởi hai lệnh trên; không suy rằng tổng chi phí vận hành bằng 0. Không đo thời gian đề xuất hoặc CPU/RAM ở lượt chuẩn bị này.

Bản vá giữ verificationStatus=not-run, humanReviewRequired=true. Cần triển khai đúng nền TeaStore vào môi trường riêng, tái hiện lỗi, kiểm tra Kubernetes chấp nhận bản vá, chạy full-matrix đủ 21 quan hệ, xác nhận mục tiêu được sửa và không có sai lệch mới, rồi khôi phục/dọn môi trường. Không áp dụng bản vá vào lab cặp 5 đang đo hiệu năng vì sẽ làm thay đổi phép đo đã khóa.

Điều kiện kỹ thuật đã đối chiếu trong `src/netpolguard/remediation/verify.py`: namespace phải có tiền tố `npg-remediation-` và nhãn `netpolguard.io/purpose=remediation-sandbox`; tất cả workload TAM và sentinel phải cùng namespace đó. Bộ đầu vào hiện tại thuộc `kltn-s4-teastore`, vì vậy **chưa thể đưa trực tiếp vào lệnh verify**. Không sửa tên namespace trong bản vá rồi giữ hash cũ. Lượt xác minh tiếp theo phải tạo bộ TeaStore sandbox riêng, thu OAM mới tại đó và tạo lại đề xuất gắn đúng TAM/chính sách. Giữ bộ dữ liệu hiệu năng và bản đề xuất từ cặp 4 làm nguồn tham chiếu, không ghi đè.

## Bộ sandbox đã chuẩn bị

Đã bổ sung `scripts/prepare_teastore_remediation.py` và chạy:

```powershell
$env:PYTHONPATH = 'src'
python scripts/prepare_teastore_remediation.py `
  --bundle results/teastore-locked-pair-4-47855627374/lab/evidence/runtime/teastore-pair/bundle `
  --namespace npg-remediation-teastore `
  --output results/teastore-remediation-sandbox-20261208-01
python -m unittest tests.test_teastore_remediation_fixture -v
```

Lệnh chuẩn bị kết thúc mã 0; hai kiểm thử đạt. Công cụ kiểm tra hash và cấu trúc nguồn, giữ nguyên spec workload (ảnh, bản sao, cổng và tài nguyên), đổi namespace trong bản sao, cập nhật hash TAM/baseline/mutation và tạo `namespace.json` mang nhãn sandbox. Biên nhận `preparation.json` lưu hash nguồn/đích, runtimeExecuted=false, baselineAccepted=false, requiresFreshObservation=true. Nhãn độc lập của ca lỗi vẫn pending. Không chép OAM hoặc bản vá cũ sang bộ mới.

Đây là fixture phục vụ khắc phục, **không phải bundle đầu vào của runner hiệu năng S4**: runner đó vẫn chỉ chấp nhận namespace `kltn-s4-*`. Cần bộ điều phối xác minh riêng; chưa triển khai fixture này lên Kubernetes và chưa thay đổi điều kiện an toàn của runner hiện có.

## Bộ điều phối xác minh đã hiện thực, chưa chạy trên cụm

`scripts/run_teastore_remediation.py` nhận bundle nguồn, context/kubeconfig, một ca `peer-mismatch` hoặc `extra-peer` và thư mục đầu ra mới. Script chỉ cho phép context `kind-netpolguard-aws`; tạo namespace sandbox ngẫu nhiên và giữ UID để chỉ dọn namespace do lượt chạy tạo. Luồng gồm chuẩn bị fixture → triển khai → chờ sẵn sàng → kiểm tra baseline đủ toàn TAM → gây lỗi và so khớp nhãn dự kiến → tạo bản vá từ OAM mới → gọi bộ xác minh hiện có → thu hồi namespace. Kết quả chỉ đạt khi xác minh và cleanup cùng thành công.

Lệnh sau là **hướng dẫn chưa chạy**, chỉ dùng trên lab riêng sau khi các phép đo hiện tại kết thúc:

```bash
python scripts/run_teastore_remediation.py \
  --bundle benchmarks/applications/teastore/generated \
  --context kind-netpolguard-aws --kubeconfig /root/.kube/netpolguard-aws \
  --case peer-mismatch --output /opt/netpolguard-lab/runtime/teastore-remediation-NEW
```

Script lưu argv, mã thoát, thời gian từng bước, stdout/stderr, inventory Pod/Deployment/Service, node và thành phần kube-system. Thời gian bước không phải CPU/RAM toàn cụm; kết quả thăm dò vẫn lưu số đo tiến trình điều phối theo cơ chế hiện có. Không gọi mô hình nếu bộ quy tắc không xử lý được; giữ thất bại để đánh giá thay vì tự đổi ca.

Đã chạy `python -m unittest tests.test_teastore_remediation_fixture tests.test_teastore_remediation_runner -q`: 5 kiểm thử đạt. Bao gồm từ chối context ngoài lab, không áp dụng/xóa tài nguyên khi tạo namespace thất bại, từ chối kết quả thiếu quan sát, trùng quan hệ hoặc sai loại lỗi. Đây là kiểm thử cục bộ; chưa có bằng chứng runner mới chạy thành công trên Kubernetes, chưa thêm suite vào workflow AWS.

### Tích hợp workflow sau bước kiểm thử runner

Đã thêm hai lựa chọn `teastore-remediation-under` (peer-mismatch) và `teastore-remediation-over` (extra-peer) vào workflow AWS. Mỗi lựa chọn chạy một ca, dùng runner mới, thư mục bằng chứng riêng, giới hạn lệnh SSM 2.100 giây và luồng xuất dữ liệu/cleanup hiện có. Hai suite có tiền tố teastore- nên vẫn bị chặn dùng làm PR gate bởi điều kiện workflow hiện tại. Không gọi mô hình, không tự merge bản vá.

Đã chạy nhóm kiểm thử điều phối AWS cùng fixture/runner TeaStore: 18 kiểm thử đạt. Đã kiểm tra riêng các suite hiệu chuẩn/cặp đo và đọc cấu trúc YAML workflow. Các kiểm thử dùng giả lập subprocess/API, không tạo tài nguyên AWS. **Chưa dispatch hai suite mới**; chờ cặp 6 xuất dữ liệu và thu hồi rồi mới thử trên lab riêng. Bản ghi kiểm thử dừng lab trong stdout là trường hợp kiểm thử cleanup, không phải thao tác dừng lab cặp 6.
