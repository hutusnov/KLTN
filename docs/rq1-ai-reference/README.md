# RQ1 · Phân tích hỗ trợ sau rà soát

**Chỉ mở phần reference sau khi cả hai người đã nộp phiếu.** Đây là bản đọc của AI đã tiếp xúc với kết quả trước đó. Không tính là ý kiến độc lập của người thứ hai. Không chép sang answers-slot-2 hoặc dùng để thay mặt người tham gia nghiên cứu.

## Yêu cầu và cơ sở

Xét quyền TCP cho từng quan hệ TAM v1alpha1 khi thay riêng chính sách của từng ca. Quyền Ingress được hợp từ những chính sách chọn cùng Pod đích. Phải đọc cả chính sách hỗ trợ. Quan hệ không khai báo nằm ngoài phạm vi.

## Cách thực hiện và tái lập

Nguồn là gói slot-2 tạo theo bản bàn giao 011de5f8. Trong thư mục viet-slot-2/inputs của từng ứng dụng, đọc tam.json và nhãn Deployment trong app.json. So baseline.json với từng case-XX/after.json, giữ control-policies.json. Xét bộ chọn đích, nguồn, giao thức và cổng. Đối chiếu với quyền TAM để phân loại. Các ca không cộng dồn.

Từ gốc kho mã, tạo gói mới rồi giải nén riêng slot-2 vào docs/viet-slot-2. Chọn thư mục đầu ra chưa tồn tại. Script kiểm tra mã băm rồi ghi các nhận định có sẵn, không chạy NetPolGuard. Thời điểm xuất lại sẽ khác.

~~~powershell
~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.package_rq1_review ../rq1-local-packet
Expand-Archive ../rq1-local-packet/slot-2.zip docs/viet-slot-2
python docs/rq1-ai-reference/record.py ../rq1-local-copy
~~~
~~~

## Kết quả và giới hạn

Hai bản trong reference lưu lập luận theo từng ca, gồm teastore.json với 189 ô và online-boutique.json với 243 ô. Tên trường independentLabels được giữ theo mẫu. Mọi nhãn chỉ là dự kiến của AI. apiValid là nhận định về cấu trúc, chưa có xác nhận của API server. Không đo trên cụm, không phát sinh OAM mới. Giữ decision là pending và evaluationEligible là false.

Cần hai người tự điền và khai báo phạm vi đã xem. Nếu đã đọc bản hỗ trợ, ghi rõ trong priorExposureToCandidateLabels. Người điều phối quyết định khả năng sử dụng sau đối chiếu.

## Tài liệu tham khảo

- [Bàn giao](https://github.com/hutusnov/KLTN/blob/011de5f8/docs/ban-giao-viet.md)
- [Quy trình RQ1](https://github.com/hutusnov/KLTN/blob/011de5f8/research-design/rq1-review.md)
- [Kubernetes NetworkPolicy v1](https://kubernetes.io/docs/reference/kubernetes-api/policy-resources/network-policy-v1/)
