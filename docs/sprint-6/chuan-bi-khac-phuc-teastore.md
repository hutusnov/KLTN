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
