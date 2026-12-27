# RQ3 – Kiểm tra bổ sung đầu vào thay đổi chính sách trên CPU

## Câu hỏi

Bổ sung phần thay đổi chính sách có giúp Qwen2.5-Coder 1.5B vượt qua sàng lọc trong bốn ca Ledger và Relay không? Phép kiểm tra này thực hiện sau khi đã biết kết quả chính. Không cộng chung với kết quả của Phụ lục G.

## Đầu vào và điều kiện chạy

- Ngày 27/12/2026, mã 187c712c, Ollama 0.40.16 trên máy cục bộ. Mã băm mô hình, phiên bản và thời điểm bắt đầu UTC nằm trong [bản tổng hợp](cpu-diff-check.json).
- Mỗi ca sinh hai lần, một lần mỗi điều kiện. Hai điều kiện dùng cùng TAM, chính sách lỗi, nhãn, giao thức, cổng, nghĩa vụ kết nối và sai lệch đích suy ra từ OAM. Có mã băm OAM, không gửi toàn bộ nhật ký thăm dò. Thứ tự hai điều kiện đảo luân phiên giữa các ca.
- Chỉ nhóm bổ sung nhận trường reconstructedGitDiff. Dùng git diff --no-index trên hai bản YAML chuẩn hóa của chính sách nền và chính sách lỗi đã lưu, giữ ba dòng ngữ cảnh. Đây là chênh lệch dựng lại từ cấu hình, chưa lấy trực tiếp từ PR. Chính sách trước thay đổi có thể gợi ý lời giải.
- Cả hai điều kiện đặt num_gpu bằng 0, nhiệt độ 0, seed 42, ngữ cảnh 8.192 token và giới hạn sinh 2.048 token. Tổng cộng 204 lần đọc thông tin mô hình đang chạy đều ghi nhận 0 byte VRAM. Cửa sổ ngữ cảnh ở phép đo trước là 4.096 token. Không so sánh trực tiếp hai đợt để suy ra tác động riêng của Git.

## Kết quả

Cả 8 phản hồi đều kết thúc bình thường và chứa đối tượng chính sách có thể ghi thành YAML rồi đọc lại. Bảng ghi dự đoán tĩnh trên TAM, mỗi ô gồm trạng thái sửa lỗi đích và số sai lệch mới.

| Ca | Không bổ sung | Có phần thay đổi |
|---|---|---|
| port-union | Sửa đích, thêm 1 | Sửa đích, thêm 3 |
| peer-intersection | Còn lỗi đích, thêm 1 | Còn lỗi đích, thêm 1 |
| extra-peer | Còn lỗi đích, thêm 2 | Còn lỗi đích, thêm 2 |
| lost-port | Còn lỗi đích, thêm 2 | Còn lỗi đích, thêm 2 |

Ví dụ port-union cần chặn reader đến journal qua TCP 8112. Cả hai đề xuất cũng chặn publisher trên cổng này. Đề xuất có phần thay đổi còn chặn reader và publisher qua TCP 8111.

Tỷ lệ qua sàng lọc là 0/4 ở mỗi điều kiện. Không có đề xuất được gửi đến Kubernetes nên không tính tỷ lệ API chấp nhận trên số đã gửi. Chênh lệch tổng số sai lệch mới (6 và 8) xuất phát từ một ca. Không đủ cơ sở kết luận thông tin Git giúp ích hay gây hại nói chung. Không có phép đo mới trên cụm.

## Tái lập

Gói NetPolGuard-CPU-Git-27.zip chứa 26 tệp, gồm run.json, summary.json và ba tệp cho từng lần sinh (yêu cầu, phản hồi thô, mẫu VRAM). SHA-256 của ZIP là `607368f4f75ba55e23a7ddaf967eae59f26649a0808b9af08defce3c1663e58c`.

Từ kho mã, dùng hai thư mục dữ liệu gốc đã lưu của Ledger và Relay. Giải nén ZIP vào thư mục riêng. Chế độ audit dựng lại đầu vào, so sánh dấu vân tay, chạy sàng lọc lại từ phản hồi đã lưu và đối chiếu toàn bộ bản tổng hợp. Không cần khởi động Ollama để kiểm tra lại.

~~~powershell
$env:PYTHONPATH = "src;.;tests"
python -m scripts.cpu_diff_check audit ../ledger-rule-source D:/NPG-WSL/relay-20261224-233806 ../cpu-diff27
~~~

Để sinh lại, thay audit bằng run và chọn thư mục đầu ra chưa tồn tại. Cần đúng phiên bản mô hình cục bộ trên cổng 11439. Không ghi đè dữ liệu lần trước.
