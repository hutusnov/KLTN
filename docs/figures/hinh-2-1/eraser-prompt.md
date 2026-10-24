# Yêu cầu dựng Hình 2.1 trên Eraser

Dán nội dung dưới đây vào **Generate an AI Diagram**. Nếu dùng chế độ diagram-as-code, chọn Architecture Diagram rồi dán nội dung `hinh-2-1.eraser.txt` vào trình soạn mã. Mã đã đối chiếu tài liệu cú pháp Eraser, chưa render trong tài khoản Eraser của người dùng.

## Prompt

Tạo sơ đồ học thuật bằng tiếng Việt cho báo cáo khóa luận, tên “Mối liên hệ giữa thành phần ứng dụng, Service và Pod đích”.

Phong cách: nền trắng, chữ sans-serif rõ nét, khối phẳng, viền mảnh, góc bo nhẹ, không bóng đổ, không hiệu ứng 3D. Chỉ dùng xanh dương cho nguồn/Service/lưu lượng, xanh ngọc cho Pod đích, xám cho metadata. Bố cục ngang, ít giao cắt, các nhãn không đè lên đường nối, đọc được khi chèn Word rộng 16 cm. Dùng icon server/network nhỏ và đồng nhất, không dùng logo trang trí lớn.

Trong khung “Namespace: demo”, đặt bên trái một Pod nguồn thuộc thành phần frontend; ở giữa là Service api; bên phải là nhóm “Thành phần api — hai Pod sẵn sàng”, gồm api-1 và api-2 xếp dọc. Service có port 80, targetPort 8080 và selector app=api. Hai Pod đều có nhãn app=api, địa chỉ minh họa lần lượt 10.244.0.21:8080 và 10.244.0.22:8080.

Đặt EndpointSlice phía trên Service, tách khỏi đường đi lưu lượng. EndpointSlice lưu thông tin các điểm cuối của hai Pod. Service liên kết EndpointSlice; EndpointSlice tham chiếu các Pod; selector của Service xác định tập Pod theo nhãn. Dùng nét đứt màu xám cho cả ba quan hệ metadata này. Không vẽ gói tin đi qua EndpointSlice.

Dùng mũi tên nét liền xanh dương từ Pod nguồn tới Service trên TCP 80, rồi hai nhánh có thể lựa chọn tới hai Pod trên TCP 8080. Ghi rõ “Mỗi kết nối tới một Pod”, tránh khiến người đọc hiểu là phát đồng thời tới cả hai. Service là điểm truy cập trừu tượng, không vẽ như một Pod proxy vật lý.

Thêm chú giải hai loại nét ở đáy hình. Dòng chú thích ngắn: “EndpointSlice lưu thông tin; gói tin không đi xuyên qua EndpointSlice”. Tên và IP chỉ là ví dụ, không phải dữ liệu thực nghiệm. Không thêm NetworkPolicy, Cilium, CI/CD, TAM/OAM hoặc bộ probe vì hình này chỉ giải thích mô hình Service và Pod trong chương cơ sở lý thuyết.

## Kiểm tra trước khi đưa vào báo cáo

Đối chiếu lại các mũi tên sau khi AI sinh hình, đặc biệt EndpointSlice phải nằm ngoài đường lưu lượng và hai nhánh tới Pod là lựa chọn thay thế. Không dùng hình AI chưa kiểm tra làm bằng chứng kỹ thuật. Xuất SVG hoặc PNG để chèn Word; giữ caption và nguồn tham khảo trong Word như hướng dẫn ở README của hình.

Nguồn cú pháp: https://docs.eraser.io/architecture-diagram-syntax
