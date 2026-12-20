# 8.3 · So sánh bản vá trên hai ca nhiều nguồn

## Câu hỏi và thiết kế

Khi một chính sách Ingress làm mất nhiều kết nối, mô hình và bộ quy tắc có khôi phục cùng các quyền trong TAM hay không? Ngày 20/12/2026, dùng mã [b7a9fc76](https://github.com/hutusnov/KLTN/commit/b7a9fc76) và hai OAM có sẵn từ [TeaStore](https://github.com/hutusnov/KLTN/actions/runs/50497948753) và [Online Boutique](https://github.com/hutusnov/KLTN/actions/runs/50513193296). Sinh mới hai đề xuất bằng quy tắc và hai bằng mô hình. Mỗi cặp nhận cùng chính sách, TAM, OAM và toàn bộ cảnh báo. Giữ phản hồi đầu tiên. Đây là thử nghiệm phát triển ngoại tuyến.

## Kết quả

| Đích | Quan hệ đã sai | TAM | Quy tắc | Qwen3 4B |
|---|---|---:|---|---|
| Recommender | r008, r013 | 21 | 2 quy tắc | 1 quy tắc, 2 nguồn |
| Product Catalog | r006, r012, r016 | 27 | 3 quy tắc | 1 quy tắc, 3 nguồn |

Cả hai phương pháp tạo đề xuất hợp lệ về cấu trúc ở 2/2 ca. Theo [phép chiếu tĩnh](scores.json), mỗi phương pháp giải quyết 5/5 cảnh báo, không phát sinh cảnh báo mới trên 43 quan hệ còn lại. Hai cặp đều khác nội dung chính sách nhưng trùng tập bộ chọn nguồn và cổng TCP khi tách từng quy tắc. Hai giải thích của mô hình đều [kết thúc giữa câu](model.md).

Chưa áp bốn đề xuất mới lên cụm. Tỷ lệ Kubernetes chấp nhận, sửa đúng thực tế và không gây sai lệch mới trên cụm đều chưa xác định. Không chuyển kết quả giữa hai chính sách khác mã băm.

## Bằng chứng thực thi tách biệt

Chính sách theo quy tắc trùng mã băm với hai lượt [TeaStore](https://github.com/hutusnov/KLTN/actions/runs/50500956968) và [Online Boutique](https://github.com/hutusnov/KLTN/actions/runs/50516726071). Trong [hồ sơ lịch sử](../../experiments/rq3-history.md), mức khớp tăng từ 19/21 lên 21/21 và từ 24/27 lên 27/27. Tuy vậy, 5 và 9 kết nối bổ sung được nền cho phép vẫn bị chặn sau sửa. Đây là giới hạn của phạm vi TAM. Cần xác nhận yêu cầu nghiệp vụ trước khi mở rộng quyền.

Ở [lab cục bộ trước đó](https://github.com/hutusnov/KLTN/blob/d094b85d/docs/sprint-8/local-lab/README.md), mỗi phương pháp sửa đúng 2/2 ca đơn giản, không có sai lệch mới trong ba quan hệ, hoàn tác trở về 2/3 khớp. Không cộng các ca này vào thí nghiệm nhiều nguồn.

## Tái lập và điều kiện chốt

Xem [lệnh và nguồn đầu vào](reproduce.md), [chương trình](paired.py) và [tiêu chí E4](quality.md). Chưa khóa bộ đánh giá chính. 30 ứng viên E4 có trùng lặp về dạng sai lệch. Cần tập tách biệt, nhãn được rà soát, cụm cách ly, duyệt bản vá, đo lại nền, lỗi, sau sửa và hoàn tác. Không dùng hai ca thí điểm làm ước lượng cho tập độc lập.
