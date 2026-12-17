# Đối chiếu phân tích tĩnh với kết nối quan sát được

**Kết quả.** Trong 18 ca thay đổi chính sách của [vòng nhỏ đầu tiên](s2-small-r1/README.md), tập sai lệch và chiều sai lệch tính từ cấu hình trùng với kết quả thăm dò toàn ma trận trên 47 quan hệ có thể đối chiếu. Có 12 ca thiếu quyền, 4 ca thừa quyền và 2 ca không có sai lệch. Mỗi ca gây lỗi chỉ ảnh hưởng một quan hệ trong TAM. Xem [từng ca](npguard-comparison.json).

| Ứng dụng | Quan hệ trong TAM | Đối chiếu mỗi ca | Đối tượng bị thay đổi |
|---|---:|---:|---|
| TeaStore | 21 | 20 | teastore-auth |
| Online Boutique | 27 | 27 | adservice |

## Phương pháp

Dùng [NP-Guard netpol-analyzer v1.4.4, mục List command](https://github.com/np-guard/netpol-analyzer/blob/v1.4.4/README.md#list-command). Lệnh list liệt kê kết nối được phép và loại kết nối nội bộ cùng thành phần. Vì vậy, loại TeaStore r008 từ teastore-recommender đến chính thành phần này khỏi cả hai phía khi đối chiếu. Online Boutique r008 vẫn được giữ. Phép đo gốc vẫn gồm đủ 48 quan hệ. Đây là nguồn tài liệu phần mềm, không phải bài báo.

[Chương trình](../../scripts/compare_npguard.py) ghi Deployment, Service, các tài nguyên đi kèm và chính sách của cả hai ứng dụng vào một tệp YAML cho mỗi cấu hình. NP-Guard chỉ đọc cấu hình. Chương trình đối chiếu tên không gian, tên Deployment, giao thức TCP và cổng với TAM sau khi công cụ trả kết quả. Với hai đầu đã nhận diện, kết nối ngoài danh sách cho phép được xem là bị từ chối theo mô hình. Không suy ra trạng thái quan sát từ một lần hết hạn chờ.

Cấu hình nền khớp 47/47 quan hệ. Nhóm so sánh 18 × 47 = 846 lượt quan hệ sau thay đổi, trong đó 16 lượt có sai lệch và 830 lượt khớp TAM. Đã đọc lại cả 19 tệp YAML và kiểm tra nội dung với before.json và từng after.json của vòng 1. So sánh dùng cột referenceDrift của phép đo toàn ma trận, không dùng kế hoạch S2 để lọc các quan hệ.

## Phạm vi kết luận

Trên tập ca này, chưa quan sát sai lệch bổ sung nhờ thăm dò so với phân tích tĩnh. Hai phương pháp cùng sử dụng cấu hình và cùng đối chiếu với TAM của nhóm. Kết quả không xác nhận độc lập tính đúng đắn của TAM hoặc nhãn RQ1. Không dùng 846 lượt làm 846 mẫu lỗi độc lập. Chưa so sánh tốc độ hai công cụ.

Phân tích tĩnh cho biết kết nối nào được phép theo mô hình cấu hình. Thăm dò cung cấp bằng chứng về các kết nối thực sự được thử trên cụm ở thời điểm đo. RQ2 đánh giá chi phí chọn phạm vi thăm dò khi vẫn cần bằng chứng đó. Muốn kết luận về khả năng phát hiện thêm lỗi, cần ca có khác biệt giữa cấu hình và trạng thái thực thi, kèm đối chứng độc lập để loại trừ lỗi ứng dụng hoặc môi trường.

## Tái lập

Ngày 17/12/2026, Windows amd64, Go 1.27.5, Python 3.12.14, PyYAML 6.0.3. Mã nền 868f1c7d và tệp compare_npguard.py có mã băm trong [bản ghi thực nghiệm](npguard-metadata.json). Phiên bản công cụ v1.4.4 tương ứng [49264ddb](https://github.com/np-guard/netpol-analyzer/tree/49264ddb8ecaa2012f78fe56c55adeb509af3bb7). Dùng thư mục kết quả mới. Không cần kubeconfig. Gói lưu nội bộ NetPolGuard-NPGuard-static-1712.zip chứa đầu vào, đầu ra và nhật ký cho từng cấu hình.

~~~powershell
$env:PYTHONPATH = "src"
go install github.com/np-guard/netpol-analyzer/cmd/netpolicy@v1.4.4
$binary = Join-Path (go env GOPATH) "bin/netpolicy.exe"
python -m scripts.compare_npguard $binary npguard-local
git diff --no-index --ignore-cr-at-eol docs/experiments/npguard-comparison.json npguard-local/comparison.json
python -m unittest discover -s tests -p test_npguard.py
~~~
