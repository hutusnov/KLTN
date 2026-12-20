# Phát lại thí nghiệm nhiều nút

Gói này kiểm tra lại dữ liệu đã thu thập. Không cần cụm Kubernetes, tài khoản đám mây hay thông tin đăng nhập. Dùng Python 3.12. Từ thư mục đã giải nén, chạy trong PowerShell với môi trường Python đã cài các thư viện trong requirements.lock. Nếu cần cài thư viện, dùng python -m pip install -r requirements.lock trước khi chạy.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.replay_multinode_archives raw replay-new.json
python -c "import json,pathlib; load=lambda p:json.loads(pathlib.Path(p).read_bytes()); assert load('replay-new.json')==load('docs/experiments/multinode-totals.json'); print('OK')"
~~~

Dùng tên đầu ra chưa tồn tại. Đổi đường dẫn raw thành thư mục chứa bảy ZIP nếu chạy từ kho mã. Mã băm và phiên bản gốc của từng lượt nằm trong [danh mục](multinode-archives.json). Chương trình kiểm tra SHA-256 trước khi giải nén, kiểm tra chính sách và Pod, dựng lại OAM từ kết quả thăm dò, so sánh phân loại và đối chiếu bản ghi dọn dẹp với danh sách Pod nguồn.

| Phép kiểm tra | Số lượt | Lần thử TCP chính | Lần đối chứng |
|---|---:|---:|---:|
| Toàn ma trận | 40 | 180 | 900 |
| S2 có thăm dò | 2 | 8 | 40 |
| S2 kiểm tra phạm vi rỗng | 2 | 0 | 0 |

[Bảng kết quả](multinode-totals.json) ghi 143 lượt tạo Pod thăm dò trên bảy lượt GitHub Actions. Một Pod thăm dò có thể thử nhiều đích. Trong 40 lượt toàn ma trận có tám lượt phát hiện thiếu quyền và tám lượt phát hiện thừa quyền. Các lượt còn lại kiểm tra chính sách nền hoặc khôi phục. Số lượt này bao gồm các lần lặp cùng dạng lỗi trên những bố trí khác nhau. Hai lượt S2 có thăm dò dùng lại hai ca trong tập trên nên không cộng thêm vào số ca lỗi. Hai lần kiểm tra phạm vi rỗng phát hiện thiếu quan hệ và được kiểm tra lại bằng toàn ma trận.

Đọc [kịch bản chi tiết](multinode.md) để phân biệt bố trí nguồn và đích. Các nút kind chạy chung một máy. Dữ liệu không đại diện cho hiệu năng cụm nhiều máy ảo. Không cộng các lượt này vào bộ 180 cặp S1 hay 108 cặp S2 trên EC2.

## Nếu chỉ giữ kết quả của một bản sao

[Phân tích hồi cứu](replica-sampling.json) chỉ dùng các lượt toàn ma trận có hai bản sao nguồn hoặc đích. Loại hai bố trí một bản sao của lượt 50577083125, các lần kiểm tra phạm vi và các lần đo S2 để tránh đếm lặp. Còn sáu lượt kind, mỗi lượt có năm giai đoạn gồm nền, hai lần gây lỗi và hai lần khôi phục. Với từng quan hệ có hai đường kết nối, giữ kết quả trên nút A hoặc B theo thứ tự trong manifest. Quan hệ chỉ có một đường được giữ nguyên. Mỗi cặp Pod có một lần thử TCP chính. Đầu vào đã qua kiểm tra đối chứng và định danh Pod.

| Bố trí | Giai đoạn | Cảnh báo toàn ma trận | Bỏ sót nếu giữ A | Bỏ sót nếu giữ B |
|---|---:|---:|---:|---:|
| Hai đích cùng đổi quyền | 5 | 2 | 0 | 0 |
| Chỉ đích B đổi quyền, hai lượt | 10 | 4 | 4 | 0 |
| Hai nguồn cùng mất quyền ở ca chặn | 5 | 2 | 0 | 0 |
| Chỉ nguồn B mất quyền ở ca chặn, hai lượt | 10 | 4 | 2 | 0 |

