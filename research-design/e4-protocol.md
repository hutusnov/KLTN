# E4 – Bộ ứng viên đánh giá khắc phục

[Thiết kế chi tiết](research-design-details-2026-09-28.md) đặt mục tiêu 30 ca, đánh giá trên cùng đầu vào và tính cả đề xuất thất bại. Bộ này mới qua kiểm tra cấu hình. Chưa đủ điều kiện đánh giá chính, chưa sinh đề xuất và chưa đo trên cụm. Giữ riêng dữ liệu phát triển của RQ3 và 180 cặp EC2.

## Chọn ca trước khi sinh bản vá

Mỗi ứng dụng dùng TAM, nhãn Deployment, chính sách nền và chính sách hỗ trợ có sẵn. Loại các chính sách đích trong cases.json cũ của từng ứng dụng. Giữ các đích có ít nhất một quan hệ được phép và một quan hệ bị từ chối từ npg-outsider. Sắp theo số quan hệ được phép tăng dần, sau đó theo tên. Với n đích đủ điều kiện, chọn các vị trí tính từ 0 bằng phần nguyên của (n − 1) × i / 4 với i từ 0 đến 4. Mỗi đích có hai thay đổi độc lập, không sửa TAM.

| Ứng dụng | Đích | Ca thiếu / thừa dự kiến | Quan hệ thiếu / thừa dự kiến cộng qua các ca | Ca có đích từng khảo sát ở S2 |
|---|---:|---:|---:|---:|
| TeaStore | 5 | 5 / 5 | 13 / 5 | 10 |
| Online Boutique | 5 | 5 / 5 | 8 / 5 | 10 |
| Train Ticket | 5 | 5 / 5 | 17 / 5 | 10 |

- **Điều kiện nhãn quá chặt.** Thêm điều kiện nhãn của nguồn hỗ trợ vào cùng bộ chọn nguồn ứng dụng. Mục đích là kiểm tra khả năng khôi phục nhiều quan hệ bị chặn do cùng một thay đổi. TAM có thể chứa tới 11 quan hệ bị ảnh hưởng trong một ca.
- **Nhóm nguồn quá rộng.** Thêm quy tắc riêng ghép hai nguồn hỗ trợ vào cùng danh sách, giữ cổng gốc. Một nguồn vốn đã được phép qua chính sách hỗ trợ. Nguồn còn lại cần bị chặn. Ca này kiểm tra khả năng thu hẹp quyền mà vẫn duy trì các quan hệ hợp lệ.

Hai mẫu do nhóm thiết kế để kiểm tra lỗi bộ chọn và lỗi cấp quyền quá rộng. Không suy ra tần suất thực tế. Danh sách quan hệ dự kiến được lập từ TAM và kiểm tra chéo bằng bộ diễn giải cấu hình. Không dùng làm nhãn độc lập. Mỗi ca chọn mã quan hệ bị ảnh hưởng đầu tiên theo thứ tự từ điển làm mục tiêu. Phải báo cáo cả tỷ lệ sửa mục tiêu và tỷ lệ khôi phục toàn TAM. Phương pháp chỉ sửa một quan hệ có thể gặp bất lợi trong ca nhiều sai lệch. Báo riêng theo số quan hệ và theo hướng lỗi.

## Giới hạn trước khi chạy

### Đối chiếu sau khi mở rộng S2 sang Train Ticket

Ngày 16/12/2026, đối chiếu [30 ca E4](e4-overlap.csv) với [hai ứng dụng ban đầu](../docs/experiments/rq2-pilot.csv) và [Train Ticket](../docs/experiments/train-ticket-static.csv) tại commit 2ec1a04c. Dùng TAM gốc 216 quan hệ cho Train Ticket để giữ cùng phạm vi. Trường seenInS2Pilot trong tệp ứng viên đã phát hành chỉ phản ánh hai ứng dụng đầu ở thời điểm lập phiếu. Giữ nguyên tệp để kiểm tra mã băm.

