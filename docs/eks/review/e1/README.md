# Rà soát độc lập nhãn E1

**0/6 phiếu đã ký.** Mọi nhãn vẫn ở trạng thái pending. Chỉ gửi cho người đọc một bản sao thư mục ứng dụng bên dưới, không kèm lịch sử Git, ma trận quan sát, bảng ánh xạ hoặc báo cáo.

| Ứng dụng | Dữ liệu | Phiếu độc lập |
|---|---|---|
| TeaStore | [TAM, nhãn, policy](teastore/input.json) | [T1](teastore/T1.md), [T2](teastore/T2.md), [T3](teastore/T3.md) |
| Online Boutique | [TAM, nhãn, policy](online-boutique/input.json) | [B1](online-boutique/B1.md), [B2](online-boutique/B2.md), [B3](online-boutique/B3.md) |

## Phương pháp

Đầu vào được trích từ các gói E1. Nhãn Pod lấy từ template Deployment, nhãn namespace từ snapshot trước thay đổi. Với mỗi phiếu, áp đúng một thay đổi trên bản nền ban đầu. Ghép selector với Pod và namespace, đối chiếu cổng và giao thức. Xét hợp các quy tắc cho phép từ mọi policy chọn Pod theo từng chiều. Đối chiếu tập kết nối trước và sau với TAM. Bỏ qua quan hệ ngoài TAM. Không dùng số liệu thăm dò để sửa quyết định ban đầu.

Ghi rõ người đọc đã xem nhãn hoặc kết quả hay chưa. Không gọi là đánh giá mù nếu đã xem. Người chuẩn bị đã tiếp cận kết quả nên không ký thay người rà soát. Khi có bất đồng, lưu từng phiếu gốc và lập biên bản phân xử riêng, có người quyết định, ngày, lập luận và phiên bản. Chưa có quyết định thì giữ nguyên trạng thái.

Tham khảo [quy tắc NetworkPolicy của Kubernetes](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
