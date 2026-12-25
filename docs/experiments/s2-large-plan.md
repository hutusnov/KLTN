# Dự trù thăm dò S2 quy mô lớn

Đây là kế hoạch ngoại tuyến, chưa có số liệu thời gian hoặc độ chính xác. Mức 50–80 Pod trong mục 3 của đề cương được hiểu theo từng ứng dụng, như các đợt nhỏ và vừa. Cả hai ứng dụng cùng tồn tại trong cụm để duy trì phép kiểm tra chọn nhầm ứng dụng. Không dùng số Pod toàn cụm để gọi đây là ứng dụng 57 Pod.

| Ứng dụng | Bản sao mỗi dịch vụ được tăng | Pod ứng dụng | Pod hỗ trợ | Pod thăm dò toàn ma trận | Thử chính toàn ma trận | Pod thăm dò S2 khi thay đổi ứng dụng này | Thử chính S2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| TeaStore | 11 | 57 | 3 | 57 | 1.091 | 13 | 132 |
| Online Boutique | 6 | 57 | 3 | 22 | 357 | 3 | 12 |

Giữ nguyên teastore-db, teastore-registry, redis-cart, loadgenerator và frontend theo [cấu hình gốc](../../scripts/single_node_scale.py). Mỗi quan hệ được chọn tạo một phép thử cho từng cặp bản sao nguồn và đích. Mỗi phép thử chính có tối đa năm phép đối chứng. Các số trong bảng chỉ tính một lần đo sau thay đổi, chưa tính kiểm tra nền, khôi phục hay đo lại.

Có 120 Pod thường trú của hai ứng dụng và phần hỗ trợ. Khi hai nhánh ứng dụng thăm dò đồng thời, toàn ma trận có thể cần 199 Pod, S2 cần 133 hoặc 123 Pod, chưa gồm Kubernetes, Cilium và các thành phần hệ thống khác. Giới hạn công cụ được kiểm tra riêng cho từng tiến trình. Trước khi chạy cần đối chiếu số chỗ Pod, CPU, bộ nhớ còn trống và ràng buộc lập lịch trên từng nút làm việc. Cụm đơn nút giới hạn 110 Pod không đủ chỗ cho cấu hình này. Nếu tách ứng dụng ra từng đợt, phải báo cáo thành cấu hình khác vì thay đổi tải nền và phạm vi toàn ma trận.

[Lịch và dự trù](s2-large-plan.json) dùng lại thứ tự 18 ca của năm vòng quy mô vừa. Trong một vòng, toàn ma trận dự kiến có 18 × (1.091 + 357) = 26.064 phép thử chính. S2 có 9 × (132 + 12) = 1.296. Chênh lệch số phép thử không cho biết mức giảm thời gian. Cần xác nhận kết nối trước khi giới hạn, so khớp toàn bộ TAM với OAM sau áp dụng chính sách nền, sau đó mới đo từng cặp và kiểm tra khôi phục.

## Tái lập

Dùng đường dẫn chưa tồn tại. Tham số cuối xuất cấu hình đầu vào và lịch đầy đủ. Lệnh không kết nối Kubernetes.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.s2_large_plan large-new.json large-inputs
python -m unittest discover -s tests -p test_s2_large_plan.py
~~~

Đối chiếu mã băm đầu vào và lịch trong JSON. Bộ kiểm thử so sánh riêng từng ca với lựa chọn S2 quy mô vừa và kiểm tra số phép thử tính từ bộ lập kế hoạch với giới hạn của mô-đun thực thi. Cấu hình `large` chỉ được chọn thủ công trong `scripts.run_s2_block` trên cụm kind đơn nút đã chuẩn bị sẵn. Chưa tự động triển khai hoặc đo trên cụm thật.

## Kiểm tra trước khi đo

Sau khi xác minh kết nối mở và áp dụng chính sách cơ sở, chương trình đối chiếu kế hoạch với tệp JSON đã lưu, kiểm tra các Deployment và chính sách, rồi cộng nhu cầu của hai ứng dụng trên cùng nút. Mỗi Pod đang chiếm chỗ chỉ được tính một lần. Tệp `preflight-probe-placement.json` ghi số Pod đang chiếm chỗ, số Pod cần tạo và phần thiếu theo từng tài nguyên. Nếu thiếu, chương trình dừng trước ba lượt đo cơ sở.

Chạy `python -m unittest discover -s tests -p test_s2_large_plan.py` để kiểm tra ngoại tuyến. Khi chưa tính Pod hệ thống, mô phỏng đạt ở 199 chỗ, 10.345 mCPU và 21.432 MiB. Giảm riêng từng ngưỡng một đơn vị đều bị phát hiện dù xét từng ứng dụng riêng vẫn đạt. Thêm một Pod hệ thống vào nút có 199 chỗ cũng khiến thiếu một chỗ. Các ngưỡng dựa trên yêu cầu tài nguyên khai báo, chưa phản ánh mức sử dụng thực tế hoặc bảo đảm lập lịch thành công.

## Dự trù trên ba nút làm việc

