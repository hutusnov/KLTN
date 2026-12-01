# Cặp làm nóng TeaStore

Lượt AWS: https://github.com/hutusnov/KLTN/actions/runs/46480362141 . Commit `2ed1443471b54872a32b3f6e3d79b9c0c282fb78`. Gói local: `results/teastore-pair-0-46480362141/`.

## Quan sát từ bản ghi thực nghiệm

Pilot ghi `measured-pair-diagnostic`, pair 0, `warmup=true`, chạy full-matrix rồi change-aware. Cả hai summary ghi passed, baseline trước/sau hợp lệ và cleanup thành công. Tổng thời gian pilot khoảng 24 phút 5 giây, không gồm bootstrap EC2.

| Cửa sổ mutant | Full-matrix | Change-aware |
|---|---:|---:|
| Quan hệ được chọn | 21 | 21 |
| Probe / attempts chính | 21 / 21 | 21 / 21 |
| Match / thiếu quyền | 20 / 1 | 20 / 1 |
| Thời gian theo summary | 100,679 giây | 100,970 giây |

Không giảm số probe trên ca này. Đây là lượt làm nóng, không đưa vào thống kê hiệu năng hoặc khẳng định khác biệt thời gian có ý nghĩa.

## Vấn đề kiểm chứng còn lại

Workflow tổng thể có trạng thái cancelled, trong khi các bước chạy, xuất bằng chứng và cleanup đều success. Chưa xác định nguyên nhân trạng thái tổng thể; không sửa hoặc trình bày lại nó thành success.

Khi tái kiểm tra bằng bộ tổng hợp, kiểm tra hash tệp trong lượt đã đi qua, nhưng so khớp source với manifest dừng ở tệp `desktop.ini`: manifest lấy từ cây source, còn runner lưu bản package đã cài, thiếu tệp này. Vì vậy chưa chấp nhận gói bằng bộ tổng hợp hiện tại. Cần kiểm tra đầy đủ khác biệt và thống nhất nguồn lấy hash cho các lượt tiếp theo; không bỏ kiểm tra hoặc chỉnh raw để đạt kết quả. Các số trong bảng là giá trị đọc từ summary gốc, chưa phải kết quả tổng hợp đã nghiệm thu.

## Thu hồi tài nguyên

Biên nhận `cleanup/cleanup.json`: exported true, EC2 `i-0cecf1a53b8ca189b` terminated, EBS `vol-0c3347d10d4e71305`; bước cleanup đã kiểm tra EBS không còn trước khi thành công. Quyền nhánh tạm đã gỡ, môi trường chỉ còn main. Không tự chạy lại hoặc chạy cặp chính thức khi vấn đề provenance chưa được xử lý.
