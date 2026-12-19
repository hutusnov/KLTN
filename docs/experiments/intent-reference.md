# RQ1 – Cụm có thể thực thi đúng một chính sách cấp sai quyền

Trong ca `online-boutique/extra-peer`, TAM yêu cầu chặn nguồn ngoài đến adservice qua TCP 9555 (r017). Chính sách nền chặn kết nối này. Quy tắc mới cho phép thêm nguồn ngoài và phép thử thực tế kết nối được. Ở vị trí 6 của vòng đầu, một cặp Pod ở quy mô nhỏ và cả ba cặp Pod ở quy mô vừa đều kết nối thành công. Vì vậy cụm thực thi đúng quy tắc mới, nhưng ứng dụng bị thừa quyền so với TAM.

## Thay chuẩn đối chiếu, giữ nguyên quan sát

Nhóm dùng lại vòng đầu của [quy mô nhỏ](s2-small-r1/README.md) và [quy mô vừa](s2-medium-r1.md). Mỗi quy mô có cùng 18 ca, gồm 16 ca gây sai lệch theo nhãn sơ bộ và hai ca đối chứng. Mỗi ca lấy 47 quan hệ từ phép đo toàn ma trận của hai ứng dụng. Loại r008 của TeaStore trong cả ba cách so sánh vì [phép chiếu trực tiếp](npguard-comparison.md) không tách được nguồn và đích cùng tên. Vẫn giữ r008 của Online Boutique. Mỗi quy mô có 846 tổ hợp ca và quan hệ.

| Mốc so sánh với kết nối thực tế | Câu hỏi | Ca có cảnh báo ở quy mô nhỏ | Ca có cảnh báo ở quy mô vừa |
|---|---|---:|---:|
| TAM cố định | Kết nối còn đúng kỳ vọng đã khai báo không? | 16/18 | 16/18 |
| Dự đoán từ chính sách nền | Kết nối có khác quyền theo cấu hình ban đầu không? | 16/18 | 16/18 |
| Dự đoán từ chính sách sau thay đổi | Cụm có thực thi khác cấu hình mới không? | 0/18 | 0/18 |

Ở mỗi quy mô, hai dòng đầu cùng chỉ ra 4 lượt thừa quyền và 12 lượt thiếu quyền. Dòng cuối có 846/846 tổ hợp khớp. Không thể diễn giải 0/18 là một công cụ bỏ sót 16 lỗi. Ba phép đối chiếu trả lời các câu hỏi khác nhau.

## Giới hạn khi diễn giải

- Trong phạm vi này, dự đoán của NP-Guard từ cấu hình nền trùng TAM. Đối chiếu tĩnh cấu hình mới với TAM cũng chỉ ra đúng 16 sai lệch trên. Chưa có bằng chứng rằng thăm dò phát hiện thêm sai lệch so với phân tích tĩnh trong tập này.
- Thiết kế tách nơi khai báo kỳ vọng khỏi chính sách đang sửa. Điều này không chứng minh TAM được xây dựng độc lập với cấu hình nền hoặc luôn đúng nghiệp vụ. Nếu yêu cầu thay đổi hợp lệ, người phát triển cần rà soát TAM.
- Đây là phân tích lại cùng quan sát, không tạo thêm ca độc lập, không thay hai lượt đọc nhãn và không đo độ chính xác của illuminatio hay Kubesonde. Xem [phạm vi từng công trình](../../literature/related-work-matrix.md), đặc biệt L1 mục 3.3 và P7 mục 2.4–2.5.

## Tái lập

Đặt hai gói NetPolGuard-NPGuard-static-1712.zip và NetPolGuard-NPGuard-medium-R1-1812.zip trong thư mục archives. Dùng thư mục dữ liệu thô của vòng đầu quy mô nhỏ và bốn đợt quy mô vừa đã giải nén. Chạy từ gốc kho mã với src trong PYTHONPATH.

```text
python -m scripts.compare_intent_reference archives result.json small/out recovered/out m06/out m10/out m14/out
```

Chương trình kiểm tra SHA-256 của hai gói, đối chiếu cấu hình đã phân tích với từng ca, dựng lại OAM từ bằng chứng, yêu cầu các cặp Pod của mỗi quan hệ cho cùng kết quả rồi mới thay chuẩn so sánh. [Kết quả từng ca](intent-reference.json) lưu mã lượt đo của từng ứng dụng và chênh lệch theo TAM, nền, cấu hình mới và so sánh tĩnh giữa cấu hình mới với TAM. Không gọi cụm trong bước này.

## Khi yêu cầu kết nối thay đổi

Giả sử nhóm phát triển duyệt việc chuyển kết nối từ client đến beta từ TCP 8080 sang TCP 8081. Bảy quan hệ còn lại giữ nguyên. Nếu chỉ so với trạng thái trước, việc chuyển đúng cổng vẫn tạo ra hai khác biệt. TAM cho biết khác biệt nào phù hợp với yêu cầu đang áp dụng.

| TAM | Cổng chính sách cho phép | TCP 8080 | TCP 8081 |
|---|---|---|---|
| Cũ | 8080 | Khớp | Khớp |
| Mới | 8080 | Thừa quyền | Thiếu quyền |
| Cũ | 8081 | Thiếu quyền | Thừa quyền |
| Mới | 8081 | Khớp | Khớp |

[Lượt chạy 50509485882](https://github.com/hutusnov/KLTN/actions/runs/50509485882) tại 9b3c4e60 dùng hai cụm kind đơn nút, Kubernetes 1.33.0 và Cilium 1.18.3. Mỗi cách bố trí (chung hoặc tách không gian tên) có tám lượt gồm kiểm tra khi mở kết nối, xác nhận nền, hai chiến lược với TAM mới trước và sau chuyển cổng, kiểm tra chính sách mới với TAM cũ và khôi phục nền. Thứ tự hai chiến lược đảo giữa hai cụm. Tổng cộng 16 lượt × 9 quan hệ = 144 lần thăm dò, mỗi quan hệ thử một lần, giới hạn một giây.

Cả hai cách bố trí cho kết quả như bảng. Trong cả bốn lượt S2, thay đổi TAM khiến bộ lập kế hoạch kiểm tra đủ 9/9 quan hệ (`tam-changed`), nên mức giảm số lần thăm dò là 0%. Hai lượt khôi phục đều khớp. Đây là tình huống tổng hợp riêng, không cộng vào 18 ca EC2. Kết quả phụ thuộc vào việc người khai báo cập nhật đúng TAM.

[Thông số, mã lượt và SHA-256](intent-revision-runtime.json). Sau khi giải nén từng gói vào thư mục tương ứng, kiểm tra lại bằng các lệnh sau.

```text
python -m scripts.intent_revision_trial single single/trial
python -m scripts.intent_revision_trial split split/trial
```
