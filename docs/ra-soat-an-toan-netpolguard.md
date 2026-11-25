# Rà soát nguy cơ NetPolGuard trở thành điểm tấn công

## Yêu cầu và phạm vi

Rà soát tĩnh mã nguồn tại nhánh feature/local-remediation, ngày 21/11/2026. Mục tiêu là phân biệt biện pháp đã có với phần cần gia cố trước khi dùng trên cụm dùng chung. Không thực hiện kiểm thử xâm nhập, không kiểm tra RBAC đang có trên cụm, không tạo tài nguyên và không xác nhận hệ thống an toàn cho môi trường vận hành thật.

## Kết luận chính

Pod thăm dò đã được hạn chế quyền ở mức bộ chứa. Rủi ro ưu tiên cao nằm ở quyền của tiến trình điều phối: tạo Pod mang nhãn/danh tính ứng dụng và thực thi lệnh trong Pod Cilium. Kiểm tra bằng mã Python không thay thế giới hạn quyền do Kubernetes thực thi khi máy chạy hoặc thông tin đăng nhập bị chiếm quyền. Hiện nên tiếp tục dùng cụm tạm chuyên biệt, không dùng thông tin đăng nhập của cụm vận hành thật.

## Kiểm soát đã thấy trong mã

| Kiểm soát | Bằng chứng | Giới hạn |
|---|---|---|
| Pod không tự gắn token ServiceAccount; chạy UID 65532, non-root; seccomp RuntimeDefault; bỏ mọi capability; không nâng quyền; hệ thống tệp gốc chỉ đọc | src/netpolguard/runtime/dedicated.py, pod_manifest | Không loại bỏ quyền mạng mà Pod nhận từ nhãn/ServiceAccount; không bảo vệ thông tin đăng nhập của tiến trình điều phối |
| Ảnh bộ chứa cố định theo digest, giới hạn CPU/RAM, thời hạn hoạt động 3.600 giây | dedicated.py, IMAGE và pod_manifest | Giới hạn từng Pod, chưa tương đương ngân sách toàn lượt; hết thời hạn không đồng nghĩa đối tượng Pod tự được xóa |
| Readiness gate ngăn Pod trở thành điểm cuối sẵn sàng; từ chối Service phù hợp có publishNotReadyAddresses | dedicated.py, probe_record và dedicated_probe | Cần đánh giá thay đổi Service đồng thời và các cơ chế nhận diện ngoài Service tiêu chuẩn |
| Đo theo quan hệ TAM, thời gian chờ tối đa 30 giây, tối đa 5 lần thử | dedicated.py, dedicated_probe; probe.py, probe | TAM là đầu vào chức năng, chưa phải chính sách cấp phép độc lập |
| Xác minh bản vá yêu cầu namespace npg-remediation-* có nhãn remediation-sandbox, context/kubeconfig rõ ràng; kiểm tra trước/sau và khôi phục | src/netpolguard/remediation/verify.py, verify | Tên và nhãn là điều kiện phần mềm; namespace không phải ranh giới cô lập mạnh nếu người chạy có quyền rộng |
| Kiểm tra phiên bản chính sách trước thay đổi, API dry-run, thay đổi đồng thời và kết quả toàn TAM | verify.py | Kiểm chứng trong TAM không chứng minh không có ảnh hưởng ngoài TAM |

## Các vấn đề cần ưu tiên

### 1. Quyền thực thi trong Cilium và quyền điều phối — ưu tiên cao

`dedicated.py:barrier` gọi `kubectl exec` vào container cilium-agent trong kube-system để đọc chính sách và trạng thái endpoint. `snapshot` và `workload_inventory` còn đọc tài nguyên toàn cụm. Mã hiện dùng các lệnh đọc, nhưng quyền pods/exec không tự giới hạn chủ thể chỉ được chạy những lệnh đọc này. Nếu quyền đó bị chiếm, tác động có thể vượt khỏi ứng dụng thử nghiệm, tùy cấu hình quyền và Pod Cilium thực tế.

Chưa tìm thấy bộ RBAC Kubernetes chuyên biệt trong thư mục infra đã rà soát. `runtime/preflight.py` còn ghi rõ chưa kiểm tra quyền tạo/exec/xóa Pod. Đây là khoảng trống cần xác minh, không phải bằng chứng rằng mọi môi trường hiện đang cấp cluster-admin.

