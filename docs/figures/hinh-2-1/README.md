# Hình 2.1 — Mối liên hệ giữa thành phần ứng dụng, Service và Pod đích

## Mục đích và lựa chọn cách thể hiện

Hình dùng tại mục “Service và các điểm cuối kết nối” của chương 2 trong bản báo cáo cung cấp ngày 23/10/2026. Sơ đồ quan hệ đối tượng kết hợp đường đi kết nối phù hợp vì nội dung cần phân biệt định danh logic, Service và Pod cụ thể. Sơ đồ không biểu diễn trình tự thời gian hay toàn bộ kiến trúc NetPolGuard.

Hai loại nét có thể phân biệt cả khi in đen trắng: nét liền biểu diễn đường đi lưu lượng ở mức trừu tượng; nét đứt biểu diễn quan hệ chọn hoặc tham chiếu thông tin. EndpointSlice nằm ngoài đường lưu lượng. Hai nhánh tới Pod là hai khả năng lựa chọn điểm cuối, không phải phát cùng một kết nối tới cả hai Pod.

## Sản phẩm và cách sử dụng

- `hinh-2-1.drawio`: bản gốc chỉnh sửa từng ô, chữ và mũi tên. Mở diagrams.net, chọn **File → Open From → Device**, rồi chọn file này. Các đường nối có tọa độ riêng; khi dời một ô cần chỉnh lại đầu mút tương ứng.
- `hinh-2-1.svg`: bản vector, chữ vẫn rõ khi thay đổi kích thước; dùng khi trình soạn thảo hỗ trợ SVG.
- `hinh-2-1.png`: ảnh 3600 × 2400 pixel, metadata 300 dpi; dùng trực tiếp trong Word bằng **Insert → Pictures → This Device**. Đặt rộng khoảng 15,5–16 cm, giữ tỷ lệ ảnh, căn giữa và dùng chế độ **In Line with Text**.

Không cần chụp màn hình draw.io. Dùng Insert Caption của Word để quản lý số hình; nếu hai ảnh Kubernetes/Pod phía trước đã được đánh số thì cần kiểm tra lại số 2.1 và các tham chiếu chéo.

## Chú thích đề xuất để chèn báo cáo

**Hình 2.1. Mối liên hệ giữa thành phần ứng dụng, Service và Pod đích.**

*Nguồn: Nhóm thực hiện tự vẽ, tổng hợp từ tài liệu Kubernetes [9], [14], [15]. Các địa chỉ và tên tài nguyên là ví dụ minh họa.*

Đoạn diễn giải sau hình:

> Hình 2.1 minh họa quan hệ logic từ thành phần frontend tới thành phần api. Pod nguồn truy cập Service api qua cổng 80; cơ chế mạng của cụm chuyển tiếp kết nối tới một điểm cuối phù hợp trên cổng 8080. Bộ chọn của Service xác định tập Pod theo nhãn, còn EndpointSlice lưu thông tin về các điểm cuối. Các quan hệ chọn và tham chiếu được thể hiện bằng nét đứt, tách khỏi đường lưu lượng nét liền. Vì mỗi kết nối chỉ sử dụng một điểm cuối, kết nối thành công qua Service không tự chứng minh mọi Pod phía sau đều truy cập được.

## Phạm vi và tính đúng đắn

- Ví dụ dùng Service ClusterIP có selector, hai Pod cùng namespace và đều sẵn sàng; không khái quát sang headless Service hoặc Service không selector.
- Nhãn `service-name=api` trong hình là cách viết gọn của `kubernetes.io/service-name: api` trên EndpointSlice. Trong trường hợp minh họa, Kubernetes duy trì EndpointSlice tương ứng với Service và Pod được chọn.
- Service là đối tượng trừu tượng, không phải một Pod trung gian. Hình lược bỏ kube-proxy/eBPF, định tuyến, NAT, DNS và đường phản hồi để tập trung vào các mức định danh.
- Hai dòng `IP:8080` biểu diễn điểm cuối ở mức khái niệm, không mô phỏng cấu trúc YAML nguyên văn của EndpointSlice.
- Đường đi qua Service ở đây phục vụ cơ sở lý thuyết. Không được dùng hình để tuyên bố bộ probe hiện tại của NetPolGuard đo Service VIP: bộ probe hiện tại đo Pod IP; thiết kế riêng thuộc chương 3.
- IP, tên, số bản sao và cổng là dữ liệu minh họa, không phải số liệu từ thực nghiệm TeaStore hoặc Online Boutique.

## Tái lập và kiểm tra

Script: [`scripts/build_figure_2_1.py`](../../../scripts/build_figure_2_1.py). Script dùng Python 3.12 và Pillow 12.0.0 (cài riêng tại `tmp/figure-tools`), font Arial có sẵn trên Windows. Không thay đổi dependency của NetPolGuard.

```powershell
.\.venv\Scripts\python.exe scripts/build_figure_2_1.py --output docs/figures/hinh-2-1-new
```

Output phải là thư mục mới. Đã kiểm tra trực quan ảnh xuất: chữ tiếng Việt hiển thị đủ, nhãn không che đường nối, phân biệt rõ nét liền và nét đứt. Bản SVG và draw.io được tạo từ cùng mô hình tọa độ; file draw.io là XML không nén để có thể kiểm tra và chỉnh sửa. Chưa kiểm tra hiển thị trong bản Word báo cáo chính vì đầu vào được cung cấp là văn bản thuần.

## Tài liệu tham khảo

- [9] [Kubernetes — Service](https://kubernetes.io/docs/concepts/services-networking/service/): bộ chọn, port/targetPort và liên hệ EndpointSlice.
- [14] [Kubernetes — Pods](https://kubernetes.io/docs/concepts/workloads/pods/): Pod và không gian mạng dùng chung.
- [15] [Kubernetes — Labels and Selectors](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/): lựa chọn tập đối tượng theo nhãn.
- Tham khảo bổ sung: [Kubernetes — EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/): thông tin điểm cuối và nhãn liên kết Service. Nếu dẫn riêng tài liệu này trong báo cáo, bổ sung số thứ tự tài liệu tham khảo tương ứng.
