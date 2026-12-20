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