Hướng xử lý: lập danh sách API cần dùng cho từng vai trò; tách thăm dò, đọc trạng thái CNI và sửa chính sách. Xem xét thay quyền exec vào Cilium bằng giao diện quan sát giới hạn hoặc thành phần trung gian chỉ cung cấp dữ liệu cần thiết. Không đơn giản bỏ kiểm tra đồng bộ chính sách vì sẽ làm suy yếu độ tin cậy phép đo.

### 2. Tạo Pod mang danh tính ứng dụng — ưu tiên cao trên cụm dùng chung

`pod_manifest` sao chép nhãn và serviceAccountName của nguồn để bảo toàn tính đại diện. Token tự động đã bị tắt, nhưng quyền tạo Pod tùy ý vẫn là quyền nhạy cảm. Nếu tiến trình điều phối bị chiếm, kẻ tấn công có thể bỏ qua hàm tạo manifest và gửi yêu cầu khác bằng cùng thông tin đăng nhập.

Hướng xử lý: giới hạn namespace được phép từ cấu hình quản trị độc lập với TAM; áp dụng kiểm soát tiếp nhận tài nguyên để hạn chế loại Pod được tạo, volume, token, quyền đặc biệt và ServiceAccount. Cần đánh giá tác động tới danh tính Cilium trước khi đổi ServiceAccount hay nhãn. Không tuyên bố readiness gate ngăn được Pod chủ động truy cập dịch vụ.

### 3. Ngân sách toàn lượt và phạm vi được phép đo — ưu tiên tiếp theo

Các tham số từng lần thử đã có giới hạn. Trong các đường chạy đã đọc, chưa thấy giới hạn chung cho số Pod thăm dò, số cặp nguồn–đích hoặc tổng phép thử. Số bản sao tăng có thể làm số phép đo tăng dù TAM ít quan hệ. Cũng cần phân biệt quan hệ được TAM yêu cầu với quan hệ người vận hành được phép kiểm tra.

Hướng xử lý: tính số Pod/cặp/thử trước khi tạo tài nguyên, từ chối khi vượt ngân sách cấu hình; bổ sung danh sách namespace được phép; ghi lý do từ chối. Cấu hình ngân sách phải nằm ngoài dữ liệu TAM không đáng tin cậy. Kiểm thử việc dừng giữa chừng và thu hồi tài nguyên, không chỉ kiểm thử lượt thành công.

### 4. Ranh giới kiểm chứng bản vá — duy trì trên cụm chuyên biệt

Namespace có nhãn không tự bảo đảm cô lập khỏi các tài nguyên khác. Giữ nguyên quy tắc xác minh trên cụm tạm, dùng quyền hạn chế và bản sao ứng dụng/chính sách; không đưa thông tin đăng nhập production vào phiên kiểm chứng. Chỉ duyệt bản vá sau khi đo lại; không tự áp dụng kết quả lên hệ thống thật.

## Kế hoạch kiểm chứng tiếp theo

1. Tạo ma trận quyền từ các lời gọi kubectl, kiểm thử được phép trong namespace thử và bị từ chối ngoài phạm vi. Kiểm tra riêng pods/exec vào kube-system.
2. Thử đầu vào vượt giới hạn số Pod, quan hệ và số lần thử; xác nhận từ chối trước khi tạo tài nguyên.
3. Kiểm tra manifest thực tế sau admission: không có token hoặc volume không được phép, không bị tiêm thành phần ngoài dự kiến; kiểm tra Service không nhận Pod thăm dò.
4. Kiểm tra thao tác sửa chính sách ngoài sandbox bị Kubernetes từ chối bằng quyền thực tế, không chỉ bị mã ứng dụng từ chối.
5. Đo tải của phép thăm dò và kiểm tra thu hồi khi tiến trình bị dừng. Lưu dữ liệu mới riêng; không sửa bằng chứng cũ.

Đây là kế hoạch, chưa phải kết quả kiểm thử. Bước triển khai nhỏ nhất nên là giới hạn phạm vi/ngân sách trước khi tạo Pod và kiểm tra quyền đầu vào; thay cơ chế quan sát Cilium cần thiết kế riêng vì ảnh hưởng kiến trúc phép đo.

