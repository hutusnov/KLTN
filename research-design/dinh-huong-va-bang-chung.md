# NetPolGuard – hướng nghiên cứu và điều kiện kết luận

Cập nhật ngày 27/12/2026. Bản đối chiếu bổ sung cho [thiết kế nghiên cứu](research-design.md) và [ma trận công trình](../literature/related-work-matrix.md).

## 1. Vấn đề cần giải quyết

NetPolGuard kiểm tra xem các kết nối thực tế sau khi thay đổi chính sách có còn phù hợp với ý định do người phát triển khai báo hay không. Hệ thống đối chiếu TAM với OAM, phân biệt thiếu quyền và thừa quyền, rồi cung cấp kết quả cho CI. Việc giảm số phép thử là mục tiêu của RQ2. Bản vá chỉ là gợi ý và phải được kiểm chứng trước khi người phát triển xem xét.

Giữ ba câu hỏi của đề cương. RQ1 đối chiếu phân loại với nhãn xác định trước khi đo. RQ2 đo chi phí và phần phát hiện bị mất. RQ3 kiểm tra bản vá theo cùng TAM trên môi trường cô lập, đối chiếu với cách sửa theo quy tắc. Chỉ kết quả thăm dò đủ điều kiện mới được dùng để kết luận về kết nối khi chạy. Kết quả ngoài TAM không được suy diễn.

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

1. Mô tả rõ TAM độc lập với chính sách được sửa, cơ chế đối chứng và tiêu chí loại phép đo thiếu bằng chứng. Ghi trạng thái chưa thử riêng với khớp. Toàn ma trận là tham chiếu chiến lược, không thay thế nhãn dự kiến.
2. So sánh ghép cặp S0 (toàn ma trận), S1 (theo namespace) và S2 (theo nguồn hoặc đích bị chọn trước và sau sửa). S1 và S2 là hai biến thể nhận biết thay đổi. Phân tích tĩnh chỉ dùng để lập kế hoạch hoặc kiểm tra giả định.
3. Công bố cả trường hợp không tiết kiệm, thay đổi ngoài phạm vi hỗ trợ và hạn chế của TAM. Khi có lỗi mà S0 cũng bỏ sót, phải ghi lỗi đó ở RQ1. Chỉ đếm phần mất thêm so với S0 ở RQ2.

## 4. Cách đọc bằng chứng

| Câu hỏi | Bằng chứng và giới hạn |
|---|---|
| RQ1 | [Nhãn đối chiếu](rq1-reference.md) giữ nguyên sau khi nhóm thay đổi cách xác nhận. Hai phiếu đã biết kết quả không chứng minh đồng thuận độc lập. [Kết quả](../docs/experiments/rq1-replay.md) tính trên quan hệ, tách thừa quyền và thiếu quyền. |
| RQ2 | [180 cặp S1](../docs/experiments/ec2-180/README.md) và 180 cặp S2 ở [mức nhỏ](../docs/experiments/s2-coverage.md) và [mức vừa](../docs/experiments/s2-medium-final/README.md) dùng toàn ma trận làm đối chứng trong từng cặp. [Ước lượng ngoại tuyến](../docs/experiments/rq2-pilot.md) chỉ dùng để giải thích phạm vi chọn. |
| Khả năng áp dụng | [Kịch bản tổng hợp](../docs/experiments/rq2-synthetic.md), [Relay](../docs/experiments/relay.md) và [Ledger](../docs/experiments/ledger-partial.md) kiểm tra lần lượt thay đổi bố trí, đích chung và thiếu thông tin đầu vào. Vẫn cần TAM phù hợp và nhận dạng được nguồn, đích. |
| Hạ tầng | Báo cáo riêng [Train Ticket thu hẹp](../docs/experiments/ticket-job-times.md), [mức lớn](../docs/experiments/large-progress.md), [bố trí nhiều nút](../docs/experiments/vm-placement.md) và [EKS](../docs/eks/README.md). Không coi các môi trường này là cùng một cụm cố định. |
| RQ3 | [Kết quả Ledger](../docs/experiments/ledger-outcomes.md), [Relay](../docs/experiments/relay.md) và [Gemini](../docs/experiments/gemini-verified.md) phân biệt bản vá qua sàng lọc, triển khai được và khôi phục toàn bộ TAM. |

## 5. Giới hạn kết luận

Xem [kết luận theo câu hỏi nghiên cứu](ket-luan.md). Mỗi chiến lược được đối chiếu với lần chạy toàn ma trận tương ứng. Chưa tách riêng tác động của việc đổi thuật toán S1 sang S2 khi thời điểm và điều kiện chạy khác nhau. Không dùng việc cả hai cùng báo lỗi để kết luận chúng phát hiện cùng tập sai lệch.
