# 8.3 · Kiểm chứng bản vá và hoàn tác trên Kubernetes cục bộ

**Kết quả thí điểm ngày 17–18/12/2026.** Trên hai ca phát triển, cả bốn lượt áp bản vá đều khôi phục đủ ba quan hệ của TAM. Sau khi trả lại chính sách lỗi, phép đo tái hiện đúng sai lệch ban đầu trong cả bốn lượt. Đây là bằng chứng mới trên máy cục bộ. Hai ca đã được dùng trong phát triển mô hình và không được tính vào bộ E4 độc lập.

## 1. Yêu cầu và phương pháp

[Hồ sơ tháng 11](../runtime-44660099443.json) có bản ghi khôi phục cấu hình nhưng chưa có phép đo kết nối sau hoàn tác cho hai bản vá mô hình. Mục tiêu lần này là kiểm tra đủ ba trạng thái trên cùng ứng dụng. Chính sách ban đầu của từng ca đã chứa lỗi. Vì vậy, mã 1 trước sửa và sau hoàn tác chỉ được chấp nhận khi đúng quan hệ và đúng chiều sai lệch. Sau sửa phải có mã 0 với toàn bộ TAM khớp. Lỗi môi trường hoặc quan hệ chưa đo không thỏa điều kiện.

TAM yêu cầu frontend và control được phép kết nối tới api trên TCP 8080, còn outsider phải bị chặn. Ca blocked thu hồi quyền của frontend. Ca open mở quyền cho outsider. Cả hai phương pháp đều phải bảo toàn quyền của control.

- **Qwen3 4B** dùng [đề xuất đã lưu](../../../examples/runtime/model-proposals/README.md) của thử nghiệm ngày 19/11. Đối chiếu yêu cầu, phản hồi và mã băm chính sách trước khi áp dụng. Không gọi lại mô hình.
- **Bộ quy tắc** đo thêm một ma trận cho từng ca trước khi tạo đề xuất. Sau đó thực hiện cùng quy trình xác minh. Phép đo đầu vào tách khỏi thời gian xác minh.
- [Trình xác minh](../../../src/netpolguard/remediation/verify.py) kiểm tra API, áp đề xuất trong namespace tạm, đo toàn TAM, hoàn tác và đo lại. Giữ bước duyệt của con người. Không triển khai lên hệ thống thật.

## 2. Môi trường và dữ liệu

