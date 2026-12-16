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