Cả 15 đích của 30 ca đều từng xuất hiện trong S2. Không ca nào lặp chính xác nội dung đối tượng NetworkPolicy sau sửa trên cùng đích. Tuy nhiên, khi so cả mã quan hệ và chiều sai lệch theo mô hình, 15 ca siết nhãn cho cùng kết quả với xóa quy tắc, còn 15 ca mở rộng nguồn cho cùng kết quả với thêm nguồn ngoài. Đây là tương đồng trong phạm vi TAM. Các chính sách có thể xử lý khác nhau với nguồn nằm ngoài TAM.

**Quyết định phân tích.** Giữ 30 ca làm bộ khảo sát ảnh hưởng của cách viết chính sách. Không tính vào kết quả đánh giá độc lập của RQ3. Việc trùng kết quả mô phỏng với S2 chưa chứng minh mô hình đã thấy bản vá. Để đánh giá độc lập, cần dành riêng vị trí và dạng thay đổi trước khi dùng chúng để phát triển hoặc điều chỉnh phương pháp. Chỉ đổi tên, đổi thứ tự quy tắc hay chia ngẫu nhiên hai ca của cùng đích không giải quyết được giới hạn này. Nếu chưa có tập đáp ứng, báo cáo phạm vi thử nghiệm và số ca thực tế.

1. Kiểm tra lịch sử sử dụng mẫu và vị trí, rà soát độc lập, xử lý bất đồng và cố định phiên bản bằng mã băm. Nếu phải điều chỉnh phạm vi thì ghi lý do trước khi đánh giá.
2. Xác nhận ứng dụng sẵn sàng và toàn TAM khớp nền. Sau từng thay đổi, đo toàn ma trận và kiểm tra nhãn đã duyệt. Chỉ dùng cùng TAM, OAM và chính sách lỗi cho cả hai phương pháp. Không truyền nhãn dự đoán hoặc chính sách gốc cho phương pháp sinh đề xuất.
3. Khóa phiên bản mô hình, cấu hình, mẫu yêu cầu và ngân sách trước khi sinh. Lưu đề xuất đầu tiên, kể cả từ chối hoặc lỗi. Nếu lặp ba lần gọi, giữ ca làm đơn vị thống kê. Không chọn lần tốt nhất.
4. Xác minh riêng trong môi trường cô lập. Ghi từng bước cú pháp, API, sửa mục tiêu, sai lệch mới, toàn TAM, hoàn tác và đo lại. Giữ cả ca không kết luận được. Không tự áp dụng lên hệ thống thật.

## Tái lập

Người đọc phiếu chỉ nhận [hướng dẫn](e4-review.md), thư mục inputs và một bộ phiếu trống. Người điều phối giữ tệp ánh xạ và [dự đoán](e4-candidates.json) riêng. Kết quả đối chiếu luôn chờ quyết định của người phụ trách.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.prepare_e4_candidates e4-local.json
Compare-Object (Get-Content research-design/e4-candidates.json) (Get-Content e4-local.json) -SyncWindow 0
python -m scripts.audit_e4_overlap overlap-local.csv
git diff --no-index --ignore-cr-at-eol research-design/e4-overlap.csv overlap-local.csv
python -m scripts.package_e4_review e4-review
python -m unittest discover -s tests -p test_e4_candidates.py
~~~

Khi đã nhận hai thư mục trả lời chứa đủ ba tệp JSON mỗi bên, chạy lệnh sau. Không ghi đè dữ liệu cũ.

~~~powershell
python -m scripts.compare_scale_reviews --e4 e4-review answers-1 answers-2 e4-comparison.json
~~~

## Khả năng tách vị trí trong ba cấu hình nền

Đối chiếu ngày 16/12/2026 trên dữ liệu tại d03a2f60. Đơn vị vị trí là một NetworkPolicy của ứng dụng, xác định bằng không gian tên và tên tài nguyên. Bộ đếm không gồm chính sách của thành phần đối chứng. Cột “ca cũ” chỉ sự hiện diện trong cases.json, kể cả ca chưa đo. Cột S2 chỉ sự hiện diện trong bảng mô phỏng trên TAM gốc.