Theo [mã tạo Pod](../../src/netpolguard/runtime/dedicated.py), Pod thăm dò nằm trên nút của Pod nguồn và yêu cầu 5 millicpu cùng 16 MiB RAM. [Phép tính ngoại tuyến](s2-worker-requests.json) ghép hai Pod này trước khi cộng tài nguyên trên từng nút. Số liệu là yêu cầu tài nguyên khai báo trong cấu hình, không phản ánh tải thực tế hoặc giới hạn sử dụng tối đa.

| Cấu hình toàn ma trận | Tổng Pod gồm thăm dò | CPU yêu cầu (millicpu) | RAM yêu cầu (MiB) | Số Pod trên ba nút nếu chia luân phiên |
|---|---:|---:|---:|---|
| TeaStore cùng Online Boutique | 199 | 10.345 | 21.432 | 66, 67, 66 |
| Train Ticket chạy riêng, 216 quan hệ | 111 | 5.715 | 7.688 | 36, 36, 39 |

Giả định mỗi nút còn trống 90 vị trí Pod, 7.000 millicpu và 14.000 MiB sau khi trừ tài nguyên hệ thống. Đây là tham số thử độ nhạy. Sắp các bản sao theo chuỗi tên ứng dụng, tên Deployment và chỉ số, sau đó chia luân phiên cho ba nút. Trong kịch bản thứ hai, phân các phần tử chỉ số chẵn cho nút đầu và chia luân phiên phần còn lại cho hai nút sau. Khi đó TeaStore cùng Online Boutique cần lần lượt 100, 48 và 51 vị trí. Nút đầu thiếu 10 vị trí dù tổng 199 vẫn nhỏ hơn 270. Kubernetes có thể phân bổ khác cả hai kịch bản.

Trước khi đo, thay các giả định bằng tài nguyên khả dụng thực tế và vị trí Pod nguồn. Nếu ứng dụng đã chạy, chỉ tính thêm phần thăm dò để tránh trừ hai lần. Kiểm tra tiếp mức sử dụng thực, trạng thái sẵn sàng và kết quả nền. Không suy ra Train Ticket có thể chạy toàn bộ từ các tổng trên.

~~~powershell
python -m scripts.s2_worker_requests worker-new.json
python -m unittest discover -s tests -p test_s2_worker_requests.py
~~~

## Đối chiếu vị trí Pod thăm dò với dữ liệu đã đo

[Phát lại 457 báo cáo](probe-placement.json) gồm 25 giai đoạn toàn ma trận của bốn lượt kind và 432 báo cáo ứng dụng từ 108 cặp EC2. Trong đó 108 báo cáo S2 của ứng dụng còn lại có kế hoạch rỗng và không tạo Pod. Từ TAM, tập quan hệ được chọn và nguồn đối chứng, chương trình xác định các Pod nguồn ban đầu, ghép UID với tên Pod thăm dò trong cùng không gian tên rồi kiểm tra nút chạy, yêu cầu 5 millicpu và 16 MiB cùng bản ghi xóa Pod.

| Dữ liệu | Toàn ma trận | S2 |
|---|---:|---:|
| kind, 25 giai đoạn | 75 | Không tính |
| EC2 nhỏ, 90 cặp | 1.710 | 315 |
| EC2 vừa, 18 cặp | 810 | 99 |

