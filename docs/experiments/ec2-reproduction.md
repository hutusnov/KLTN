# Đối chiếu cấu hình khi đo lại trên nhánh hiện tại

Các tùy chọn sau là phần cấu hình chung cho hai nhánh đo của lệnh `probe`. Cần cung cấp riêng TAM, tệp đối chứng, ngữ cảnh cụm, chiến lược và thư mục đầu ra mới cho từng lần chạy. Khi tái lập S1, chọn `--strategy change-aware --selection-rule namespace-endpoints-v1`. Đối chứng dùng `--strategy full-matrix`.

```text
--attempts 1 --timeout 1 --trial-interval 0.2 --wait-timeout 240 --interval 2 --probe-cpu-limit 1000m
```

Lệnh `probe` mặc định giới hạn CPU ở 100m. Kiểm tra `effectiveConfig.probeCpuLimit` và `probeResources.cpuLimit` trong `evidence.json` trước khi ghép cặp. Nếu dùng `--allowed-namespaces`, liệt kê cả không gian tên trong TAM và nơi đặt đích đối chứng. Tùy chọn này giới hạn phạm vi đo, không thay thế phân quyền truy cập cụm.

Trước khi tạo Pod, chương trình tính giới hạn trên từ số bản sao thực tế. Ví dụ, một quan hệ có hai Pod nguồn và ba Pod đích với một lần thử cần sáu phép đo chính. Với ba đối chứng trước và hai sau mỗi lần thử, kế hoạch có tối đa 36 lần kết nối, chưa tính thao tác quản trị. `safetyBudget` ghi dự toán, còn số lần đo thực hiện lấy từ dữ liệu quan sát. Mặc định giới hạn 100 Pod thăm dò, 10.000 lần đo chính và 60.000 lần tính cả đối chứng.

`totalDurationSeconds` đo từ khi vào phần thăm dò chuyên dụng đến hết dọn dẹp. Thời gian tạo OAM và so sánh được ghi riêng ở `stageSeconds.oamAndDiff`. Giữ nguyên định nghĩa thời gian của bộ 180 cặp khi đối chiếu. Mọi phép đo mới dùng quy tắc S2 phải được lưu riêng.