- Mã chạy [9a32c5a6](https://github.com/hutusnov/KLTN/commit/9a32c5a6), Python 3.12.11 trên Windows, Docker Desktop và kind một nút, Kubernetes v1.33.0, Cilium v1.18.3, containerd 2.0.2.
- Context kind-netpolguard, namespace npg-remediation-runtime. Bốn Deployment ứng dụng có tổng cộng năm Pod gồm ba nguồn và hai bản sao api. Thêm một Pod sentinel và ba Pod thăm dò chuyên dụng trong lúc đo.
- Mỗi ma trận có ba quan hệ, sáu cặp Pod, ba lần thử mỗi cặp, timeout 2 giây và khoảng thử lại 1 giây. Mỗi lần thử có năm phép đối chứng kiểm tra dịch vụ và đường mạng.
- Kiểm tra đầu tiên lúc 23 giờ 33 ngày 17/12 bị chặn khi Cilium chưa sẵn sàng. Đợi đến khi kiểm tra lại đạt mới triển khai. Hai phiên chạy tuần tự, mỗi phiên dùng namespace mới tạo và xóa sau khi kết thúc. Thời gian trong JSON dùng UTC.

## 3. Kết quả và diễn giải

Số trong ba cột trạng thái là số quan hệ khớp TAM trên tổng số ba quan hệ. Thời gian xác minh gồm ba lần đo và các bước thao tác chính sách, không gồm sinh đề xuất hoặc dựng cụm.

| Phương pháp | Ca | Trước | Sau | Hoàn tác | Thời gian xác minh (giây) |
|---|---|---:|---:|---:|---:|
| Qwen3 đã lưu | blocked | 2/3 | 3/3 | 2/3 | 759,406 |
| Qwen3 đã lưu | open | 2/3 | 3/3 | 2/3 | 708,011 |
| Quy tắc | blocked | 2/3 | 3/3 | 2/3 | 769,313 |
| Quy tắc | open | 2/3 | 3/3 | 2/3 | 701,391 |

Cả bốn bản vá được API tiếp nhận, sửa đúng mục tiêu, không tạo sai lệch mới trong TAM và hoàn tác thành công. Ca blocked trở lại trạng thái thiếu quyền frontend-to-api. Ca open trở lại trạng thái thừa quyền outsider-to-api. Phạm vi kết luận là quyền kết nối TCP đã khai báo.

| Phạm vi | Ma trận | Lần thử chính | Phép đối chứng |
|---|---:|---:|---:|
| Xác minh bốn lượt, ba trạng thái mỗi lượt | 12 | 216 | 1.080 |
| Quan sát đầu vào để sinh đề xuất quy tắc | 2 | 36 | 180 |
| Tổng | 14 | 252 | 1.260 |

[Đối chiếu hai phương pháp](paired-01.json) cho thấy mã băm chính sách sửa trùng nhau ở open và khác nhau ở blocked. Tại blocked, một phương pháp tách hai luật và một phương pháp gộp nguồn. Từng ca có cùng TAM và chính sách lỗi, nhưng hai OAM dùng để sinh đề xuất khác nhau. Không suy ra phương pháp nào tốt hoặc nhanh hơn từ các chênh lệch thời gian này.

## 4. Bằng chứng và cách tái lập

[Hồ sơ Qwen3](model-01.json) và [hồ sơ quy tắc](rule-01.json) giữ mã lần chạy, thời điểm, mã băm, số đối chứng, thời lượng, phiên bản chính sách và phân loại theo từng pha. [Công cụ đọc lại](recheck.py) dùng audit-runtime để dựng lại OAM, đối chiếu phiên bản chính sách đang áp dụng, kết quả API, trạng thái hoàn tác và xóa Pod. [Công cụ ghép](compare_runs.py) từ chối mã lần đo trùng. Bảy [kiểm thử bổ sung](test_recheck.py) kiểm tra các trường hợp thiếu dữ liệu, thay đổi chính sách và lặp lần đo.

Bản thô được lưu cục bộ tại thư mục tmp của KLTN. Các gói không đưa lên GitHub vì chứa thông tin chi tiết môi trường lab.

| Tệp | Số tệp bên trong | SHA-256 của ZIP |
|---|---:|---|
| s8-model-local-01.zip | 105 | 9bd039961de8c1aa4478a6b7c52fcfaa855f72cbd079ef304799045e5b5fa6be |
| s8-rule-local-01.zip | 117 | 8320dad9f149a70b022aadc2da799bc435c4a4ba53316a8e45d93e5704f75984 |

Để kiểm tra ngoại tuyến, dùng kho mã có các công cụ ở thư mục này, cài dependencies trong requirements.lock, giải nén hai gói ở thư mục cha của bản làm việc. Dùng đường dẫn mới cho mỗi đầu ra.

~~~powershell
$env:PYTHONPATH = 'src;.'
$env:PYTHONUTF8 = '1'
$lab = 'docs/sprint-8/local-lab'
python -m scripts.prepare_remediation_fixture --namespace npg-remediation-runtime --output ../ref-new
python "$lab/recheck.py" ../ref-new/tam.yaml ../s8-model-local-01 model-import ../check-model.json
python "$lab/recheck.py" ../ref-new/tam.yaml ../s8-rule-local-01 rule-based ../check-rule.json
python "$lab/compare_runs.py" ../ref-new/tam.yaml ../s8-model-local-01 ../s8-rule-local-01 ../compare-new.json
python -m unittest discover -s $lab
~~~

Để đo mới, chỉ dùng cụm thử nghiệm có quyền quản lý và namespace chưa tồn tại. [Runner](../../../scripts/run_remediation_lab.py) sẽ xóa namespace này khi kết thúc. Cụm cần Cilium và Hubble hoạt động. Ví dụ dùng đường dẫn tương ứng với bản làm việc tại tmp/viet-s8-research.

~~~powershell
$k = @('--context','kind-netpolguard','--kubeconfig','../../.kube/netpolguard.config')
foreach ($method in 'model','rule') {
    $ns = kubectl @k get ns npg-remediation-runtime --ignore-not-found -o name
    if ($LASTEXITCODE -ne 0 -or $ns) { throw 'Không thể xác nhận namespace trống' }
    python -m netpolguard.runtime.preflight @k --output "../preflight-$method-new"
    if ($LASTEXITCODE -ne 0) { throw 'Hạ tầng chưa sẵn sàng' }
    $extra = @()
    if ($method -eq 'model') { $extra = @('--proposals','examples/runtime/model-proposals') }
    python -m scripts.run_remediation_lab @k --output "../s8-$method-new" @extra
    if ($LASTEXITCODE -ne 0) { throw 'Cần kiểm tra hồ sơ và trạng thái namespace' }
}
~~~

## 5. Giới hạn và tài liệu tham khảo

Hai ca đã biết, một cụm một nút, thứ tự cố định và đầu vào sinh đề xuất khác nhau. Bốn lần xác minh chỉ bổ sung bằng chứng về khôi phục và khả năng lặp lại. Để đánh giá chính thức cần tập được tách độc lập, nhãn được duyệt, đầu vào chung và lưu đầy đủ lần đề xuất đầu tiên, kể cả thất bại. Xem [giao thức E4](../../../research-design/e4-protocol.md), [mẫu kiểm tra hồ sơ](../../audit-runtime.md) và [tổng hợp Sprint 8](../README.md).
