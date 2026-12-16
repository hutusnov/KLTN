# Đợt đo riêng cho S2 trên cụm một nút

Mục tiêu là đo trực tiếp chi phí của `relation-endpoints-v1` và mức phát hiện so với toàn ma trận trên cùng một thay đổi. S2 đã được khảo sát trên các ca này khi phát lại dữ liệu. Vì vậy, đây là phép đo chi phí trên tập đã biết, chưa chứng minh khả năng khái quát sang ứng dụng mới. Giữ nhãn RQ1 ở mức sơ bộ.

## Chuẩn bị ngoại tuyến

Từ gốc kho mã trong PowerShell, dùng môi trường Python đã cài phụ thuộc của dự án. Chọn thư mục đích chưa tồn tại. Lệnh chỉ tạo tệp và không truy cập Kubernetes.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.prepare_s2 small results/s2-plan-small
python -m scripts.prepare_s2 medium results/s2-plan-medium
```

Mỗi thư mục chứa dữ liệu triển khai trong `inputs`, cấu hình trước thay đổi trong `before.json` và lịch cùng mã kiểm tra trong `schedule.json`. Trường `runtimeExecuted: false` mô tả kế hoạch. Mỗi quy mô có 18 ca, lặp năm vòng, mỗi vòng có chín ca toàn ma trận chạy trước và chín ca S2 chạy trước. Lịch chỉ lấy thứ tự, tên ứng dụng và mã ca từ bộ cũ. Các ca được tạo lại từ cấu hình nền và phép thay đổi đã lưu.

| Quy mô | Cặp dự kiến | Toàn ma trận | S2 | S2 mỗi ca TeaStore / Online Boutique |
|---|---:|---:|---:|---:|
| Nhỏ | 90 | 7.470 | 360 | 6 / 2 |
| Vừa | 90 | 42.570 | 2.160 | 42 / 6 |

Các số trên là lần kết nối chính dự kiến từ số bản sao, chưa bao gồm đối chứng, kiểm tra nền và phục hồi. Không suy ra mức giảm thời gian từ bảng.

## Đo khi có cụm thử nghiệm được phép sử dụng

Cần cụm kind một nút riêng, Cilium và đúng hai ứng dụng đã triển khai theo `inputs`, bao gồm chính sách nền và đối chứng. Mỗi namespace phải do lab quản lý với nhãn `netpolguard-lab=rq-single`. Không gắn nhãn cho namespace đang phục vụ người dùng. Trình chạy không tạo hạ tầng, không triển khai ứng dụng và không tắt máy. Không chạy đồng thời hai đợt trên cùng cụm.

Ví dụ dưới đây thực hiện một cặp đầu tiên. Chỉ chạy khi đã xác định đúng tệp cấu hình và ngữ cảnh lab. Lệnh này thay đổi hoặc xóa tạm một NetworkPolicy rồi áp dụng lại bản nền.

```powershell
python -m scripts.run_s2_block small results/s2-small-r1-00 --context kind-lab --kubeconfig ./lab.config --round 1 --offset 0 --count 1 --execute-isolated-lab
```

Chỉ số ca bắt đầu từ 0 đến 17 trong từng vòng 1 đến 5. Chọn số ca phù hợp thời gian còn lại của lab. Để chạy tiếp, dùng thư mục mới và chỉ số chưa có kết quả hợp lệ. Dùng mã đã commit và ghi nhận mọi thay đổi môi trường. Nếu bị mất máy hoặc tiến trình bị buộc dừng, kiểm tra lại chính sách và Pod trước khi tiếp tục. Khối khôi phục trong mã không thể bảo đảm chạy khi máy bị tắt đột ngột.

## Đọc bằng chứng

- `block.json`, `nodes.json`, `version.json`, `cilium.json`, `*-deployments.json` và `operations.jsonl` ghi cấu hình, lệnh quản trị và mã nguồn. Các tệp có thông tin nội bộ của cụm, cần rà soát trước khi chia sẻ.
- Ba lượt toàn ma trận ban đầu phải khớp với TAM. Mỗi ca chạy lần lượt hai chiến lược theo lịch, mỗi chiến lược gọi hai tiến trình ứng dụng song song. `elapsed.json` tính thời gian thực của cả nhánh, gồm khởi động tiến trình và lập kế hoạch. Không cộng hai thời gian ứng dụng và không tính triển khai, khôi phục vào thời gian nhánh.
- Chỉ dùng `caseNN/verified.json` khi đã kiểm tra kết quả, số lần thử và khôi phục toàn ma trận. `complete.json` chỉ xác nhận xong phần lịch đã yêu cầu. Mọi ca lỗi giữ lại riêng để báo cáo, tránh chỉ chọn lượt nhanh nhất. Mã 3 do bỏ qua một phần TAM không phải kết luận CI đạt.
- Xem [quy tắc chấm từng cặp](rq2-replay.md) và [cấu hình đo](ec2-reproduction.md). Không gộp với kết quả lịch sử S1. Khi tổng hợp, báo riêng theo ứng dụng và quy mô, giữ cả cặp có thời gian tăng và các ca không có sai lệch.

## Hai thước đo thời gian trong verified.json

- strategyWallSeconds là thời gian toàn nhánh. Bộ chạy dùng cùng đồng hồ đơn điệu của tiến trình điều phối để ghi startMonotonic và endMonotonic. Khi kiểm tra lại, hai khoảng phải có độ dài dương, khớp wallSeconds và không chồng lấn theo thứ tự trong order.json. Chỉ so sánh các mốc trong cùng một lần chạy của tiến trình.
- probeWindowSeconds là thời gian của bước probe theo từng ứng dụng, từ sau kiểm tra sẵn sàng đến trước kiểm tra ổn định sau đo. Khoảng này gồm cả phép thử đối chứng và thời gian chờ giữa các lần thử. Mỗi giá trị phải dương và không vượt thời gian tiến trình tương ứng. Hai ứng dụng chạy song song nên không cộng các khoảng này để suy ra thời gian toàn nhánh.
- timeReductionPct tính trên toàn nhánh. probeWindowReductionPct tính riêng từng ứng dụng. Cả hai dùng 100 × (1 − thời gian S2 / thời gian toàn ma trận) trong cùng cặp. Giữ giá trị âm. Ứng dụng không được thăm dò có cửa sổ và tỷ lệ giảm bằng null. Khi báo trung vị theo ứng dụng cần nêu số cặp có đủ hai cửa sổ và số cặp bỏ qua.
- Tệp cũ chỉ có wallSeconds không đủ bằng chứng để kiểm tra lại thứ tự theo cách này. Không điền bù thời điểm hoặc áp dụng tiêu chí mới hồi tố cho 180 cặp S1.

Kiểm tra ngoại tuyến bằng hai lệnh sau. Các thời gian trong bài kiểm thử là dữ liệu giả lập.

~~~powershell
python -m unittest discover -s tests -p test_s2_block.py
python -m unittest discover -s tests -p test_runtime_integration.py
~~~
