# Phiếu thực nghiệm EKS — <run-id>

Trạng thái: chưa chạy. Người chạy: Quốc Việt. Người đối chiếu: …

Thời điểm bắt đầu/kết thúc UTC: … · Mã Git và thay đổi chưa commit: … · Vị trí lưu bằng chứng riêng: …

## Điều kiện tái lập

| Nội dung | Giá trị và liên kết minh chứng |
|---|---|
| Vùng, thời lượng dự kiến, chi phí tối đa được duyệt, chi phí thực tế | |
| EKS, phiên bản Kubernetes, CNI, chế độ chính sách, phiên bản Hubble | |
| Nút Ready, loại máy, vCPU, RAM, đĩa, giới hạn Pod/IP, tài nguyên khả dụng | |
| Ứng dụng và phiên bản, mã băm ảnh, vùng tên, số replica từng workload | |
| Số Pod ứng dụng, hệ thống, thăm dò và đối chứng, ghi riêng từng loại | |
| Mã băm TAM, chính sách nền, bộ ca, số quan hệ và số cặp Pod | |
| Lệnh đã chạy, tham số thực tế, seed, timeout, retry, CPU Pod thăm dò | |
| Kết nối trước chính sách, đối chứng cho phép/chặn, bằng chứng Cilium | |
| Kết quả ba lần kiểm tra nền của từng ứng dụng | |

## Kết quả từng ca

Sao chép sáu dòng từ [cases.csv](cases.csv) vào phiếu thực tế. Ghi riêng kết quả quan sát, không sửa nhãn dự kiến.

| Ứng dụng / ca | Quan hệ và hướng dự kiến | Quan sát và hướng thực tế | Sai lệch ngoài dự kiến / chưa đủ bằng chứng | Số thử chính / đối chứng | Thăm dò / tổng (giây) | Khôi phục | Tệp bằng chứng |
|---|---|---|---|---|---|---|---|
| … | … | … | … | … | … | … | … |

Đính kèm tham chiếu đến `preflight/preflight.json`, `<app>/live-inventory.json`, `<app>/raw/`, `<app>/summary/summary.json` và `<app>/artifact-hashes.json`. Nếu thiếu tệp, ghi bước dừng và nguyên nhân. Ghi rõ trạng thái duyệt nhãn.

## Kết luận và thu hồi

- Kết quả kiểm chứng được, giới hạn và điểm còn vướng: …
- Thời điểm và bằng chứng dọn vùng tên, tài nguyên riêng, nhóm nút và cụm: …
- Tài nguyên còn phát sinh phí, lý do và người xử lý: …
- Người kiểm tra lại và đường dẫn PR: …
