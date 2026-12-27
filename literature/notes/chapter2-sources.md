# Tra cứu nguồn cho Bảng 2.1 và phần thảo luận

Số trong ngoặc vuông theo NT505-NetPolGuard-Doi-chieu. Trang PDF tính từ 1, kể cả trang bìa. [Danh sách tệp](chapter2-sources.json) ghi thông tin thư mục, tên tệp, trang và SHA-256 của mười một bản đã đọc. Tệp có tiền tố NeoNPV mang tiêu đề NPV ở trang đầu.

| Nguồn | Vị trí | Nội dung có thể dẫn |
|---|---|---|
| [1] Inside Job | PDF 10, mục 4.2 | Kết hợp phân tích tĩnh và khi chạy để kiểm tra quy tắc cấu hình. |
| [2] NPV | PDF 10–11, Hình 10 | Đánh giá thời gian kiểm chứng trong tình huống tài nguyên thay đổi. |
| [3] KUBETEUS | PDF 1, 7 | Sinh chính sách theo ý định, có thông tin về đối tượng trong cụm. |
| [6] Pizzato và cộng sự | PDF 9, 23, mục 5.2 | Điều hòa ý định và chuyển thành chính sách. |
| [7] Minna và cộng sự | PDF 7, 30 | Chạy lại công cụ kiểm tra sau sửa. Tác giả nêu giới hạn chưa triển khai các gói Helm. |
| [11] Kubesonde | PDF 4–5, trang in 2040–2041, Hình 2b, mục 2.4–2.5 và 3.1 | Cấu hình có kỳ vọng, thăm dò trong Pod, thử lại khi đích chưa sẵn sàng. |
| [12] ATPG | PDF 4–5, 11, mục 4.1.1 và 8.2 | Bao phủ quy tắc chuyển tiếp vẫn có thể bỏ sót lỗi chỉ xảy ra với một số giá trị tiêu đề. |
| [19] Yoo và Harman | [PDF 3–4](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf#page=3), định nghĩa 1–3, [PDF 12](https://coinse.github.io/publications/pdfs/Yoo2010fk.pdf#page=12) | Phân biệt rút gọn bộ thử, chọn ca theo thay đổi và sắp thứ tự ưu tiên. Trang 12 trình bày giả định kiểm soát các yếu tố ngoài thay đổi đang xét. |
| [25] Bischoff | PDF 29–30, 32–33, trang in 18–19, 21–22 | Đọc chính sách từ cụm và sinh ca thử từ quy tắc. |
| [26] Kano | PDF 2 | Hỗ trợ ý định khai báo và chỉ kiểm chứng phần bị ảnh hưởng khi cấu hình thay đổi. |
| [27] Verikube | PDF 1–2, trang in 2131–2132 | Dùng đồ thị chính sách để phân tích xung đột. |

## Diễn giải của nhóm

Đã có tiền lệ cho khai báo kỳ vọng, đo từ Pod, lựa chọn theo thay đổi và kiểm tra lại sau sửa. Điểm cần đánh giá ở NetPolGuard là khả năng phát hiện sai lệch trên TAM giữ cố định khi chính sách đổi, cùng chi phí và nguy cơ bỏ sót khi chỉ thăm dò một phần. Không dùng tốc độ kiểm chứng mô hình làm số đối chứng thời gian thăm dò thực tế. Không suy ra tính mới từ việc kết hợp các bước.

Với S2, mỗi lần thay đổi cho một tập quan hệ cần đo, trong khi TAM gốc vẫn được giữ. Kết quả 80/80 ở từng quy mô EC2 chỉ phản ánh [các sai lệch quan sát trong tập đã đo](../../docs/experiments/recalculate-thesis.md). Nguồn [19] bàn về phần mềm, không chứng minh tính đầy đủ của việc chọn quan hệ mạng. Thay đổi nhãn thực tế của Pod, dịch vụ chưa sẵn sàng hoặc chính sách chưa hội tụ đều cần được xem xét khi giải thích chênh lệch. [Relay](../../docs/experiments/relay.md) minh họa trường hợp tập được chọn bằng toàn bộ TAM.

Bảng đối chiếu 11 nguồn trong Bảng 2.1, không bao gồm toàn bộ danh mục của khóa luận.
