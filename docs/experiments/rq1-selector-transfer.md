# Đối chiếu nguồn gốc các dạng thay đổi trong 18 ca RQ1

Hai ứng dụng có cùng chín dạng thay đổi. Tệp cases.json của [TeaStore](../../benchmarks/extended-candidates-v2/teastore/cases.json) và [Online Boutique](../../benchmarks/extended-candidates-v2/online-boutique/cases.json) ghi chính sách, trường sửa, giá trị trước và sau. Nhóm xây dựng các ca này trước khi đối chiếu dữ liệu Zenodo. Nhãn vẫn sơ bộ.

| Mã | Ca trong kho mã | Căn cứ và giới hạn |
|---|---|---|
| M01 | target-mismatch | Bộ chọn đích không khớp. Đối chiếu trực tiếp trường podSelector với mẫu A bên dưới. |
| M08 | peer-mismatch | Bộ chọn nguồn không khớp. Đối chiếu trực tiếp bộ chọn trong ingress.from với mẫu B. |
| M22 | missing-app-policy | Inside Job, §3.3, tr. 8, bàn về thiếu chính sách mạng. Xóa một chính sách ứng dụng trong khi giữ các chính sách hỗ trợ là cách mô phỏng của nhóm. |
| M14 | port-mismatch | Inside Job, §3.3, tr. 7–8, nêu bất nhất cổng của Service. Nhóm chuyển ý tưởng sai cổng sang quy tắc Ingress. Hai loại tài nguyên khác nhau. |
| M18 | protocol-mismatch | Nhóm đổi giao thức trong chính sách sang UDP nhưng vẫn kiểm tra TCP để tách ảnh hưởng của trường giao thức. |
| M05 | extra-peer | Nhóm thêm một nguồn vào quy tắc hiện hữu để kiểm tra thừa quyền. |
| EXT02 | missing-rule | Nhóm bỏ quy tắc cho phép để phân biệt với xóa toàn bộ chính sách. |
| EXT03 | extra-open-rule | Nhóm thêm quy tắc riêng để khảo sát việc mở quyền bằng một cách viết khác. |
| C04-style | equivalent-peer | Ca đối chứng do nhóm thiết kế. Thay đổi cách biểu diễn nhưng kỳ vọng giữ quyền trong phạm vi TAM. |

Nguồn bài báo là Bufalino và cộng sự, [Inside Job](https://doi.org/10.1145/3749220), Proceedings of the ACM on Networking, CoNEXT 2025, §3.3, tr. 7–8. Không dùng số lỗi mạng nói chung để suy ra tần suất các dạng đột biến NetworkPolicy.

## Mức độ sử dụng dữ liệu công bố

Đối chiếu trường `operator` và `id` trong hai tệp cases.json cho thấy mỗi dạng có một ca trên mỗi ứng dụng. Chín dạng được chia theo nguồn thiết kế như sau.

| Căn cứ | Toán tử | Số ca trong 18 ca |
|---|---|---:|
| Có mẫu cùng trường cấu hình trong bộ dữ liệu Zenodo, đối chiếu sau khi thiết kế | M01, M08 | 4 |
| Vận dụng nhận xét của Inside Job về chính sách và cổng dịch vụ | M22, M14 | 4 |
| Nhóm thiết kế để thay đổi quyền theo các cách khác nhau | M18, M05, EXT02, EXT03 | 8 |
| Đối chứng giữ nguyên kết quả kỳ vọng trên TAM | C04-style | 2 |

Bốn ca đầu dùng chính sách của TeaStore và Online Boutique do nhóm chuẩn bị. Bốn phép áp dụng bộ chọn lấy từ Zenodo ở mục sau là một phân tích riêng. Không có ca nào trong 18 ca được chạy nguyên trạng từ tệp YAML của Zenodo.

Zhang, Paul, d’Amorim và Rahman, [Configuration Defects in Kubernetes](https://doi.org/10.1109/TSE.2026.3659785), IEEE Transactions on Software Engineering, 2026, [bản tác giả](../../literature/papers/configuration-defects-author-2026.pdf), §5.1.2.3, tr. 12, dòng 17–24, phân biệt cảnh báo Checkov về Pod thiếu NetworkPolicy với lỗi trực tiếp quan sát trong tập dữ liệu. Vì vậy, nhóm không dùng bài này để khẳng định M22 tái hiện một sự cố của tác giả. Trong M22, chính sách cho nguồn đối chứng vẫn chọn Pod đích sau khi xóa chính sách ứng dụng. [Kết quả thiếu quyền](rq1-replay.md) phụ thuộc vào cấu hình đó.

## Thử áp dụng hai bộ chọn từ dữ liệu công bố

Nguồn dữ liệu là Haeun Eom và Sungjae Hwang, [An Empirical Study and Benchmark of Kubernetes Misconfiguration Scanners](https://doi.org/10.5281/zenodo.21288745), Zenodo, 10/07/2026. Tên tác giả theo siêu dữ liệu của bộ dữ liệu. Các vị trí sau thuộc tệp misconfiguration_benchmark.zip. Số bản ghi CSV tính cả tiêu đề. Một trường chứa xuống dòng nên số dòng văn bản khác số bản ghi.

| Mẫu | ISSTA_total.csv | Tệp dưới misconfiguration_yaml_file/manifest/ | Trường được lấy |
|---|---|---|---|
| A | Bản ghi 213, dòng 214 | isolation/ensure_network_policy_configured_in_labels/output_1.yaml | spec.podSelector, nhãn app=nontest |
| B | Bản ghi 270, dòng 271 | operating/dangling-networkpolicypeer-podselector/output_1.yaml | spec.ingress[0].from[0].podSelector, nhãn app=my-test1 |

Ngày 17/12/2026, nhóm kiểm tra mã băm gói, đọc hai bộ chọn và thay từng bộ chọn vào bản sao chính sách của từng ứng dụng. Giữ nguyên TAM, cổng, giao thức và chính sách hỗ trợ. Kiểm tra cấu hình nền trước khi dùng bộ diễn giải tĩnh của nhóm. Không triển khai các tệp trong gói lên cụm.

**Kết quả.** Cả hai mẫu đều dẫn đến dự đoán thiếu quyền ở r010 của TeaStore và r008 của Online Boutique. Trong cả bốn phép đối chiếu, mã băm chính sách khác ca gốc nhưng quyền dự đoán trùng trên toàn TAM tương ứng. Hai dạng lỗi tập trung vào cùng quan hệ ở mỗi ứng dụng, nên chưa mở rộng phạm vi đích. Không cộng bốn phép đối chiếu này vào 18 ca thực nghiệm, không dùng làm nhãn độc lập hoặc bằng chứng đo trên Kubernetes.

## Tái lập

Tải [gói ZIP](https://zenodo.org/records/21288745/files/misconfiguration_benchmark.zip) về thư mục cha của kho mã với tên zenodo-21288745.zip. MD5 công bố là 29814a3f322a830547d97a9a494a803c. [Kết quả](rq1-selector-transfer.json) lưu SHA-256 của gói và hai tệp YAML. Lệnh chỉ đọc dữ liệu, không thực thi mã trong gói.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.rq1_selector_transfer ../zenodo-21288745.zip local-selector-transfer.json
git diff --no-index --ignore-cr-at-eol docs/experiments/rq1-selector-transfer.json local-selector-transfer.json
python -m unittest discover -s tests -p test_rq1_selector_transfer.py
~~~
