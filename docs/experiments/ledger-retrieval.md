# Thử nghiệm bổ sung RQ3 – Truy xuất quy tắc theo cấu trúc chính sách

Ngày 25/12/2026, nhóm thử hai cách bổ sung ngữ cảnh sau khi xem [hai lỗi Qwen3 ban đầu](ledger-qwen.md). Các ca Ledger đã được dùng để điều chỉnh cách trình bày đầu vào nên không còn là tập đánh giá độc lập cho lần thử này. Giữ kết quả chính và báo cáo phần này riêng.

## Phương pháp

Cách thứ nhất nhắc lại dòng TAM của quan hệ đích ở cuối yêu cầu. Cách thứ hai giữ dòng này và truy xuất thêm hai ghi chú từ năm ghi chú cục bộ. Đây là thử nghiệm truy xuất theo trường dữ liệu với bộ chọn xác định, không huấn luyện lại mô hình. Ý tưởng bổ sung thông tin bên ngoài khi sinh dựa trên [Lewis và cộng sự, NeurIPS 2020, mục 2](https://arxiv.org/abs/2005.11401). Không tái hiện kiến trúc huấn luyện trong bài báo.

Nội dung ghi chú được diễn giải từ [Kubernetes API, NetworkPolicySpec.ingress, NetworkPolicyIngressRule.from và ports, NetworkPolicyPort.protocol, NetworkPolicyPeer.podSelector](https://kubernetes.io/docs/reference/kubernetes-api/networking/network-policy-v1/). Bộ chọn do nhóm thiết kế. Danh sách nguồn hoặc cổng có nhiều phần tử hay để trống được ưu tiên 3 điểm, ngữ nghĩa kết hợp các quy tắc 2 điểm, trường đơn 1 điểm. Khi bằng điểm, chọn theo tên trường. Không tra theo tên ứng dụng, đáp án, chính sách nền hay bản vá theo quy tắc.

Qwen3 4B chạy cục bộ, cùng mã băm với phép đo trước, cửa sổ 4.096 token, giới hạn sinh 2.048 token, nhiệt độ 0, seed 42. Mỗi cấu hình chạy một lần trên mỗi ca. Cả hai cách cùng dùng bộ sàng lọc tĩnh. NP-Guard đối chiếu lại các chính sách đề xuất với 12 quan hệ.

## Kết quả ngoại tuyến

| Ca | Ngữ cảnh | Thời gian gọi mô hình | Sai lệch dự đoán sau sửa | Qua sàng lọc |
|---|---|---:|---|---|
| Thừa quyền | Nhắc lại đích | 33,640 s | reader vẫn được dùng 8112 và mất quyền trên 8111 | Không |
| Thừa quyền | Nhắc lại đích và truy xuất | 31,359 s | reader bị chặn đúng trên 8112 nhưng mất quyền trên 8111 | Không |
| Thiếu quyền | Nhắc lại đích | 39,094 s | publisher được dùng 8112 nhưng có thêm quyền trên 8111, reader mất quyền trên 8111 | Không |
| Thiếu quyền | Nhắc lại đích và truy xuất | 33,844 s | Không còn sai lệch trong 12 quan hệ | Có |

[Nhật ký tổng hợp](ledger-retrieval.json) ghi số token, thời gian và trường được chọn. Truy xuất tăng 83 token đầu vào ở mỗi ca so với chỉ nhắc lại đích. Không đủ số lần lặp để kết luận về tốc độ. Trong ca qua sàng lọc, lời giải thích nói reader vốn được vào vault trên 8112, trong khi chính sách lỗi chỉ cho archiver vào cổng đó. Cần đánh giá riêng nội dung giải thích.

Sau bước này, nhóm đã [kiểm chứng đề xuất vượt qua sàng lọc trên Kubernetes](ledger-retrieval-wsl.md). Tỷ lệ 1/2 là tỷ lệ qua sàng lọc tĩnh. Để kiểm tra tác dụng riêng của truy xuất cần bộ ca mới và đối chứng với cùng lượng tài liệu cố định, cùng cấu hình mô hình. Không dùng các kết quả này để quyết định CI hoặc tự áp dụng chính sách.

## Phát lại

Tại gốc kho mã với môi trường Python của dự án, đặt $source trỏ tới hai thư mục ca quan sát gốc đã giải nén, $original tới thư mục outputs của gói Qwen3 ban đầu, $data tới gói thăm dò này và $binary tới bản NP-Guard đã chốt. Thư mục kết quả phải mới.

~~~powershell
$env:PYTHONPATH = "src;."
python -m scripts.audit_ledger_focus $source $original "$data/focus" "$data/retrieval" $binary .\audit-new
~~~

Lệnh trên không gọi mô hình. Hai lệnh sinh đã chạy với cùng các đường dẫn đầu vào và hai thư mục đích riêng là `python -m scripts.ledger_focus $source $original .\focus` và `python -m scripts.ledger_focus $source $original .\retrieval retrieval`. Máy chủ cục bộ dùng cổng 11439.
