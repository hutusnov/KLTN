# Hiệu chuẩn TeaStore trên AWS

## Mục đích và cấu hình

Đo một baseline để xác định khả năng triển khai, thời gian và tài nguyên tiến trình điều phối trước khi chạy thử nghiệm ghép cặp. Dùng bundle TeaStore đã khóa phiên bản trong repo: bảy Deployment ứng dụng và ba Deployment kiểm thử, mỗi Deployment một bản sao; 21 quan hệ TAM qua TCP 3306/8080. Đây là cấu hình thử nghiệm, không phải quy mô mặc định hoặc sản xuất của TeaStore.

Lượt chạy: https://github.com/hutusnov/KLTN/actions/runs/46428386992 . Commit `5942872c34435e8ec021d4cbb77209e86addd74a`. Thực nghiệm dùng full-matrix, một attempt mỗi cặp Pod, probe CPU limit 1000m. Giới hạn CPU không phải mức CPU thực dùng.

## Kết quả quan sát

| Đại lượng | Kết quả |
|---|---:|
| Quan hệ khớp TAM | 21/21 |
| Số cặp probe / attempts chính | 21 / 21 |
| Thừa quyền / thiếu quyền / thiếu quan sát | 0 / 0 / 0 |
| Thời gian cửa sổ baseline | 109,156 giây |
| CPU user / system của tiến trình điều phối | 0,49 / 0,11 giây |
| RSS tiến trình đầu / cuối cửa sổ | 29,99 / 32,02 MiB |
| Thời gian Experiment, gồm triển khai và dọn namespace | khoảng 235,204 giây |

RSS là hai điểm lấy mẫu, không phải đỉnh hoặc trung bình. CPU/RAM trên không gồm kubectl, probe Pod, ứng dụng hoặc dịch vụ cụm. Thời gian Experiment không gồm khởi tạo EC2 và bootstrap Kubernetes. Chưa đo chi phí tiền thực tế hoặc tiêu thụ tài nguyên toàn hệ thống.

`calibrationAccepted=true`, `benchmarkAccepted=false`; Experiment giữ trạng thái `incomplete` vì chỉ một baseline, chưa đủ ba baseline nghiệm thu. Không có mutation, chưa so sánh change-aware và chưa suy luận recall hoặc speedup.

## Bằng chứng và tái kiểm tra

Gói dữ liệu local: `results/teastore-calibration-46428386992/`. Trong `lab/evidence/runtime/teastore-calibration/` có `calibration.json`, `summary/summary.json`, `raw/baseline-01/{tam,oam,report,evidence,controller-resources}.json` và `artifact-hashes.json`. Kiểm tra lại 531 hash khớp; so sánh lại TAM/OAM bằng mã hiện tại vẫn xác nhận baseline hợp lệ. Không sửa raw sau tải về.

Biên nhận `cleanup/cleanup.json` ghi export thành công, EC2 `i-08b0361c2480726b3` terminated, volume `vol-05699fa400e26ce5c`. Bước cleanup thành công sau kiểm tra EBS không còn. Namespace đã xóa; quyền nhánh tạm đã gỡ, môi trường GitHub trở lại chỉ cho phép main.

## Quyết định cho đợt tiếp theo

Nếu lấy 109,156 giây làm mốc sơ bộ, 84 cửa sổ mặc định cần khoảng 153 phút chỉ cho phép đo, chưa tính triển khai từng lượt, mutation, export và cleanup. Đây là ngoại suy để lập ngân sách, không phải dự báo bảo đảm: phép đo deny và trạng thái ứng dụng có thể khác.

Không chạy toàn pilot trong workflow 55 phút. Cần chia thành các đơn vị có thể lưu/ghép cặp và giữ nguyên manifest, seed, input hash; kiểm tra tính tương đương môi trường giữa các lượt. Một cặp gồm hai lượt chiến lược, mỗi lượt sáu cửa sổ; mốc sơ bộ khoảng 22 phút đo cộng chi phí khác. Cần xác nhận ngân sách thực tế trước khi tăng số cặp hoặc quy mô. Tình trạng mục 6.1 vẫn đang thực hiện.