| Ứng dụng | Chính sách nền | Ca cũ đã dùng vị trí | S2 đã dùng vị trí | Giao hai nhóm | Vị trí chưa dùng |
|---|---:|---:|---:|---:|---:|
| TeaStore | 7 | 1 | 6 | 0 | 0 |
| Online Boutique | 11 | 1 | 10 | 0 | 0 |
| Train Ticket | 68 | 1 | 68 | 1 | 0 |
| Tổng | 86 | 3 | 84 | 1 | 0 |

[Bảng từng vị trí](e4-inventory.csv) cho thấy nếu tách vị trí giữa tất cả thí nghiệm thì ngay cả một đích mới cũng không còn trong ba cấu hình này. Kết quả phụ thuộc định nghĩa vị trí. Việc từng được mô phỏng ở S2 không đồng nghĩa đã được dùng để điều chỉnh mô hình RQ3. Cần công bố rõ phạm vi tách dữ liệu trước khi đánh giá. Không thay đổi tiêu chí sau khi xem tỷ lệ sửa thành công.

Trong 30 ca khảo sát, 7 ca có nhiều quan hệ sai lệch dự kiến (3 TeaStore, 2 Online Boutique, 2 Train Ticket). Với mỗi phương pháp, cần báo riêng hai nhóm 7 và 23 ca, đồng thời phân biệt sửa được quan hệ mục tiêu với khôi phục toàn bộ TAM. Các số này chỉ mô tả cấu trúc đầu vào. Chưa có kết quả sinh hay kiểm chứng bản vá cho 30 ca.

~~~powershell
$env:PYTHONPATH = 'src'
python -m scripts.e4_inventory inventory-local.csv
git diff --no-index --ignore-cr-at-eol research-design/e4-inventory.csv inventory-local.csv
~~~

## Kiểm tra đầu vào trước khi đo E4

Ngày 17/12/2026, [chương trình kiểm tra](../scripts/e4_input_check.py) dựng lại 30 chính sách lỗi từ bộ ca đã cố định. Mã băm của tập chính sách sau mỗi thay đổi phải khớp tệp ứng viên. Cả 10 ca TeaStore, 10 ca Online Boutique và 10 ca Train Ticket đều đọc được bằng hàm policy của mô đun khắc phục. Trong từng ca, mã quan hệ mục tiêu xác định đúng một quan hệ trong TAM. Nguồn, đích và chính sách cùng không gian tên. Bộ chọn đích trùng với nhãn khai báo trong TAM. [Bảng đối chiếu](e4-inputs.csv) lưu mã băm riêng của đối tượng chính sách đã chuẩn hóa.

Ví dụ, ca teastore/teastore-db/conjoined-label trỏ tới r005 từ teastore-persistence đến teastore-db qua TCP 3306. Đây là đích khai báo để chuẩn bị phép đo. Phải quan sát lại bằng OAM trước khi đề xuất sửa. Kiểm tra đầu vào chưa xác nhận Kubernetes chấp nhận chính sách, chưa chứng minh cách sửa theo quy tắc áp dụng được và chưa đánh giá mô hình. Giữ nguyên cả các ca nhiều sai lệch và tiêu chí tách dữ liệu đã nêu trên.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.e4_input_check e4-inputs-local.csv
git diff --no-index --ignore-cr-at-eol research-design/e4-inputs.csv e4-inputs-local.csv
python -m unittest discover -s tests -p 'test_e4*.py'
python -m unittest discover -s tests -p 'test_*remediation*.py'
~~~

## Đối chiếu bổ sung với các lượt Train Ticket đã đo

[Bảng đối chiếu](e4-ticket-overlap.csv) so sánh 10 ứng viên Train Ticket với [34 cặp đã phát lại](../docs/experiments/ticket-archive-index.csv). Đơn vị đếm là ứng viên. Chạy đảo thứ tự không làm tăng số ứng viên trùng.

