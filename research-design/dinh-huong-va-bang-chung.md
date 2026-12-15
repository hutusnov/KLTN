# NetPolGuard – hướng nghiên cứu và điều kiện kết luận

Ngày 16/12/2026. Bản đối chiếu bổ sung cho [thiết kế nghiên cứu](research-design.md) và [ma trận công trình](../literature/related-work-matrix.md).

## 1. Vấn đề cần giải quyết

Khi thay đổi cấu hình, kiểm thử toàn bộ quan hệ kỳ vọng có thể tốn thời gian. Nếu chỉ kiểm thử một phần, quan hệ bị bỏ qua có thể chính là nơi xuất hiện sai lệch. Khóa luận cần đo đồng thời hai đại lượng trên cùng thay đổi, gồm chi phí thực thi tiết kiệm được và số sai lệch phát hiện được bằng toàn ma trận nhưng bị phương pháp chọn lọc bỏ qua.

Giữ ba câu hỏi của đề cương. RQ1 đánh giá phân loại theo nhãn sai lệch độc lập. RQ2 đo chi phí và phần phát hiện bị mất. RQ3 kiểm tra bản vá theo cùng TAM trên môi trường cô lập, đối chiếu với cách sửa theo quy tắc. Chỉ kết quả thăm dò đủ điều kiện mới được dùng để kết luận về kết nối khi chạy. Kết quả ngoài TAM không được suy diễn.

## 2. Đối chứng gần và giới hạn phát biểu

