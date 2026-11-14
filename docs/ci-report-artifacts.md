# Job 5.2 — Báo cáo CI và artifact

Ngày cập nhật: 14/11/2026. Người phụ trách theo sheet: Tú Cáp Hữu.

## Yêu cầu

Người xem CI cần đọc được kết quả so sánh TAM/OAM, quan hệ sai lệch, loại lỗi,
thời gian thực thi và tải bằng chứng để kiểm tra lại.

## Nội dung đã làm

`scripts/render_ci_summary.py` tạo `summary.md`, `summary.json` và ghi vào
GitHub Step Summary. Báo cáo chứa:

- Kết luận theo ba ca và đối chiếu đúng loại sai lệch dự kiến.
- Nguồn, đích, cổng/giao thức, TAM, quan sát và lý do của các quan hệ cần chú ý.
- Số probe, số lần thử, thời gian từng ca và toàn bộ bộ kiểm thử.
- Mã commit, tình trạng khôi phục, cấu trúc và liên kết artifact.

Thiếu báo cáo, sai phân loại hoặc lỗi khôi phục không được hiển thị là đạt.
Bộ tạo báo cáo không thay đổi mã thoát của phép kiểm thử. Hai ca lỗi có chủ đích
vẫn trả mã 1 ở CLI; bộ kiểm chứng chấp nhận khi đúng quan hệ và loại lỗi mong đợi.

Workflow AWS lưu báo cáo cùng bằng chứng trước khi thu hồi lab. Workflow
`Review saved CI evidence` cho phép đọc lại artifact cũ mà không tạo tài nguyên AWS.
Nhãn đọc lại luôn xuất hiện trong báo cáo, tách biệt với thực nghiệm mới.

## Cách tái lập

Trên GitHub Actions chọn **Review saved CI evidence**, nhập run ID `43217015148`,
attempt `1`. Mở trang Summary và tải artifact `ci-report-<run_id>`.

Tại máy cục bộ, sau khi giải nén artifact `aws-lab-*`:

```sh
python scripts/render_ci_summary.py --evidence <thu-muc-artifact> --output <thu-muc-moi> --mode historical-replay
```

Không dùng lại thư mục output đã tồn tại. Thời gian từng ca lấy từ nhật ký điều
phối `probe-<ca>`, bao gồm chi phí điều phối CLI; không gọi đây là thời gian thuần
gửi gói tin. Thời gian bộ kiểm thử không bao gồm khởi tạo và thu hồi EC2.

## Kết quả có bằng chứng

- 175 kiểm thử cục bộ đạt ngày 14/11; thêm kiểm thử thiếu/hỏng báo cáo, hiển thị lỗi,
  phân biệt ca lỗi có chủ đích và xử lý thời gian.
- [Báo cáo đọc lại](../results/ci-report-review-20261114/summary.md) và
  [dữ liệu tóm tắt](../results/ci-report-review-20261114/summary.json) được sinh từ
  bằng chứng runtime thật ngày 12/11, không sửa raw.
- [Lượt AWS gốc](https://github.com/hutusnov/KLTN/actions/runs/43217015148): cả ba ca
  đạt kỳ vọng; 616,869 giây cho bộ kiểm thử, mỗi ca 6 probe / 18 lần thử.

## Giới hạn và việc còn lại

Chưa có lượt chạy PR được nghiệm thu cho job 5.1. Báo cáo hiện phục vụ bộ ba ca CI,
không tổng hợp accuracy hay performance cho các ứng dụng thuộc sprint tiếp theo.
Artifact GitHub giữ 30 ngày; bản raw đầy đủ đã tải về workspace chính để lưu lâu dài.
Đường xử lý lỗi xuất artifact được kiểm thử mô phỏng; lượt AWS gốc chứng minh đường
thành công, không chứng minh mọi sự cố mạng/hủy runner đã được thử trên hạ tầng thật.

## Tham chiếu

- `.github/workflows/aws-runtime-lab.yml`, `.github/workflows/ci-report-preview.yml`.
- `tests/test_ci_summary.py`, `tests/test_lab_acceptance.py`.
- [Cấu hình và kết quả lab AWS](aws-runtime-ci.md).
