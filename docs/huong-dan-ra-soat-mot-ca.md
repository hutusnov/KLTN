# Làm thử một ca: TeaStore case-01

Đây là bài giải mẫu, không phải biên bản rà soát của Tú hoặc Việt. Ai đã đọc bài này phải ghi đã xem lời giải của `teastore/case-01`; không tính ca đó là đánh giá mù độc lập. Các ca còn lại tự làm trước khi mở bảng nhãn ứng viên.

## 1. Mở đúng các file

Gói dùng chung: [extended-v2-review-20261210-01](../results/extended-v2-review-20261210-01/README.md).

| File trong `inputs/teastore/` | Đọc để biết gì? |
|---|---|
| `tam.json` | Nhóm muốn kết nối nào được phép, kết nối nào bị chặn |
| `app.json` | Namespace và nhãn Pod trong `Deployment.spec.template.metadata.labels` |
| `baseline.json` | Chính sách ứng dụng trước biến đổi |
| `control-policies.json` | Chính sách đối chứng cùng có hiệu lực |
| `case-01/after.json` | Toàn bộ chính sách ứng dụng sau biến đổi, không phải một patch để cộng thêm vào baseline |

Trạng thái trước = baseline + control-policies. Trạng thái sau = after + control-policies. Không cộng cả baseline và after vì sẽ giữ lại quyền cũ và suy sai kết quả.

## 2. Đọc ý định và danh tính trước

Trong TAM, tìm `r010`:

```json
{"source":"teastore-webui","destination":"teastore-auth","port":8080,"protocol":"TCP","expected":"allow","id":"r010"}
```

Đọc thành câu: **webui phải kết nối được tới auth qua TCP/8080**. `expected` là yêu cầu đặt ra, không phải kết quả đo. Trong `app.json`, Pod của webui có `npg-application: teastore`; Pod auth có cả `app: teastore`, `run: teastore-auth`, `npg-application: teastore`. Cả hai ở namespace `kltn-s4-teastore`.

## 3. Đọc policy nền theo từng phần

Tìm policy `app-teastore-auth` trong `baseline.json`. Dưới đây là cùng cấu hình viết bằng YAML cho dễ đọc; file gốc vẫn là JSON:

```yaml
metadata:
  name: app-teastore-auth
  namespace: kltn-s4-teastore
spec:
  podSelector:
    matchLabels:
      app: teastore
      run: teastore-auth
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector:
            matchLabels:
              npg-application: teastore
      ports:
        - port: 8080
          protocol: TCP
```

Đọc theo thứ tự:

1. `metadata.namespace`: policy nằm trong namespace nào.
2. `spec.podSelector`: chọn Pod chịu chính sách, ở đây là **auth**, không phải nguồn webui. Hai nhãn phải cùng khớp.
3. `policyTypes: [Ingress]`: xét chiều kết nối đi vào Pod được chọn; không phải tài nguyên Ingress dùng định tuyến HTTP.
4. `ingress[].from[].podSelector`: chọn nguồn được phép; ở đây webui có nhãn phù hợp và cùng namespace.
5. `ports`: kết nối phải phù hợp TCP/8080.

