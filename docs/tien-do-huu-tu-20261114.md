# Tiến độ Tú — cập nhật ngày 14/11/2026

## Đã chốt

- **5.2 — Báo cáo CI và artifact:** hoàn tất bảng TAM/OAM, quan hệ sai lệch,
  thời gian, số probe, Markdown/JSON và liên kết artifact trên GitHub Actions.
  [Hồ sơ nghiệm thu](ci-report-artifacts.md).
- Luồng lab AWS thủ công: tạo EC2 → Kubernetes/Cilium → chạy 3 ca → xuất artifact
  → xóa EC2/EBS đã thành công ngày 12/11. [Bằng chứng](aws-runtime-ci.md).
- 175 kiểm thử cục bộ đạt; workflow kiểm thử Linux cũng thành công. Đây không phải
  số liệu đánh giá RQ1/RQ2.

## Thứ tự cần hoàn tất tiếp

| Mục | Phần còn thiếu | Điều kiện nghiệm thu |
|---|---|---|
| 5.1 — CI gate theo PR | Gắn lượt kiểm thử với đúng commit của PR, kiểm soát quyền/chọn thời điểm bật lab | Một PR có bằng chứng chạy đúng commit, trạng thái kiểm tra, artifact và cleanup; kiểm tra được cả nhánh đạt và thất bại |
| 4.1 — CLI và điều phối | Kiểm chứng change-aware trên cụm thật | So với full-matrix cùng TAM/mutation; không coi quan hệ chưa thăm dò là đạt |
| 4.2 — Testbed cố định | Chưa có cụm nhiều nút cho đánh giá | Chốt cấu hình và ngân sách AWS thay NC Cloud; ghi phiên bản, topology, quy trình reset; không mặc định tăng tài nguyên |
| 6.1 — Hiệu năng TeaStore/Online Boutique | Chưa có cặp số liệu full/change-aware của Tú được nghiệm thu | Chọn baseline/case phối hợp với Việt, đo lặp, giữ raw và tách thời gian thăm dò/điều phối/tổng |
| 6.3 — Tổng hợp giữa kỳ | Phụ thuộc số liệu 6.1/6.2 | Bảng kết quả, hạn chế và vấn đề cần xử lý có dẫn chứng |

Ưu tiên 5.1 trước khi mở thêm phạm vi. Dùng lại bằng chứng đã có cho các thay đổi
trình bày, chỉ bật AWS khi thực sự cần thăm dò mới. Không đánh dấu hoàn thành toàn
bộ sprint 9–10 vì CI theo PR và các mục benchmark của Việt chưa được nghiệm thu
trong đợt công việc này.

## Căn cứ

- [Sheet Task](https://docs.google.com/spreadsheets/d/1fk-ou0JC38lhn4w0OVgoc4p0VU2l3oGCf_p0x9kC1CA/edit?gid=0): đọc các dòng 22–34 ngày 14/11/2026.
- [Kết quả tạo báo cáo](https://github.com/hutusnov/KLTN/actions/runs/43562402677).
- [Kết quả runtime AWS](https://github.com/hutusnov/KLTN/actions/runs/43217015148).
- [Phần ứng dụng và runner đã có](sprint-4/README.md): TeaStore/Online Boutique có
  bằng chứng tích hợp trước đây; không coi chúng là thực nghiệm hiệu năng mới của Tú.