Giữ một bản sao làm số lần thử chính được tính đến giảm từ 150 xuống 90, tương ứng 40%. Nếu giữ A, bốn cảnh báo liên quan đến đích B và hai cảnh báo liên quan đến nguồn B biến mất. Hai ca mở quyền cho nguồn ngoài vẫn được phát hiện khi tách bản sao frontend vì nguồn ngoài chỉ có một Pod. Kết quả phụ thuộc vào thiết kế đặt lỗi bất đối xứng ở B. Không suy ra xác suất bỏ sót, mức giảm thời gian hay ưu thế của một nút.

Phép tính này chỉ loại bớt quan sát đã thu thập. S2 chọn quan hệ theo thay đổi chính sách rồi đo các cặp Pod thuộc quan hệ đã chọn. Trong phép phân tích này, cả ba quan hệ vẫn được giữ nhưng mỗi quan hệ chỉ còn một cặp Pod. Không ghi sáu cảnh báo mất đi thành lỗi của S2. Để tái lập từ kho mã với bảy tệp ZIP, dùng python -m scripts.replica_sampling raw sampling-new.json.

### Kiểm tra replica trong lúc thu thập danh sách Pod

Khi lấy danh sách Pod rồi đọc lại từng Pod để xác minh chủ sở hữu, chương trình kiểm tra thêm trạng thái Running, điều kiện Ready, địa chỉ IP và số lần khởi động lại của từng container. Bước này dùng chính phản hồi đọc Pod hiện có. Nếu một replica thiếu hoặc thay đổi, lần kiểm tra danh sách đó không hợp lệ. Khi chờ sẵn sàng, chương trình có thể thử lại trong thời hạn cấu hình. Không coi thay đổi của Pod là bằng chứng bị chính sách chặn.

Các ca trong `test_second_replica_changes_between_list_and_get` dùng phản hồi Kubernetes mô phỏng. Chạy `python -m unittest discover -s tests -p test_runtime_integration.py` với PYTHONPATH gồm src và thư mục gốc. Kiểm tra tại các thời điểm đọc không loại trừ mọi thay đổi thoáng qua giữa hai lần đọc. Phần bổ sung này chưa được dùng trong bảy lượt thực nghiệm đã lưu.

### Chạy lại với hai replica nguồn sau khi bổ sung kiểm tra Pod

[Lượt 50649908936](https://github.com/hutusnov/KLTN/actions/runs/50649908936) tại c8af5cb7 dùng lại tám tệp đầu vào giống từng byte với [lượt 50638240547](https://github.com/hutusnov/KLTN/actions/runs/50638240547). Hai replica nguồn nằm trên hai nút làm việc của cùng cụm kind. Khi một nguồn bị chặn còn nguồn kia vẫn kết nối được, S2 và toàn ma trận cùng báo thiếu quyền từ frontend tới API. Khi mở thêm quyền cho nguồn ngoài, cả hai cùng báo thừa quyền. Cấu hình chuẩn và hai lần khôi phục đều khớp.

Mỗi lượt gồm năm lần toàn ma trận và hai lần S2, tổng cộng 28 phép thử chính, 140 phép đối chứng và 28 Pod thăm dò đã kiểm tra dọn dẹp. Kết quả theo nút và phân loại giống nhau giữa hai phiên bản. Lượt mới kiểm tra hoạt động trên cụm ổn định. Chưa chủ động gây khởi động lại hoặc đổi IP giữa hai lần đọc. Không cộng lượt xác minh này vào bảy lượt gốc.

Giải nén NetPolGuard-Replica-Guard-50649908936.zip rồi chạy `python -m scripts.replay_replica_guard raw guard-new.json`, thay raw bằng thư mục chứa hai ZIP. [Kết quả](replica-guard.json) lưu mã băm, hai phiên bản và kết quả chung của từng giai đoạn.
