---
name: so-do-eraser-kltn
description: Soạn và chỉnh code sơ đồ Eraser cho báo cáo KLTN, đối chiếu nội dung báo cáo và mã nguồn khi cần; ưu tiên sơ đồ học thuật dễ đọc, chữ trong ô và code dán trực tiếp lên Eraser.
---

# Sơ đồ Eraser cho báo cáo KLTN

## Đầu ra và phạm vi

- Mặc định trả code Eraser trong một khối `text` để người dùng copy vào web. Không tự tạo ảnh, SVG, Word, script render hoặc chuyển công cụ khi người dùng chỉ yêu cầu code.
- Chỉ thêm một câu hướng dẫn chọn loại sơ đồ khi cần. Không giải thích dài, không tự thêm legend, ghi chú hoặc namespace minh họa.
- Chỉ tạo/cập nhật file khi được yêu cầu. Nếu người dùng chỉ muốn đoạn code, không cần sửa project.
- Áp dụng các sở thích dưới đây cho sơ đồ báo cáo của project này; yêu cầu cụ thể mới của người dùng được ưu tiên.

## Đối chiếu nội dung

Đọc đoạn báo cáo chứa hình, chú thích hình và đoạn giải thích liền trước/sau. Xác định hình phục vụ cơ sở lý thuyết, thiết kế dự kiến hay hiện thực đã kiểm chứng. Không biến hình lý thuyết thành kiến trúc tổng thể hoặc đưa các tính năng chưa làm vào như kết quả đã đạt.

Khi người dùng yêu cầu lấy GitHub mới nhất, kiểm tra remote và trạng thái local, fetch rồi đọc commit/nhánh liên quan. Giữ thay đổi chưa commit; không tự reset, ghi đè hoặc merge chỉ để đọc phiên bản mới. Nêu đúng commit đã đối chiếu, phân biệt fetch với merge vào workspace. Không mặc định bản mới nhất nằm trên main.

## Phong cách mặc định

- Nền trắng, nét đen mảnh, khối phẳng, không bóng đổ, không icon trang trí.
- Tên thành phần ngắn, tiếng Việt dễ hiểu; thuật ngữ Kubernetes giữ nguyên khi dịch gây khó hiểu.
- Tên như “Pod nguồn”, “Service”, “EndpointSlice” phải nằm **trong ô chữ nhật**, không dưới biểu tượng.
- Dùng `direction right` cho quan hệ nguồn–đích; chọn hướng khác nếu sơ đồ tuần tự/quy trình đọc tốt hơn.
- Bỏ khung nhóm nếu chỉ làm tiêu đề lệch góc hoặc gây thừa nội dung. Không thêm `Namespace: demo` khi namespace không phải trọng tâm hình.
- Nhãn trên cạnh chỉ giữ thông tin có ý nghĩa như cổng, giao thức, selector. Yêu cầu “bỏ chữ vào ô” thường chỉ tên thành phần; không tự chuyển mọi nhãn cạnh vào ô hoặc xóa ngữ nghĩa cạnh.
- Phân biệt đường lưu lượng và quan hệ tham chiếu bằng nét liền/nét đứt. Khi người dùng không muốn legend, giữ quy ước nhất quán và giải thích trong báo cáo nếu được yêu cầu.

## Chọn đúng chế độ Eraser

**Flow Chart** là lựa chọn mặc định khi cần hộp chữ nhật có chữ bên trong. Khai báo node bằng `shape: rectangle`, không dùng icon. Dùng:

```text
direction right
colorMode outline
styleMode plain
typeface clean

Source [label: "Pod nguồn", shape: rectangle, color: black]
Service [label: "Service", shape: rectangle, color: black]
Source > Service: TCP 80 [color: black]
```