## Nội dung có thể đưa vào báo cáo

Bản thân công cụ kiểm thử là một thành phần cần được bảo vệ, do có quyền tạo Pod và truy cập trạng thái mạng. Thiết kế hiện đã hạn chế quyền của Pod thăm dò và kiểm chứng bản vá trong môi trường thử nghiệm. Tuy nhiên, quyền của tiến trình điều phối, đặc biệt quyền truy cập thành phần CNI, vẫn cần được rà soát theo nguyên tắc đặc quyền tối thiểu. Việc xác nhận chức năng chưa đủ để kết luận an toàn khi triển khai trên cụm dùng chung; cần bổ sung đánh giá phạm vi quyền, giới hạn tải và các tình huống công cụ bị chiếm quyền.

## Tái lập và nguồn

Đọc `src/netpolguard/runtime/dedicated.py`, `probe.py`, `runner.py`, `preflight.py` và `src/netpolguard/remediation/verify.py`; đối chiếu các kiểm thử trong `tests/test_runtime_dedicated.py` và `tests/test_remediation.py`. Lần rà soát này không chạy lại kiểm thử hoặc bật cụm; các kết luận về kiểm soát dựa trên mã nguồn, không phải bằng chứng cưỡng chế trên môi trường đang chạy.

- Kubernetes, [RBAC Good Practices](https://kubernetes.io/docs/concepts/security/rbac-good-practices/), mục Least privilege và Workload creation: quyền tạo workload có thể dẫn tới truy cập tài nguyên nhạy cảm trong namespace.
- Kubernetes, [Application Security Checklist](https://kubernetes.io/docs/concepts/security/application-security-checklist/), khuyến nghị tắt tự động gắn token khi workload không cần Kubernetes API.
- Kubernetes, [Using RBAC Authorization](https://kubernetes.io/docs/reference/access-authn-authz/rbac/), cách biểu diễn quyền và tài nguyên con như pods/exec.

Các nhận định riêng về NetPolGuard ở trên là kết quả rà soát mã của dự án, không phải kết luận của tài liệu Kubernetes.

## Cập nhật hiện thực ngày 23/11/2026

Đã bổ sung `runtime/safety.py`, tích hợp vào `dedicated_probe`, API `runtime.runner.run` và lệnh `probe`. Sau khi đọc danh sách Pod thực tế, trước khi tạo Pod hoặc đọc trạng thái Cilium, công cụ tính số Pod nguồn cần tạo (bao gồm nguồn phục vụ đối chứng) và tổng số lần thử của các quan hệ TAM đã chọn. Nếu vượt ngân sách, công cụ từ chối và lưu số đếm tại `evidence.json → safetyBudget`.

Các tùy chọn của lệnh probe:

```text
--allowed-namespaces npg-remediation-runtime
--max-probe-pods 10
--max-measurement-attempts 100
```

Đây là phần tùy chọn thêm vào lệnh probe đầy đủ có TAM, controls, context, kubeconfig và thư mục kết quả mới. Không chạy riêng ba dòng này. Mặc định tối đa 100 Pod thăm dò và 10.000 lần thử kết nối TAM; đây là giới hạn kỹ thuật ban đầu có thể cấu hình, không phải ngưỡng đã được chứng minh an toàn bằng đo tải. Danh sách namespace là tùy chọn để tương thích các lệnh hiện có: nếu bỏ qua, `scopeEnforced` là false, không được tuyên bố đã khóa phạm vi namespace.

Giới hạn số lần thử không bao gồm lưu lượng đối chứng, truy vấn Kubernetes/Cilium, tải ảnh hoặc tổng thời gian phiên. Phạm vi namespace kiểm tra các workload trong TAM, chưa phải giới hạn tất cả quyền đọc trên cụm hay sentinel đối chứng. Giới hạn ứng dụng không ngăn được người đã chiếm thông tin đăng nhập gọi kubectl ngoài công cụ. Chưa sửa kiến trúc quyền Cilium hoặc bổ sung RBAC cưỡng chế trên cụm.

Kiểm chứng cục bộ: 214 kiểm thử hiện có đạt sau thay đổi; thêm 4 kiểm thử tại `tests/test_runtime_safety.py` đều đạt. Kiểm thử mới bao gồm số cặp khi tăng bản sao, nguồn đối chứng, ngân sách không hợp lệ, phạm vi namespace không hợp lệ và xác nhận không gọi API tạo tài nguyên khi vượt ngân sách. Không bật AWS hoặc Kubernetes trong lần kiểm tra này.

Tái lập từ gốc kho, với môi trường Python đã cài dự án và PYTHONPATH=src:

```powershell
python -m unittest discover -s tests -p test_runtime_safety.py -v
```

Phần tiếp theo cần làm: kiểm tra phạm vi sentinel/controls, kiểm tra quyền trước chạy, ràng buộc ở Kubernetes admission/RBAC và đo tải trên lab chuyên biệt. Tình trạng kiểm soát trong bảng rà soát ban đầu phải được đọc cùng bản cập nhật này.

## Cập nhật ngày 24/11/2026 — phạm vi đối chứng và kiểm chứng bản vá

Đã bổ sung kiểm tra namespace của sentinel đối chứng cùng namespace của TAM trước khi đọc danh sách Pod thực tế. Nếu ngoài danh sách cho phép, lượt đo bị từ chối trước khi tạo tài nguyên; bằng chứng ghi trạng thái failed. Kiểm tra này vẫn không giới hạn các thao tác đọc trạng thái toàn cụm của cơ chế Cilium.

Luồng `remediation.verify` truyền `--allowed-namespaces` bằng đúng namespace thử nghiệm cho cả phép đo trước và sau bản vá. Vì vậy, phần xác minh bản vá sử dụng kiểm soát phạm vi ngay cả khi người chạy không nhập tham số probe bằng tay. Ngân sách mặc định của probe vẫn áp dụng; chưa cung cấp tùy chọn ngân sách riêng trên giao diện remediation.

Đã chạy toàn bộ 220 kiểm thử cục bộ: đạt. Hai ca kiểm thử bổ sung xác nhận TAM ngoài phạm vi và sentinel ngoài phạm vi bị từ chối trước khi truy vấn inventory hoặc gọi client.run. Đây là kiểm thử phần mềm với mô phỏng client, không phải phép thử RBAC trên Kubernetes. Không tạo lab AWS, không sửa dữ liệu thực nghiệm lịch sử.

Công việc còn lại: ngân sách tính cả kết nối đối chứng; kiểm thử quyền Kubernetes thực tế; xử lý quyền exec vào Cilium; đo tải/tài nguyên trên các ca độc lập. Mục tiêu khắc phục và đánh giá tổng thể vẫn chưa hoàn tất.

## Cập nhật ngân sách đối chứng ngày 24/11/2026

Bổ sung `--max-total-attempts` (mặc định 60.000) cho lệnh probe và API runtime. Khi cấu hình đối chứng tồn tại, mỗi lần thử TAM có tối đa ba phép đối chứng trước và hai phép đối chứng sau theo `controls.measured_socket`; ngân sách vì vậy tính tối đa sáu lần thử socket cho mỗi lần thử TAM. Giới hạn cũ `--max-measurement-attempts` vẫn áp dụng riêng cho TAM. Nếu vượt một trong hai giới hạn, hệ thống từ chối trước khi tạo Pod.

Bằng chứng `safetyBudget` bổ sung `controlAttemptsUpperBound`, `totalAttemptsUpperBound`, `maxTotalAttempts`; đây là dự toán trên cấu hình và inventory, không phải bộ đếm thực tế. Lượt dừng sớm có thể tạo ít kết nối hơn. Không bao gồm lưu lượng quản lý Kubernetes/Cilium, tải ảnh hoặc số gói TCP truyền lại. Giá trị mặc định không phải ngưỡng tải đã được chứng minh an toàn.

Kiểm thử bổ sung xác nhận ca 18 lần thử TAM có tối đa 90 lần đối chứng, tổng 108; ngân sách 107 bị từ chối còn 108 được chấp nhận. Kiểm thử tích hợp backend xác nhận từ chối trước khi gọi API tạo tài nguyên. Toàn bộ 222 kiểm thử cục bộ đạt; chưa đo mới trên cụm. Những ghi chú trước đó về việc chưa tính đối chứng đã được thay thế bởi cập nhật này.