Cả 3.009 lượt tạo Pod thăm dò đều khớp vị trí nguồn và có bản ghi xóa thành công. Đây là số lượt cộng dồn, khác với số Pod tồn tại đồng thời và số lần thử TCP. Trong các lượt kind, nguồn đều ở cùng một nút trong từng bố trí dù đích có thể ở nút khác. Nhóm đã kiểm tra riêng [hai bản sao nguồn trên hai nút](multinode.md#hai-bản-sao-nguồn-nằm-trên-hai-nút) ở lượt tiếp theo. Không dùng kết quả này để xác nhận sức chứa cụm quy mô lớn.

Đặt các thư mục multinode-<mã lượt>/trial dưới thư mục cha truyền vào đầu tiên, sau đó dùng các thư mục đã giải nén của 108 cặp S2 theo thứ tự dưới đây. Tệp kết quả phải chưa tồn tại.

~~~powershell
python -m scripts.audit_probe_placement .. placement-new.json ../verify-s2-1612/out ../verify-s2-1712-r2/out ../verify-s2-1712-r3a/out ../verify-s2-1712-r3b/out ../verify-s2-1712-r4/out ../verify-s2-1712-r5/out --medium ../med18-combined/out ../verify-m06-1812/out ../verify-m10-1812/out ../verify-m14-1812/out
~~~

### Chi phí tạo Pod trong 180 cặp EC2

[Bảng từng cặp](s2-probe-cost.csv) tách số lượt tạo Pod thăm dò khỏi số lần thử kết nối chính. Chỉ tính hai nhánh sau thay đổi. Mỗi nhánh toàn ma trận kiểm tra cả hai ứng dụng. S2 chỉ tạo Pod cho ứng dụng có quan hệ được chọn. Số Pod bao gồm nguồn kiểm tra cổng lắng nghe. Số lần thử chính loại các phép đối chứng.

| Quy mô | Cặp | Lượt tạo Pod toàn ma trận → S2 | Giảm | Lần thử chính toàn ma trận → S2 | Giảm |
|---|---:|---:|---:|---:|---:|
| Nhỏ | 90 | 1.710 → 315 | 81,58% | 7.470 → 360 | 95,18% |
| Vừa | 90 | 4.050 → 495 | 87,78% | 42.570 → 2.160 | 94,93% |

Một Pod có thể thử nhiều đích nên hai tỷ lệ khác nhau. Mỗi cặp nhỏ dùng 19 Pod ở nhánh toàn ma trận, còn S2 dùng 4 khi đổi TeaStore hoặc 3 khi đổi Online Boutique. Ở quy mô vừa, các số tương ứng là 45, 8 và 3. Các tỷ lệ trong bảng tính trên tổng từng quy mô. Không quy đổi trực tiếp thành mức giảm thời gian, bộ nhớ hay tiền thuê máy.

Chạy lệnh dưới đây với dữ liệu gốc của 18 đợt và tên đầu ra mới. Trong 720 báo cáo theo ứng dụng, 180 báo cáo có kế hoạch rỗng. 540 báo cáo có thăm dò được kiểm tra ánh xạ từng bản sao nguồn, nhãn, không gian tên, nút, danh tính Cilium, mẫu kết nối và bản ghi xóa Pod. Đây là đối chiếu cấu hình và nhật ký, chưa so sánh trực tiếp kết nối phát từ hai loại Pod.

~~~powershell
python -m scripts.s2_probe_cost .. pods-local.csv
~~~

## Đối chiếu với nút đơn đã dùng cho S2

[Bản ghi sức chứa](s2-archived-capacity.json) dùng trường `status.allocatable` trong `s2-<tên đợt>/out/nodes.json` và lưu SHA-256 của từng tệp. Có bản ghi cho cả 18 đợt, bao phủ 180 cặp. Trong đó 17 đợt lưu trực tiếp tệp nút. Với sáu cặp đầu vòng 1 quy mô vừa, chương trình kiểm tra SHA-256 của [gói khôi phục](s2-medium-r1.md), đối chiếu từng byte của 324 tệp thuộc case00 đến case05 rồi đọc `out/nodes.json` trong `archives/context18/data.tar.xz`. Chỉ sáu cặp đã hoàn thành được tính.

| Quy mô cũ | Số đợt có bản ghi | Số cặp | Giới hạn Pod | CPU phân bổ được | Thiếu tối thiểu khi chạy cấu hình lớn |
|---|---:|---:|---:|---:|---|
| Nhỏ | 6 | 90 | 110 | 4 vCPU | 89 chỗ Pod, 6.345 mCPU và hơn 5.730 MiB |
| Vừa | 12 | 90 | 150 | 8 vCPU | 49 chỗ Pod và 2.345 mCPU |

Chỉ tăng giới hạn Pod vẫn thiếu CPU. Cần kiểm tra cả ba tài nguyên sau khi trừ Pod hệ thống. Chạy hai ứng dụng lần lượt sẽ thay đổi cách đo thời gian, nên không gộp kết quả đó vào chuỗi chạy đồng thời. Đây là đối chiếu với cấu hình lịch sử, chưa đo quy mô lớn. Để tái lập, chạy `python -m scripts.s2_archived_capacity .. capacity-local.json` với 18 thư mục đợt chạy trong `..` và gói `NetPolGuard-S2-medium-recovered06.zip` trong `../..`.

## Tổng hợp sau khi đo

Lệnh dưới đây chỉ đọc dữ liệu của các đợt đã xuất từ cụm. Thay hai đường dẫn ví dụ bằng danh sách thư mục kết quả thực tế, mỗi thư mục chứa block.json. Ghi vào tệp mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.summarize_s2 large large-summary.json large-r1-01 large-r1-02
~~~

Lệnh dùng cùng kế hoạch đã cố định với bộ chạy. Mỗi đợt phải có schedule.json khớp cả cấu hình, lịch và mã băm thay đổi. Bản ghi preflight-probe-placement.json phải thể hiện một nút đủ điều kiện, ít nhất 120 Pod đang chiếm chỗ, đủ chỗ tạo thêm 79 Pod và không báo thiếu CPU, bộ nhớ hoặc chỗ Pod. Số chỗ thực tế cần tính cả Pod hệ thống. Đây là đối chiếu bản ghi lúc chạy, không đo lại tài nguyên của nút.

Chỉ xem lịch đã đủ khi scheduleComplete bằng true và không còn vị trí trong missing. Một đợt hợp lệ riêng lẻ chưa đại diện cho 90 cặp. Nếu còn thiếu, giữ nguyên dữ liệu và xác định vòng cùng chỉ số cần đo tiếp. Không nhập kết quả quy mô vừa vào chuỗi lớn dù hai chuỗi dùng chung thứ tự ca. Kiểm thử ngoại tuyến với dữ liệu giả lập không cung cấp thời gian hay độ chính xác ở 57 Pod.
