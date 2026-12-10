# Bộ ca mở rộng ứng viên v2

Phiên bản mới từ bundle ứng dụng hiện có, **không phải bản khôi phục bộ local tháng 11**. Gồm TeaStore và Online Boutique, mỗi ứng dụng 9 ca. Không đổi ứng dụng, TAM, chính sách nền hoặc đối chứng. Chưa chạy runtime; chưa duyệt nhãn độc lập; không dùng làm kết quả accuracy chính thức.

Ba ca sẵn có: `peer-mismatch`, `extra-peer`, `equivalent-peer`. Sáu ca bổ sung theo [thiết kế đã ghi nhận](../../docs/sprint-6/chuan-bi-mutation-mo-rong-20261118.md): sai cổng, sai giao thức, mất rule, thêm rule mở, sai selector đích và mất policy ứng dụng. Policy witness vẫn giữ isolation khi app policy mất grant; vì vậy mất policy không tự động mang nhãn thừa quyền. Đổi TCP thành UDP chỉ xét hậu quả trên quan hệ TCP đã khai báo.

Nhãn ứng viên kế thừa tập quan hệ đích của các ca peer: các biến đổi mất grant dùng tập thiếu quyền; thêm rule mở dùng tập thừa quyền. Bộ sinh đối chiếu toàn bộ nhãn với mô hình tham chiếu trên một Pod từ mỗi mẫu Deployment cùng toàn bộ policy đối chứng. Kiểm tra này không độc lập với phần mềm, không chứng minh ngữ nghĩa nghiệp vụ của TAM và không thay API server hoặc phép đo thực.

## Tái lập

Đặt `PYTHONPATH=src`, chạy từ gốc repo với thư mục đầu ra chưa tồn tại:

```powershell
python scripts/prepare_extended_candidates.py --source benchmarks/applications/teastore/generated --output results/extended-rebuild-new/teastore
python scripts/prepare_extended_candidates.py --source benchmarks/applications/online-boutique/generated --output results/extended-rebuild-new/online-boutique
python -m unittest discover -s tests -p test_extended_candidates.py -v
```

Mỗi bundle có mã băm tệp và `candidate-provenance.json`. Hai kiểm thử kiểm tra cả hai ứng dụng, bảo toàn đầu vào, nhãn ở quan hệ mục tiêu, trạng thái chờ duyệt, chống ghi đè và từ chối nhãn bất nhất. Bộ sinh không gọi Kubernetes/AWS. Các nhóm lỗi trùng tập sai lệch không được tính thành cơ chế độc lập.

Tiếp theo: tạo gói rà soát không kèm nhãn ứng viên, nhận hai bản lập luận thực tế theo [quy trình](../../docs/sprint-3/review-protocol.md), xử lý bất đồng rồi khóa phiên bản trước đánh giá chính. Chưa có gói rà soát mới hoặc quyết định phê duyệt trong lần tạo này.
