# Kiểm thử tự động trước khi chạy lab

## Yêu cầu và nội dung đã làm

GitHub Actions chạy bộ kiểm thử Python khi có Pull Request, khi cập nhật `main`,
hoặc khi được kích hoạt thủ công. Workflow chỉ có quyền đọc mã nguồn, không nhận
thông tin đăng nhập AWS và không tạo cụm Kubernetes.

CLI đã nối kế hoạch full-matrix/change-aware với bộ chạy thăm dò. Quan hệ không
được chọn vẫn phải được thể hiện đúng về mức độ quan sát, không mặc nhiên coi là đạt.

`scripts/run_s2_lab.py` kiểm tra hạ tầng trước khi thay đổi tài nguyên và đối chiếu
từng quan hệ của ba trường hợp: chính sách nền, thiếu quyền và thừa quyền. Chỉ đúng
mã thoát là chưa đủ: kết quả phải đến từ thực thi runtime hoàn tất, có đủ quan hệ,
đúng phân loại, không thiếu dữ liệu và không bất định. Lỗi khôi phục chính sách nền
cũng khiến lượt kiểm thử không đạt. Không ghi đè thư mục kết quả cũ.

## Cách tái lập

```sh
python -m pip install -r requirements.lock
python -m pip install --no-deps .
python -m unittest discover -s tests -v
```

Workflow: `.github/workflows/tests.yml`. Nhật ký được lưu thành artifact
`python-tests-<run_id>-<run_attempt>` trong 14 ngày.

## Kết quả và giới hạn

Ngày 12/11/2026: 164 kiểm thử đạt trong môi trường Python cục bộ sạch. Các kiểm thử
bao gồm kiểm tra dữ liệu, lập kế hoạch, điều phối, phân loại và xử lý lỗi; những
tương tác Kubernetes trong bộ kiểm thử này được mô phỏng. Đây không phải một lượt
thực nghiệm mới trên AWS và không chứng minh khả năng thực thi NetworkPolicy.

Kiểm tra đăng nhập AWS là workflow riêng (`aws-connection-check.yml`). Quy trình
tự cấp EC2, chạy Kubernetes/Cilium, xuất bằng chứng rồi thu hồi lab đã chạy thành công
ngày 12/11/2026; xem [kết quả AWS](aws-runtime-ci.md).
Chưa thể coi sprint CI/CD hoàn thành chỉ từ kết quả bộ kiểm thử Python.

## Tham chiếu trong kho mã

- `tests/test_runtime_planning.py`: nối kế hoạch với thăm dò.
- `tests/test_lab_acceptance.py`: từ chối sai quan hệ, thiếu bằng chứng, lỗi khôi phục.
- `tests/test_preflight.py`: kiểm tra điều kiện hạ tầng, không kiểm chứng thực thi chính sách.
- `src/netpolguard/runtime/preflight.py`: kiểm tra hạ tầng chỉ đọc.
