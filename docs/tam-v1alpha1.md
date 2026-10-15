> Cập nhật 13/10/2026: đã bổ sung producer runtime trong KLTN; xem [hồ sơ Sprint 2](sprint-2/README.md). Các mô tả giới hạn triển khai bên dưới phản ánh thời điểm viết đặc tả offline; hợp đồng dữ liệu vẫn được giữ.

# TAM v1alpha1 — Job 2.1

Job 2.1 cung cấp schema, validator offline, ví dụ và tests. OAM/diff (2.2) đã bổ sung trong `docs/oam-v1alpha1.md`; chưa có probe Pod (2.3), readiness (2.4) hay gọi Kubernetes API.

## Hợp đồng đầu vào

Schema chuẩn nằm tại `src/netpolguard/tam/tam-v1alpha1.schema.json`, được đóng gói cùng Python package. JSON và YAML dùng chung hợp đồng. `apiVersion: netpolguard/v1alpha1` là phiên bản tài liệu NetPolGuard, không phải CRD đã đăng ký với Kubernetes.

| Trường | Ý nghĩa |
|---|---|
| metadata.name / revision | Tên TAM và revision do tác giả khai báo; revision không tự chứng minh nội dung hay Git hash. |
| workloads[].id | ID logic ổn định để relations tham chiếu. Không đổi ID chỉ vì label thay đổi. |
| namespace / kind / name | Danh tính workload; hỗ trợ Deployment, StatefulSet, DaemonSet, Pod. Không cho hai ID trỏ cùng danh tính. |
| matchLabels | Tập nhãn nguồn/đích cần resolve, bắt buộc không rỗng ở v1alpha1. Giá trị phải là string; quote giá trị như `"on"`, `"123"`. |
| relations[].id | ID quan hệ ổn định dành cho OAM và diff về sau. |
| source / destination | ID workload trong registry của cùng TAM. Namespace nằm trong workload, không sao chép vào mỗi quan hệ. |
| port / protocol | Port số 1–65535; TCP hoặc UDP, phân biệt riêng. Chấp nhận UDP trong TAM không có nghĩa đã triển khai phép đo UDP. |
| expected | allow hoặc deny. Quan hệ không khai báo là untested, không mặc định deny. |
| rationale | Giải thích tùy chọn; nên có cho deny khi review TAM nghiệp vụ. |

Khóa kiểm tra trùng kết nối là `(source, destination, port, protocol)`, có hướng. Cùng khóa/cùng expected là duplicate; cùng khóa/khác expected là conflict. ID quan hệ khác nhau không che được trùng/xung đột. Workload cùng tên khác namespace vẫn khác nhau.

Validator có hai pha: cấu trúc JSON Schema, rồi ngữ nghĩa nội bộ. Nếu cấu trúc sai, trả lỗi cấu trúc trước; sửa rồi chạy lại để thấy lỗi tham chiếu. Lỗi có `path` dạng JSON Pointer, `code` và `message`, được sắp xếp ổn định. Root pointer là chuỗi rỗng. Các code chính: `schema.*`, `reference.dangling`, `workload.duplicate_id`, `workload.duplicate_identity`, `relation.duplicate_id`, `relation.duplicate`, `relation.conflict`, `label.invalid_key`, `input.read`, `input.value`.

Input UTF-8 tối đa 1 MiB, một document; từ chối khóa trùng, alias/merge YAML, tag không an toàn và kiểu YAML không tương thích JSON. Không tải remote schema. Không tự sửa/chuẩn hóa kỳ vọng người dùng.

## Chạy và kiểm tra

Python 3.11 trở lên; đã kiểm tra bằng Python 3.12 trong môi trường hiện tại. Ví dụ PowerShell từ root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m netpolguard validate-tam examples/tam/minimal.yaml
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

CLI trả JSON ra stdout: `valid`, `validationScope`, `issues`; exit 0 khi hợp lệ offline, exit 2 khi input/validation lỗi. Đây không phải exit code kết luận CI connectivity ở Job 2.2. Sai cú pháp CLI do argparse trả usage ra stderr và exit 2.

Giao diện thư viện: `load_tam(path)` trả dữ liệu hoặc ném `TamInputError`; `validate_tam(document)` trả danh sách `Issue`, không sửa đầu vào. Bước triển khai sau chỉ dùng TAM khi danh sách lỗi rỗng. Hai dependency có mục đích cụ thể: jsonschema thực thi schema dùng chung với editor; PyYAML đọc YAML an toàn. Phiên bản trực tiếp pin trong pyproject; requirements.lock ghi cả dependency bắc cầu đã cài để tái lập.

## Giới hạn và bước tiếp theo

“Dangling reference” ở Job 2.1 là tham chiếu tới ID chưa khai báo trong TAM. Chưa xác minh workload/namespace tồn tại trên cluster, selector resolve được Pod, label khớp manifest, Pod ready hoặc policy effective. Hai workload khác danh tính nhưng selector chồng lấn chưa thể kết luận từ registry này; inventory/resolver cần phát hiện quan hệ thực bị chồng trước probing. Không chứng minh TAM đúng nghiệp vụ.

Chưa hỗ trợ matchExpressions, Service target, CIDR, named ports, port ranges, external endpoints. Mở rộng phải tăng/ghi nhận version hợp đồng và tests; không âm thầm nhận trường lạ. Job 2.2 kế thừa relation ID cùng source/destination/port/protocol, phân biệt indeterminate/untested với deny theo research-design §5.
