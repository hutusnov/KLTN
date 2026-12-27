# Đối chiếu CLI trên EC2 ngày 27/12/2026 UTC

Thử nghiệm chức năng trên EC2 m7i-flex.xlarge, Sydney, cụm kind một nút Kubernetes 1.33.0, Cilium 1.18.3. TeaStore và Online Boutique cùng chạy trong hai namespace riêng. Dùng cấu hình nhỏ, 12 Pod ứng dụng và 3 Pod hỗ trợ mỗi namespace. Đầu vào lưu từ s2-1612-small-r1/out/inputs, mã băm TAM và cấu hình đo trong [bảng kết quả](cli-parity.json).

Lệnh cũ dùng cli.py tại f131041b cùng phần lõi không đổi, lệnh mới dùng d61df659. Mỗi lệnh đo toàn ma trận một lần trên chính sách nền, một lần thử chính cho từng cặp Pod, thời hạn một giây. Mỗi ứng dụng chạy doctor --live trước khi thử. Cả bốn lượt trả mã 0.

| Ứng dụng | Thứ tự | Số quan hệ khớp mỗi lượt | Phép thử chính mỗi lượt | Pod thăm dò mỗi lượt | Thời gian lệnh cũ / mới (giây) |
|---|---|---:|---:|---:|---:|
| TeaStore | Cũ rồi mới | 21/21 | 56 | 12 | 519 / 503 |
| Online Boutique | Mới rồi cũ | 27/27 | 27 | 7 | 263 / 263 |

Thời gian tính từ START đến END theo đồng hồ máy, độ phân giải một giây. Lệnh mới gồm kiểm tra trước khi đo và dựng HTML. Mỗi cấu hình chỉ chạy một lần, không kết luận về tăng tốc và không gộp vào RQ2.

Kế hoạch logic, cấu hình OAM, phân loại, số lần thử, nhãn nguồn, nút nguồn, định danh và địa chỉ Pod đích, kết quả từng lần thử đều khớp. Tên Pod thăm dò và thời điểm không dùng để xét tương đương. Cả 38 Pod thăm dò được thu hồi. UID, resourceVersion và spec của 9 và 13 NetworkPolicy giữ nguyên giữa hai lần chụp. Phạm vi này chưa kiểm tra đột biến trực tiếp hay chiến lược nhận biết thay đổi.

## Tái lập trên cụm thử nghiệm

Trong thư mục evidence đã giải nén, dùng lần lượt a=teastore và a=online-boutique với đúng cụm được phép thử. Chỉ thực hiện sau khi đã kiểm tra namespace, bản sao, chính sách và các đối chứng. Đặt đường dẫn đầu ra mới cho mỗi lần chạy.

~~~bash
netpolguard doctor --live -c "$a.yaml"
netpolguard probe --context kind-netpolguard-aws --tam "inputs/$a/tam.json" --controls "inputs/$a/controls.json" --allowed-namespaces "kltn-s4-$a" --attempts 1 --timeout 1 --strategy full-matrix --output "$a-repeat-old"
netpolguard test --live -c "$a.yaml"
~~~

Gói bằng chứng nội bộ measurements.tgz có SHA-256 `9bcff4ac108cfed3fb40f3a5ac01e9678e0b172a0611df79b81279a66640d8e8`. Không đưa thông tin mạng chi tiết của cụm vào kho Git.
