# Đối chiếu kết nối từ Pod nguồn và Pod thăm dò

## Yêu cầu và phạm vi

[E0 của thiết kế nghiên cứu](../../research-design/research-design-details-2026-09-28.md) yêu cầu đối chiếu nguồn thử nghiệm. [Nhãn và EndpointSlice](ec2-identities.md) cho biết danh tính và trạng thái tại hai thời điểm. Để kiểm tra thêm kết quả TCP, nhóm dùng ba ứng dụng khách tự dựng trong môi trường cô lập. Không sửa mã của TeaStore, Online Boutique hoặc Train Ticket. Phép thử đã chạy trong [phiên 51554546970](source-price-51554546970.md).

## Cách thực hiện

Trong [quy trình kind](../../.github/workflows/regression-kind.yml), chọn source_parity và bỏ chọn container. Chỉ chạy thủ công trên cụm kind-npg-synthetic mới, một nút, chưa có không gian tên kltn-s2. Quy trình lưu mã commit, thông tin cụm và nhật ký, sau đó dọn cụm. Không gộp thời gian vào RQ2 hoặc ba lượt PR lịch sử vì việc phát thêm lưu lượng làm thay đổi điều kiện đo.

[Chương trình đối chứng](../../scripts/source_parity.py) thay lệnh chờ của frontend, control và outsider bằng ứng dụng khách TCP trong chính Pod nguồn. Mỗi nguồn kết nối song song đến hai IP Pod API đã sẵn sàng trong mạng thử nghiệm 10.244.0.0/16, chỉ ở TCP 8080. Hạn chờ 1,5 giây, nghỉ một giây sau mỗi vòng, tối đa 2.100 vòng mỗi tiến trình. Ứng dụng khách dùng UID do Kubernetes cung cấp và không gắn mã truy cập API. NetPolGuard vẫn dùng Pod chuyên dụng. Không chạy lệnh kiểm tra bên trong container ứng dụng qua kubectl exec.

| Giai đoạn | frontend | control | outsider |
|---|---|---|---|
| Chính sách nền | Cho phép | Cho phép | Từ chối |
| Chặn nhầm | Từ chối | Cho phép | Từ chối |
| Mở nhầm | Cho phép | Cho phép | Cho phép |
| Khôi phục | Cho phép | Cho phép | Từ chối |

Bảng là kỳ vọng dựa trên [TAM](../../examples/runtime/tam.yaml) và [ba chính sách](../../examples/runtime/). Mỗi ô có hai đích, tổng cộng 24 cặp theo giai đoạn. Mỗi cặp có ba lần thử từ Pod thăm dò. Đối chiếu UID nguồn qua sourceMapping và IP đích qua originalInventory. Từ nhật ký khách, chỉ lấy lần thử bắt đầu và kết thúc trong khoảng từ lúc bắt đầu lần thử thứ nhất đến khi kết thúc lần thử thứ ba của chính cặp Pod đang xét. Hai bên dùng chung đồng hồ nút. Các lần thử không nhất thiết trùng thời điểm.

## Đọc và tái lập

Trong thư mục evidence/runtime của gói kết quả, đọc verification.json và source-parity.json. Giá trị agree nghĩa là hai bên cùng kết nối thành công hoặc cùng hết hạn, disagree nghĩa là kết quả ổn định nhưng trái nhau. Nếu có dưới ba lượt khách có thời điểm bắt đầu khác nhau, có lỗi khác hoặc có kết quả lẫn lộn, ghi inconclusive. Hết hạn ở phía khách chưa xác định nguyên nhân do chính sách. Việc phân loại sai lệch vẫn dùng TAM, OAM và đối chứng của NetPolGuard. Phép so sánh không thay đổi nhãn RQ1.

Với PYTHONPATH gồm src và thư mục gốc, từ kho mã chạy các lệnh sau. Lệnh thứ hai cần gói có nhật ký trực tiếp và dùng đường dẫn tương ứng sau giải nén.

~~~powershell
python -m unittest discover -s tests -p test_source_parity.py
python -c "from scripts.source_parity import replay,Path,json; p=Path('evidence/runtime'); assert replay(p)==json.loads((p/'source-parity.json').read_text())"
~~~

Đã kiểm tra logic ghép bằng dữ liệu mô phỏng. Khi cấp nhật ký nguồn rỗng cho các bản ghi thăm dò của [ba lượt PR số 9](ci-history.md), cả 72 cặp theo giai đoạn đều chưa đủ bằng chứng. Đây là kiểm tra khi thiếu dữ liệu. Chưa có số liệu đồng thuận từ Pod nguồn. Ngay cả khi đủ 24 cặp, kết quả chỉ áp dụng cho ứng dụng tự dựng, TCP và cấu hình một nút đã thử.

### Căn cứ chọn khoảng thời gian đối chiếu

[Nhật ký của lượt 51481506270](source-parity-windows.json) cho 72 khoảng quan sát theo cặp Pod (3 công việc × 4 giai đoạn × 6 cặp). Thời gian từ đầu lần thử thứ nhất đến cuối lần thử thứ ba có giá trị nhỏ nhất 17,50 giây, trung vị 26,41 giây và lớn nhất 37,60 giây. Đây là khoảng bao gồm cả thời gian giữa các lần thử, không phải độ trễ kết nối. Không dùng toàn bộ thời gian của giai đoạn vì có thể ghép với lần thử của khách xảy ra khi đang đo đích khác. Hai trường windowStart và windowEnd trong kết quả mới lưu ranh giới dùng để đối chiếu.

Thời gian lịch sử chỉ giúp lập kế hoạch. Nếu lần chạy mới nhanh hơn và không đủ ba quan sát trực tiếp, giữ kết quả chưa xác định, không mở rộng khoảng thời gian sau khi xem kết quả. Tái lập từ gói PR đã lưu bằng lệnh sau.

~~~powershell
python -m scripts.source_parity_windows ../../NetPolGuard-E3-PR9-51481506270.zip windows-local.json
git diff --no-index --ignore-cr-at-eol docs/experiments/source-parity-windows.json windows-local.json
~~~

## Chạy riêng hai phép xác minh khi workflow chưa có trên main

Tại thời điểm đối chiếu, main ở b975f092 và nhánh nghiên cứu từ xa ở 68196db7. Tệp [render_source_price.py](../../scripts/render_source_price.py) dựng YAML từ hai quy trình tại máy. Lệnh `python -m scripts.render_source_price check-local.yml` chỉ ghi tệp, không tạo nhánh hoặc gọi GitHub. Dùng `python -m unittest discover -s tests -p test_render_source_price.py` để kiểm tra lựa chọn.

YAML giới hạn ở sự kiện tạo nhánh feature/kltn-source-price-check, lượt thực thi đầu tiên. Hai công việc độc lập là đối chứng Pod nguồn (35 phút) và [kiểm tra price-wide](rq3-history.md) (25 phút). Mỗi công việc tạo cụm kind riêng và có bước dọn cụm. Tổng giới hạn 60 phút máy chạy. Không đưa kết quả vào nhóm 14 ca mở rộng. Việc tạo lại nhánh sau khi xóa có thể kích hoạt lượt mới.

Bản thử cục bộ dùng nền 68196db7 và các tệp liên quan ở 7c5b48e7. Kiểm tra cú pháp Bash và dựng lại bản vá từ hai OAM đã lưu chưa xác nhận GitHub thực thi thành công. Chỉ ghi nhận lần đo mới sau khi lưu nhật ký, đối chiếu kết quả và kiểm tra trạng thái dọn cụm của từng công việc.