- 6/10 ứng viên có cùng tài nguyên NetworkPolicy từng bị thay đổi, thuộc ba đích ts-admin-order-service, ts-station-mongo và ts-station-service.
- 3/10 ứng viên còn có cùng tập mã quan hệ và chiều sai lệch sơ bộ với tập quan sát được trong ít nhất một cặp. Chỉ tính khi lượt đo bao phủ mọi mã sai lệch dự kiến. Không suy ra các quyền ngoài phạm vi đo cũng giống nhau.
- 0/10 trùng mã băm của chính sách lỗi sau chuẩn hóa. Hai chính sách khác cấu trúc có thể gây cùng sai lệch. Kết quả không cho biết mô hình đã thấy dữ liệu nào khi huấn luyện.

Bốn ứng viên còn lại không trùng đích với 34 cặp này nhưng vẫn thuộc các đích đã khảo sát tĩnh. Giữ nguyên kết luận về tính độc lập trong [danh mục E4](e4-inventory.csv). Không dùng so sánh này để chấm chất lượng bản vá. Hai ca cách ly dịch vụ có TAM riêng được loại khỏi phép đối chiếu.

Sau khi [phát lại các gói gốc](../docs/experiments/train-ticket-pilot.md#kiểm-tra-độ-bao-phủ-từ-các-gói-gốc), chạy từ gốc kho mã với đường dẫn mới.

~~~powershell
python -m scripts.e4_ticket_overlap e4-ticket-new.csv
git diff --no-index --ignore-cr-at-eol research-design/e4-ticket-overlap.csv e4-ticket-new.csv
~~~

## Kiểm tra chéo trước khi sinh đề xuất

[Hồ sơ NP-Guard](e4-npguard.json) ghi kết quả phân tích tĩnh trên ba cấu hình nền và 30 cấu hình sau thay đổi. Chương trình đối chiếu từng quan hệ TCP trong TAM với danh sách kết nối do netpolicy xuất ra. Đơn vị đếm là một quan hệ trong một ca. Nhiều ca có thể tác động đến cùng quan hệ.

| Ứng dụng | Ca | Lượt đối chiếu trực tiếp | Thiếu quyền | Thừa quyền | Lượt cần xét riêng |
|---|---:|---:|---:|---:|---:|
| TeaStore | 10 | 200 | 12 | 5 | 10 |
| Online Boutique | 10 | 270 | 8 | 5 | 0 |
| Train Ticket | 10 | 2.160 | 17 | 5 | 0 |

Không có khác biệt trên 2.630 lượt đối chiếu trực tiếp. Mười lượt còn lại đều thuộc quan hệ r008 của TeaStore, có cùng thành phần nguồn và đích. Để mô phỏng cách NetPolGuard phát kết nối, nhóm thêm riêng một Pod nguồn vào đầu vào phân tích, đối chiếu nhãn với nhật ký đã lưu và kiểm tra rằng các kết nối giữa những thành phần cũ không đổi.

Ở cấu hình nền và chín ca, nguồn này vẫn được phép kết nối TCP 8080 tới teastore-recommender. Riêng ca teastore/teastore-recommender/conjoined-label bổ sung điều kiện npg-helper=npg-witness vào cùng bộ chọn nguồn. Pod mô phỏng thiếu nhãn này nên kết quả dự kiến là thiếu quyền. Ca này thay đổi chính sách khác với 18 ca RQ1. Kết quả xác nhận thủ công r008 ở RQ1 vẫn giữ nguyên.

Khi tính cả phần mô phỏng bổ sung, hai cách phân tích cùng dự kiến 38 lượt thiếu quyền và 15 lượt thừa quyền. Cả hai dùng chung TAM và cấu hình. Các số này chưa phải quan sát kết nối hay kết quả sửa lỗi. Bộ ca vẫn chỉ dùng để khảo sát do trùng phạm vi với dữ liệu đã dùng trong quá trình phát triển.

Để tái lập từ thư mục gốc, dùng tệp thực thi có mã băm trong hồ sơ, thư mục đầu ra mới và bản ghi nguồn của TeaStore ở vòng đầu quy mô nhỏ. Mỗi thư mục con lưu cấu hình, kết quả và thông báo chẩn đoán.

~~~powershell
python -m scripts.e4_npguard ../npguard-compare/deps/bin/netpolicy.exe ../e4-replay ../s2-1612-small-r1/out/case00/full-matrix/teastore/evidence.json
~~~