Trong một rule, nguồn và cổng cùng phải thỏa. Các rule/policy cấp quyền có tính cộng gộp; phải đọc mọi policy chọn Pod. Một kết nối cũng phải được phép ở chiều egress của nguồn. Đây là các quy tắc trong tài liệu Kubernetes, mục [The NetworkPolicy resource](https://kubernetes.io/docs/concepts/services-networking/network-policies/#the-networkpolicy-resource), [Behavior of to and from selectors](https://kubernetes.io/docs/concepts/services-networking/network-policies/#behavior-of-to-and-from-selectors) và [The two sorts of pod isolation](https://kubernetes.io/docs/concepts/services-networking/network-policies/#the-two-sorts-of-pod-isolation).

Trong bundle này không có policy loại Egress. Phía nguồn không bị các policy của bundle hạn chế egress; baseline cho webui vào auth TCP/8080. Đây là lập luận trong phạm vi cấu hình đã cung cấp, không khẳng định không có chính sách khác trên một cụm bất kỳ.

## 4. Tìm phần thay đổi và kiểm tra policy còn lại

Trong `case-01/after.json`, policy `app-teastore-auth` đổi điều kiện nguồn thành:

```yaml
from:
  - podSelector:
      matchLabels:
        npg-application: nonexistent
```

Webui có giá trị `teastore`, không phải `nonexistent`, nên không nhận quyền từ rule này. Selector đích vẫn chọn auth.

Chưa kết luận ngay: đọc `control-policies.json`. Policy `npg-witness-access` cũng chọn auth nhưng chỉ cấp quyền cho nguồn có `npg-helper: npg-witness`. Webui không có nhãn đó. Policy sentinel chọn Pod sentinel, không chọn auth. Các policy ứng dụng khác chọn các đích khác.

Vậy không có rule còn hiệu lực nào cấp quyền cho webui tới auth TCP/8080 trong trạng thái sau. **TAM muốn allow nhưng policy sau biến đổi dẫn tới deny → r010 là `under-permission` (thiếu quyền).** Đây là nhãn suy ra từ cấu hình, chưa phải quan sát runtime của gói mới.

Kiểm tra thêm `r015`: outsider → auth TCP/8080, TAM là deny. Outsider không khớp nguồn được cấp quyền ở cả trước và sau; kết quả mong muốn vẫn được giữ, nên `match`.

19 quan hệ còn lại không có auth làm đích. Thay đổi này chỉ sửa nguồn trong policy ingress chọn auth; các chính sách và danh tính liên quan tới các đích khác không đổi. Sau khi xác nhận baseline của từng quan hệ phù hợp TAM, các quan hệ đó giữ `match`. Không suy rằng mọi ca chỉ ảnh hưởng một quan hệ.

## 5. Điền phiếu thế nào?

Tú dùng `forms/slot-1`, Việt dùng `forms/slot-2`; đây là đề xuất chia file để tránh sửa đè. Mỗi người sao chép phiếu sang thư mục riêng, giữ phiếu gốc trống. Ví dụ Việt dùng PowerShell tại gốc repo:

```powershell
New-Item -ItemType Directory -Path review-responses/viet -ErrorAction Stop
Copy-Item results/extended-v2-review-20261210-01/forms/slot-2/*.json review-responses/viet/
```

Nếu thư mục đã tồn tại, mở bản đang làm, không chạy lại để ghi đè. Không cần Python, Kubernetes hay AWS để đọc và điền JSON; có thể dùng VS Code.

| Trường | Cách điền |
|---|---|
| `reviewer` | Tên người thực sự thực hiện |
| `reviewedAt` | Thời gian thực sự hoàn thành; chưa xong thì giữ null |
| `priorExposureToCandidateLabels` | Ghi rõ đã đọc lời giải TeaStore case-01; có xem ca khác không |
| `inputManifestSha256` | Giữ nguyên để truy vết đúng bộ đầu vào |
| `baselineMatchesIntent` | Chỉ ghi true khi đã xét đủ TAM nền; bài giải r010 chưa đủ để ký cả baseline |
| `baselineReasoning` | Lập luận cho cấu hình nền, các trường hợp chưa chắc |
| `cases[].apiValid` | Nhận định cấu trúc policy hợp lệ; ghi rõ chưa có API dry-run của người rà soát |
| `cases[].category` | Với ca mẫu: `valid-changing` |
| `cases[].independentLabels` | Với ca mẫu: r010 = `under-permission`, 20 quan hệ còn lại = `match`, sau khi kiểm tra baseline |
| `cases[].reasoning` | Ghi lập luận selector, nguồn, cổng và policy đối chứng như phần 4; ghi đây là làm theo ví dụ |
| `cases[].uncertainties` | Những điều chưa xác định được; không tự điền nhãn cho đủ |
| `decision`, `evaluationEligible` | Giữ `pending`, false; việc điền một phiếu chưa phải nghiệm thu bộ nhãn |

Ví dụ nội dung riêng phần lập luận của ca mẫu:

```json
{
  "caseId": "case-01",
  "apiValid": true,
  "category": "valid-changing",
  "reasoning": "Bài làm theo ví dụ: webui mang npg-application=teastore, không khớp nonexistent. Policy witness chỉ cấp quyền cho npg-witness. Auth vẫn được chọn bởi policy ingress. r010 thiếu quyền; r015 vẫn bị từ chối. Các đích khác không đổi; cần kiểm tra baseline trước khi kết luận các quan hệ còn lại khớp.",
  "uncertainties": "Chưa thực hiện API dry-run hoặc phép đo runtime trong lần đọc này. Đã xem lời giải case-01, không tính là rà soát mù."
}
```

Đây chỉ là trích đoạn minh họa: giữ trường `independentLabels` đủ 21 quan hệ trong phiếu thật. Các ca chưa làm giữ null. Đừng đặt tên và thời gian giả vào bài mẫu.

## 6. Việt lấy tài liệu và gửi bài làm

Khi thư mục Git hiện tại không có thay đổi chưa lưu:

```powershell
git fetch origin
git switch feature/remediation-multiport
git pull --ff-only origin feature/remediation-multiport
git switch -c feature/viet-label-review
```

Nếu chưa có nhánh local: dùng `git switch --track origin/feature/remediation-multiport` thay lệnh switch đầu. Nếu có thay đổi đang làm, commit hoặc cất riêng trước; không reset/xóa file.

Sau khi tự hoàn thành phiếu, commit chỉ thư mục câu trả lời của mình và tạo PR. Hai người không mở bài nhau hoặc `candidate-labels/` trước khi lưu bản nhận định riêng. Sau đó đối chiếu, ghi bất đồng, cách giải quyết và mức độ độc lập thực tế. Ca đã giải mẫu vẫn có ích để học cách làm, nhưng không dùng nó làm bằng chứng rà soát mù.