| Nguồn | Nội dung nguồn hỗ trợ | Hệ quả đối với khóa luận |
|---|---|---|
| Bufalino, Di Francesco và Aura, [Analyzing Microservice Connectivity with Kubesonde](https://acris.aalto.fi/ws/portalfiles/portal/130957640/Analyzing_Microservice_Connectivity_with_Kubesonde.pdf), ESEC/FSE 2023, DOI 10.1145/3611643.3613899, §2.3–2.5, tr. 3–4 PDF gồm trang bìa | Thăm dò kết nối, khai báo kỳ vọng và thăm dò lại. | Cần so sánh cách xác định phạm vi thử lại và mức đại diện của Pod thăm dò. Riêng thăm dò và khai báo kỳ vọng chưa đủ để chứng minh tính mới. |
| Zeng và cộng sự, [Automatic Test Packet Generation](https://yuba.stanford.edu/~peyman/docs/atpg-conext12.pdf), CoNEXT 2012, DOI 10.1145/2413176.2413205, §4.1, §7.4, §8.2 | Chọn tập gói thử đại diện, đánh giá độ phủ và giới hạn phát hiện. | Phải báo cả chi phí và trường hợp bỏ sót. Đơn vị ở đây là quan hệ ứng dụng và cặp Pod. |
| [Kubernetes KEP-1611](https://www.kubernetes.dev/resources/keps/1611/), phần ma trận và Output suggestion | Thiết kế kiểm thử NetworkPolicy bằng ma trận với kỳ vọng, kết nối quan sát và kết quả đối chiếu. | Tránh coi riêng cách biểu diễn ma trận là đóng góp mới. |
| [NP-Guard netpol-analyzer](https://github.com/np-guard/netpol-analyzer), README, lệnh diff và ví dụ Online Boutique | So sánh các kết nối được cấu hình cho phép giữa hai thư mục manifest. | Cần phân biệt thay đổi quyền theo cấu hình với sai lệch so với TAM và quan sát khi chạy. |
| [Red Hat, Closing the loop](https://www.redhat.com/en/blog/closing-loop-network-policy-intent-verified-reality), 10/09/2026, mục 4 Failure to test on a live cluster | Mô tả quy trình áp dụng chính sách trên cụm và xác minh các luồng trước khi đưa thay đổi vào kho mã. | Tích hợp quy trình triển khai và kiểm tra thực tế đã có tiền lệ trong thực hành. |

Ba nguồn cuối là tài liệu kỹ thuật hoặc kinh nghiệm triển khai. Không gán cho chúng giá trị của một thí nghiệm đối chứng có phản biện. Phạm vi rà soát chưa đủ để khẳng định ưu tiên công bố hoặc hiệu năng vượt các công trình này.

## 3. Đóng góp có thể kiểm chứng

1. Mô tả rõ TAM độc lập với chính sách được sửa, cơ chế đối chứng và tiêu chí loại phép đo thiếu bằng chứng. Ghi trạng thái chưa thử riêng với khớp. Toàn ma trận là tham chiếu chiến lược, không thay thế nhãn độc lập.
2. So sánh ghép cặp S0 (toàn ma trận), S1 (theo namespace) và S2 (theo nguồn hoặc đích bị chọn trước và sau sửa). S1 và S2 là hai biến thể nhận biết thay đổi. Phân tích tĩnh chỉ dùng để lập kế hoạch hoặc kiểm tra giả định.
3. Công bố cả trường hợp không tiết kiệm, thay đổi ngoài phạm vi hỗ trợ và hạn chế của TAM. Khi có lỗi mà S0 cũng bỏ sót, phải ghi lỗi đó ở RQ1. Chỉ đếm phần mất thêm so với S0 ở RQ2.

## 4. Bằng chứng hiện có

- [180 cặp thực thi](../docs/experiments/ec2-180/README.md) so sánh S0 và S1. Hai ứng dụng có namespace riêng nên chưa tách được tác động của ranh giới ứng dụng với ranh giới namespace. Chỉ hai chính sách đích bị sửa. Dữ liệu sơ bộ do nhãn chưa được hai người duyệt độc lập.
- [48 thay đổi trên 16 đích khác](../docs/experiments/rq2-pilot.md) là phép tính trên cấu hình. Hai quy mô dùng cùng thay đổi. Không cộng 96 dòng vào 180 cặp và không đổi tỷ lệ giảm số lần thử thành tỷ lệ giảm thời gian.
- [Bộ tổng hợp độc lập tên ứng dụng](../docs/experiments/rq2-synthetic.md) kiểm tra trường hợp một hoặc hai namespace, nhiều chính sách, hai hướng lưu lượng và nhãn thay đổi. Đây là kiểm tra logic trong tập con mô hình hỗ trợ.
- [Hồ sơ EKS](../docs/eks/README.md) tách riêng. Chưa có đối chứng thời gian S0/S1/S2 trên EKS.

## 5. Điều kiện để đi tiếp

| Hạng mục | Điều kiện nghiệm thu |
|---|---|
| RQ1 | Giữ kết quả sơ bộ theo quyết định của nhóm. Khi có hai phiếu độc lập, xử lý bất đồng trước khi tính lại. Rà soát TAM thiếu quan hệ cho phép tới teastore-webui dựa trên kiến trúc thực tế. |
| RQ2 | Khóa phiên bản và lịch thử trước khi chạy. Thử một đích có nhiều nguồn, một thay đổi nhiều đích, Egress, liên namespace, chồng lấn và đổi nhãn. So sánh trên cùng nền, thời hạn, đối chứng và tài nguyên. Giữ riêng đợt mới. |
| Đề cương | Còn phải kiểm tra cùng nút và khác nút, Train Ticket và mức 50–80 Pod. Nếu hạ tầng khác cụm cố định của đề cương, nêu sai khác và giới hạn hoặc xin thống nhất điều chỉnh phạm vi. |
| RQ3 | Cùng bộ ca, cùng ngân sách thử cho mô hình và quy tắc. Đếm cả lần thất bại. Kiểm tra YAML, API, sai lệch mục tiêu và toàn TAM sau sửa. Không tự động áp dụng vào sản xuất. |
| NT505 và demo | Tách số liệu sáu cặp ban đầu, 180 cặp, phép tính S2 và EKS. Demo từ thay đổi tới kế hoạch, OAM, phân loại và khôi phục. Ghi rõ khi phát lại dữ liệu đã lưu. |

Chưa có cơ sở kết luận S2 nhanh hơn S1 khi thực thi. Kết quả âm hoặc lợi ích nhỏ ở một số cấu hình vẫn trả lời được câu hỏi nghiên cứu nếu phương pháp và điều kiện đo được giữ nhất quán.