Code không tự chuyển loại sơ đồ. Nếu ảnh người dùng vẫn ghi **Architecture Diagram / Cloud Architecture**, chỉ ra đây là nguyên nhân chữ còn dưới biểu tượng. Hướng dẫn tạo/chọn **Flow Chart** rồi dán code, thay vì lặp lại cùng đoạn code và hứa sẽ sửa được. Không đoán vị trí nút nếu giao diện không thể hiện; xác minh tài liệu khi cần.

Architecture Diagram phù hợp khi người dùng thực sự muốn icon và nhãn ngoài icon. Không chọn chỉ vì nội dung nói về kiến trúc Kubernetes. Với sơ đồ trình tự, cân nhắc Sequence Diagram theo yêu cầu báo cáo.

## Font chữ

Theo cú pháp Eraser đã đối chiếu, `typeface` hỗ trợ `clean`, `mono`, `rough`; không tự bịa `fontFamily`, `fontSize` hoặc `typeface Times New Roman` trong DSL. Kiểm tra lại tài liệu chính thức khi người dùng hỏi tính năng hiện hành hoặc cho bằng chứng giao diện mới.

Ảnh raster chỉ cho phép nhận diện font gần đúng. Nói “rất giống Times New Roman” khi chưa có file nguồn xác nhận; không khẳng định chỉ từ hình dáng chữ. Nếu người dùng yêu cầu Times New Roman nhưng vẫn chỉ muốn code Eraser, nói ngắn giới hạn và giữ cú pháp hợp lệ. Không tự chuyển sang tạo SVG/ảnh để thay yêu cầu.

## Ngữ nghĩa Hình 2.1: Service và Pod

- `app=api` là ví dụ nhãn Pod (khóa `app`, giá trị `api`), không phải tên tài nguyên bắt buộc. Có thể ghi “Pod 1 (app=api)” thay cho khung nhóm chỉ mang tên nhãn.
- Service dùng selector để xác định tập Pod. **Không gắn `selector app=api` lên cạnh Service–EndpointSlice**: điều này dễ gây hiểu sai Service dùng selector đó để chọn EndpointSlice.
- EndpointSlice lưu thông tin điểm cuối; không là trạm trung chuyển gói tin. Liên hệ Service–EndpointSlice là quan hệ metadata, khác với quan hệ selector chọn Pod.
- Luồng khái niệm: Pod nguồn → Service → một trong các Pod đích. Hai nhánh tới hai Pod là các khả năng lựa chọn, không biểu diễn broadcast.
- Ví dụ Service port 80 → targetPort 8080 phải nhất quán với nhãn cạnh tới Pod. Service là điểm truy cập trừu tượng, không phải một Pod proxy vật lý.
- Hình cơ sở lý thuyết về Service không chứng minh bộ probe NetPolGuard đo Service VIP; phải đối chiếu code trước khi nói về hành vi bộ probe.
- Khi bỏ khung nhóm, giữ ý nghĩa selector bằng nhãn trong ô Service hoặc cạnh tham chiếu tới Pod nếu bố cục cho phép. Không đổi ý nghĩa kỹ thuật chỉ để giảm số đường nối.

## Kiểm tra trước khi trả code

Đúng loại sơ đồ; đúng cú pháp tương ứng; tên node duy nhất; các cạnh tham chiếu tới node đã khai báo; chữ tiếng Việt rõ; không chú giải hoặc khung thừa; không nhầm cạnh dữ liệu với lưu lượng; không thêm tính năng ngoài báo cáo. Chưa render trên Eraser thì không tuyên bố đã kiểm tra bố cục thực tế. Tự động bố trí có thể cần người dùng kéo chỉnh, không hứa vị trí tuyệt đối chỉ từ `direction`.

## Tài liệu để tra khi cần

- [Flow chart syntax](https://docs.eraser.io/flow-chart-syntax)
- [Architecture diagram syntax](https://docs.eraser.io/architecture-diagram-syntax)
- [Styling](https://docs.eraser.io/styling)
- [Kubernetes Service](https://kubernetes.io/docs/concepts/services-networking/service/)
- [Kubernetes EndpointSlices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
