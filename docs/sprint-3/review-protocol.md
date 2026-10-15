# Quy trình rà soát nhãn mutation trước khi đóng băng benchmark

## Mục đích

Rà soát độc lập nhằm phát hiện sai sót chung giữa lập luận bằng tay, model tham chiếu và fixture. Đây là điều kiện của thiết kế nghiên cứu, chưa được thay thế bằng việc nhiều kiểm tra tự động cùng đạt.

## Đầu vào

Sử dụng bản [corpus v2](../../benchmarks/mutations/v2/corpus.json), [baseline](../../benchmarks/mutations/v2/baseline.json), [TAM](../../benchmarks/mutations/v2/tam.json), từng patch/snapshot và tài liệu đặc tả được dẫn trong [Job 3.3](../mutation-operators.md). Hash và corpus đóng băng của lượt đo phải trùng với bản được rà soát; nếu thay đổi nhãn, tạo phiên bản dữ liệu mới và không sửa bằng chứng cũ.

## Cách thực hiện

1. Mỗi người rà soát tự suy quyền trên chín relation từ baseline và mutation, trước khi đối chiếu cột nhãn ứng viên và kết quả pilot. Ghi lập luận riêng về isolation, phép hợp policy, phạm vi namespace và cả hai hướng ingress/egress.
2. Kiểm tra baseline đáp ứng TAM; phân biệt biến đổi policy với biến đổi inventory; xác định API-invalid, equivalent-on-F hoặc valid-changing. Không tạo nhãn cho quan hệ ngoài TAM.
3. Đối chiếu hai bản nhận định, ghi mọi bất đồng và cách giải quyết. Không dùng kết quả detector làm trọng tài cho ground truth.
4. Đọc evidence pilot, kiểm tra baseline trước/sau, listener, UID/IP/labels, policy revision, socket và policy drop. Chỉ ghi “được hỗ trợ bởi pilot” khi từng nhãn có bằng chứng phù hợp; mất dữ liệu giữ inconclusive.
5. Ghi người rà soát, thời gian thực, quyết định và đường dẫn biên bản. Việc chấp nhận bộ nhãn vẫn cần tách khỏi quyết định một ca có đủ điều kiện đưa vào thí nghiệm chính hay không.

## Mẫu biên bản cho một ca

```yaml
caseId: S3-001
corpusSha256: <hash bản corpus thực sự được đọc>
reviewer: <người thực hiện thực tế>
reviewedAt: <thời gian thực tế>
independentLabels: <ánh xạ đủ r1..r9 hoặc lý do API-invalid>
reasoningFile: <file lập luận độc lập>
evidenceRun: <thư mục pilot đã đọc>
disagreements: <các điểm bất đồng và xử lý>
decision: pending
evaluationEligible: false
```

Mẫu có placeholder để điền sau khi thực hiện, không phải biên bản đã ký. Hiện chưa có bản rà soát độc lập hai người trong bộ hồ sơ; tất cả ca giữ `review.decision=pending`. Các thiếu hụt runtime controls, phạm vi tính năng và khả năng khái quát được mô tả tại [Job 3.4](../ground-truth-cases.md).
