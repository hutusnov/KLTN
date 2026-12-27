# Kiểm tra vị trí Pod trên một cụm nhiều nút

Mục tiêu là kiểm tra cùng một ý định kết nối khi Pod nguồn và đích nằm cùng nút hoặc khác nút trong một cụm Kubernetes. Đây là phép kiểm tra bổ sung cho RQ1, tách khỏi 180 cặp EC2. Hai nút thực thi cần được chỉ định rõ. Phép thử chỉ sử dụng hai nút trong cụm, không đánh giá tải của cả cụm hay liên lạc giữa hai cụm.

| Thành phần | Cùng nút | Khác nút |
|---|---|---|
| frontend, outsider, control và ba Pod thăm dò | A | A |
| API và Pod đối chứng mạng | A | B |

Mỗi cấu hình có không gian tên riêng và năm Deployment, mỗi Deployment có một bản sao. TAM quy định frontend và control được truy cập API qua TCP 8080, outsider bị từ chối. Nguồn control kiểm tra dịch vụ lắng nghe. Đích đối chứng mạng nhận TCP 8090 và chặn TCP 8091.

| Giai đoạn | Dự kiến |
|---|---|
| Nền | Khớp 3/3 |
| blocked | Thiếu quyền frontend tới API |
| Khôi phục lần 1 | Khớp 3/3 |
| open | Thừa quyền outsider tới API |
| Khôi phục lần 2 | Khớp 3/3 |

Mỗi giai đoạn đo toàn bộ ba quan hệ, một lần thử TCP mỗi quan hệ và năm đối chứng mỗi lần thử. Hai cấu hình có 30 lần đo chính và 150 phép đối chứng. Thời hạn kết nối hai giây, giới hạn CPU mỗi Pod thăm dò 100m, chờ sẵn sàng tối đa 240 giây và kiểm tra mỗi hai giây.
## Kết quả trên cụm kind ngày 20/12/2026

[Lượt chạy 50577083125](https://github.com/hutusnov/KLTN/actions/runs/50577083125) tại 3eff7868 dùng Kubernetes 1.33.0, Cilium 1.18.3, một nút điều khiển và ba nút làm việc. Cả bốn nút là container trên một máy GitHub Actions. Mỗi nút báo 2 CPU và 8.122.952 KiB bộ nhớ có thể phân bổ. Không cộng các con số này thành tài nguyên của bốn máy độc lập.

Nút A là npg-synthetic-worker, nút B là npg-synthetic-worker2. Nút làm việc thứ ba không chứa Pod của hai bộ thử. Mỗi bố trí có năm Pod thường trực và thêm ba Pod thăm dò trong từng lượt. Nhóm đối chiếu UID từng Pod với nút và trạng thái điểm cuối trong Cilium trước và sau thăm dò. Hai bố trí chạy lần lượt trong hai không gian tên riêng.

| Bố trí | Nền | Chặn frontend | Khôi phục | Mở cho outsider | Khôi phục |
|---|---|---|---|---|---|
| Cùng nút | Khớp 3/3 | Thiếu quyền 1/3 | Khớp 3/3 | Thừa quyền 1/3 | Khớp 3/3 |
| Khác nút | Khớp 3/3 | Thiếu quyền 1/3 | Khớp 3/3 | Thừa quyền 1/3 | Khớp 3/3 |

Cả 10 giai đoạn cho đúng tập quan hệ và chiều sai lệch dự kiến. Có hai lỗi được lặp ở hai bố trí. Lượt này dùng một bản sao mỗi Deployment. Phép thử hai bản sao được trình bày riêng bên dưới. Không cộng kết quả vào 180 cặp EC2. Cụm đã được dọn sau phép thử.

[Tóm tắt từng giai đoạn](multinode-kind.json) được tính lại bằng lệnh bên dưới từ thư mục trial trong gói NetPolGuard-Multinode-placement-50577083125-1.zip. Kết quả trùng với summary.json và replay.json sau khi chuẩn hóa dấu xuống dòng. SHA-256 của gói là `5106eb149e33d1754cfee35016ed98587154a2738af35a58b4e899e32fad2742`. Các lệnh đo, thời gian bắt đầu, kết thúc và mã thoát nằm trong các tệp *-probe.json ở từng bố trí. Để đo mới, chọn [Pod placement on disposable kind](../../.github/workflows/placement-kind.yml) và chạy thủ công.

```powershell
$env:PYTHONPATH = "src;."
python -m scripts.audit_multinode trial/inputs trial placement-local.json
```

## Hai bản sao API trong cùng một lượt đo

[Lượt 50627749355](https://github.com/hutusnov/KLTN/actions/runs/50627749355) ngày 20/12/2026 tại b7a9fc76 dùng cụm kind mới với cùng cấu hình 1+3, Kubernetes 1.33.0 và Cilium 1.18.3. Trong không gian tên npg-remediation-spread-api có năm Deployment với sáu Pod. Ba nguồn frontend, control và outsider ở nút A. API có hai bản sao, mỗi nút A và B một bản. Pod đối chứng mạng ở B. Mỗi lượt tạo ba Pod thăm dò trên A, nâng tổng số Pod trong không gian tên lên chín khi đo.

Nhóm giới hạn API ở hai nút bằng nodeAffinity và buộc hai bản sao khác nút bằng podAntiAffinity. Công cụ ghép mã định danh của từng Pod với bằng chứng Cilium và kiểm tra đủ ba nguồn nhân hai đích. Mỗi cặp thử một lần TCP 8080, thời hạn hai giây. Hai cột dưới đây đếm số kết nối khớp TAM trên ba nguồn.

| Giai đoạn | API cùng nút A | API khác nút B | Sai lệch tại cả hai bản sao |
|---|---:|---:|---|
| Nền | 3/3 | 3/3 | Không |
| Chặn frontend | 2/3 | 2/3 | Thiếu quyền của frontend |
| Khôi phục | 3/3 | 3/3 | Không |
| Mở cho outsider | 2/3 | 2/3 | Thừa quyền của outsider |
| Khôi phục | 3/3 | 3/3 | Không |

[Kết quả theo nút](multinode-spread.json) khớp dự kiến ở cả năm giai đoạn, gồm 30 lần thử chính và 150 phép đối chứng. Nhật ký xác nhận đã xóa đủ 15 Pod thăm dò và quy trình đã dọn cụm. Bốn lần kết nối sai lệch bắt nguồn từ hai lỗi chính sách. Trong lượt này, hai bản sao chịu cùng một thay đổi. Lượt kế tiếp tách chính sách theo bản sao.

Chọn tùy chọn spread của quy trình trên để chạy lại. Nếu dùng lệnh thủ công, thêm `--spread-api` vào cả bước chuẩn bị và bước chạy, chỉ triển khai thư mục spread-api. Lệnh kiểm tra sau giải nén giống lượt trước. Gói NetPolGuard-Multinode-placement-50627749355-1.zip có SHA-256 `bc1e52e342072f4b3c9c365a8b15128cc129b349c1c8e1f00f2bb0a290eeea21`.

## Khi chỉ một bản sao sai quyền

[Lượt 50629282661](https://github.com/hutusnov/KLTN/actions/runs/50629282661) tại 1104cd5e ngày 20/12/2026 giữ bố trí hai bản sao trên cụm kind 1+3, Kubernetes 1.33.0 và Cilium 1.18.3. Trong không gian tên npg-remediation-one-api, trình chạy gắn nhãn netpolguard.io/replica lần lượt là a và b lên hai Pod API sau khi Deployment sẵn sàng. Chính sách api-stable giữ nguyên quyền của A. Chỉ api-ingress chọn B chịu thay đổi. TAM vẫn có ba quan hệ với cùng đích API. Mỗi lượt đo trực tiếp sáu cặp Pod qua TCP 8080, thời hạn hai giây, một lần thử mỗi cặp.

| Ca | Kỳ vọng | API ở A | API ở B | Kết luận của công cụ | Mã thoát |
|---|---|---|---|---|---:|
| frontend đến API | Cho phép | Cho phép | Từ chối | Thiếu quyền | 1 |
| outsider đến API | Từ chối | Từ chối | Cho phép | Thừa quyền | 1 |

Ở mỗi ca lỗi, chỉ một trong sáu cặp sai kỳ vọng. Nếu chỉ thử bản sao A, cả hai lỗi đều không xuất hiện trong kết quả. NetPolGuard thử cả hai đích và giữ được sai lệch trong kết luận theo quan hệ. Khi đo nền và sau mỗi lần khôi phục, cả sáu cặp đều khớp, mã thoát bằng 0. Năm giai đoạn có 30 lần thử chính và 150 phép đối chứng. [Kết quả theo từng nút](multinode-one-api.json) khớp dữ liệu phát lại. Cụm đã được dọn.

Nhóm chủ động gắn nhãn để kiểm tra tình huống hai bản sao có quyền khác nhau. Không suy ra lỗi do đường mạng liên nút, tỷ lệ gặp lỗi này trong thực tế hoặc hiệu quả của S2. Chưa thử thay Pod khi đo. Nhãn bổ sung trên Pod không tồn tại sau khi Deployment tạo lại Pod.

Để tái lập, chọn one_api trong quy trình trên hoặc dùng `--one-api` ở cả hai lệnh chuẩn bị và chạy với thư mục one-api. Trình chạy ghi các lệnh gắn nhãn vào label-a.json và label-b.json. Phát lại bằng cùng lệnh kiểm tra như lượt đầu. Gói NetPolGuard-Multinode-placement-50629282661-1.zip có SHA-256 `d5fd55990884a9415d0bf3463840cad5b09aa341d49bdf6b07e954729c1679dc`.

## Chuẩn bị ngoại tuyến

Chạy từ gốc kho mã với môi trường Python của dự án. Thay worker-a và worker-b bằng tên nút thực thi có nhãn kubernetes.io/hostname trùng tên nút. Chọn thư mục mới cho từng lần chạy.

```powershell
$env:PYTHONPATH = "src"
python -m scripts.prepare_multinode_fixture --worker-a worker-a --worker-b worker-b --output results/topology-inputs
```

[Chương trình chuẩn bị](../../scripts/prepare_multinode_fixture.py) ghi hai bộ cấu hình và manifest.json. Mô hình tĩnh xét chính sách áp dụng cho Pod theo nhãn. Không suy ra vị trí thực tế hoặc kết quả thăm dò từ nodeSelector.

## Thực thi khi được phép sử dụng cụm cô lập

Dùng cụm thử nghiệm riêng đã cài Cilium. Kiểm tra hai namespace dự kiến chưa tồn tại, tránh sử dụng lại namespace của ứng dụng đang hoạt động. Ví dụ sau tạo tài nguyên, cần thay tên ngữ cảnh và đường dẫn kubeconfig bằng thông tin của lab. Không chạy song song thay đổi chính sách khác. Mỗi lệnh phải thành công trước khi tiếp tục.

```powershell
$context = "kind-lab"
$config = "./lab.config"
foreach ($layout in "same-node","cross-node") {
    $dir = "results/topology-inputs/$layout"
    kubectl --context $context --kubeconfig $config create -f "$dir/app.yaml"
    if ($LASTEXITCODE) { throw "Deployment failed" }
    kubectl --context $context --kubeconfig $config create -f "$dir/controls-app.yaml" -f "$dir/baseline.yaml"
    if ($LASTEXITCODE) { throw "Baseline failed" }
}
python -m scripts.run_multinode --context $context --kubeconfig $config --worker-a worker-a --worker-b worker-b --output results/topology-run --execute-isolated-lab
```

[Trình chạy](../../scripts/run_multinode.py) tạo lại đầu vào từ mã đang dùng. Lưu phiên bản mã, cấu hình nút, Cilium, lệnh, thời điểm, mã thoát và dữ liệu đo. Kiểm tra nền trước khi sửa, áp dụng lại chính sách nền sau mỗi ca và thăm dò lại. Nếu tiến trình bị buộc dừng, cần kiểm tra chính sách trước khi chạy tiếp. Trình chạy để lại hai namespace ở trạng thái nền sau khi hoàn tất. Sau khi xuất bằng chứng, thu hồi hai namespace thử nghiệm do đợt này tạo theo quy trình của lab.

## Đối chiếu sau khi xuất dữ liệu

```powershell
python -m scripts.audit_multinode results/topology-run/inputs results/topology-run results/topology-audit.json
```

[Bộ kiểm tra](../../scripts/audit_multinode.py) đối chiếu UID từng Pod với nút trong bản ghi Cilium, xác nhận Pod thăm dò ở cùng nút với nguồn và đích đối chứng cùng nút với API. Kiểm tra cả danh tính, phiên bản chính sách, tập kết nối và đối chứng. Kết quả khác dự kiến ở ca lỗi được giữ trong observed với agrees bằng false. Thiếu bằng chứng hoặc khôi phục không đạt làm dừng xác minh. Không dùng thời gian của hai cấu hình để suy ra riêng chi phí truyền liên nút vì vị trí đích, namespace và thời điểm thực thi cùng thay đổi.

## Kiểm tra số lần thử

Mỗi giai đoạn dự kiến có ba lần thử chính. Mỗi lần có ba đối chứng trước và hai đối chứng sau. Hai cấu hình, mỗi cấu hình năm giai đoạn, tương ứng 30 lần thử chính và 150 đối chứng theo kế hoạch. Chương trình tính tổng từ từng giai đoạn đã xác minh. Mỗi Pod thăm dò phải có đúng một bản ghi xóa thành công. Thiếu mẫu, đối chứng không hợp lệ hoặc danh sách Pod thay đổi đều khiến bước đối chiếu thất bại.

Ngày 17/12/2026, nhóm dùng lại [dữ liệu S2 một nút](s2-small-r1/README.md) để kiểm tra riêng hàm đếm. Có 54 lượt ứng dụng thực hiện thăm dò, gồm 36 lượt toàn ma trận và 18 lượt S2. Tổng cộng có 1.566 lần thử chính và 7.830 đối chứng. Bỏ qua các lượt không thăm dò của ứng dụng ngoài phạm vi S2. Phép kiểm tra này không xác nhận vị trí Pod trên nhiều nút.

Sau khi giải nén theo hướng dẫn S2, chạy đoạn Python sau tại thư mục gốc với PYTHONPATH trỏ đến src.

~~~python
from collections import Counter
from pathlib import Path
from scripts.audit_multinode import read, attempt_counts

runs, totals = set(), Counter()
for path in Path('../verify-s2-1612/out').glob('case*/[fc]*/*/oam.json'):
    oam = read(path)
    if not oam['attempts']:
        continue
    evidence = read(path.parent / 'evidence.json')
    assert evidence['runId'] not in runs
    runs.add(evidence['runId'])
    totals.update(attempt_counts(evidence, oam))
print(len(runs), totals)
~~~

## S2 khi nhãn phân biệt bản sao chỉ có trên Pod

[Lượt 50630682402](https://github.com/hutusnov/KLTN/actions/runs/50630682402) tại 85db3903 lặp lại hai ca chỉ thay đổi quyền của B trên cụm kind mới với cùng cấu hình 1+3. Tệp Deployment không có nhãn bổ sung trên Pod. S2 chỉ đọc tệp chọn 0/3 quan hệ ở cả hai ca. Với `--check-empty-scope`, công cụ phát hiện cả ba quan hệ cần đo, chưa gửi thăm dò và trả mã 3. Trình chạy thí nghiệm gọi riêng toàn ma trận. Mã Pod, vị trí và nhãn giữa hai bước đều khớp.

| Ca | Kiểm tra phạm vi | Đo toàn ma trận | Sai lệch chỉ xảy ra ở B |
|---|---:|---:|---|
| Chặn frontend | 0,95 giây | 81,06 giây | Thiếu quyền |
| Mở cho outsider | 1,05 giây | 77,96 giây | Thừa quyền |

Cả hai kết luận sai lệch do toàn ma trận đưa ra. Không tính là S2 tự phát hiện lỗi hoặc tiết kiệm thời gian. Mỗi thời gian tính từ lúc gọi đến khi tiến trình CLI kết thúc, một lượt mỗi ca. Không gộp với 108 cặp EC2. [Bảng kết quả](multinode-guard.json) ghi cả năm giai đoạn, 30 lần thử chính và 150 phép đối chứng. Đã xác nhận khôi phục và dọn cụm.

Chọn guard trong quy trình thủ công hoặc chuẩn bị one-api như trên rồi thêm `--guard` khi chạy scripts.run_multinode. Tệp *-guard-command.json lưu lệnh S2. Phát lại bằng scripts.audit_multinode như trên. Gói NetPolGuard-Multinode-placement-50630682402-1.zip có SHA-256 `96bbcc1fb9be903fb731a6d697d9bcb132d49039f5d8faed3823e7aa5317c9f4`.

### Tính nhất quán của nhãn trong lúc xác định bản sao

Bộ chọn S2 đã kiểm tra phạm vi thiếu ngay cả khi kế hoạch ban đầu có chọn một phần quan hệ. Trước khi đưa danh sách Pod cho bộ chọn, RuntimeClient kiểm tra số bản sao mong muốn, UID và chủ sở hữu. Bổ sung so sánh nhãn giữa lần liệt kê Pod và lần đọc từng Pod để kiểm tra chủ sở hữu. Nếu nhãn thay đổi hoặc Pod bắt đầu bị xóa, danh sách đó bị loại. Bước này dùng lại hai phản hồi hiện có.

Kiểm thử mô phỏng Deployment có hai bản sao trong test_second_replica_changes_between_list_and_get giữ nguyên UID. Danh sách ổn định được chấp nhận. Khi bản sao thứ hai có thêm nhãn, mất nhãn hoặc bắt đầu bị xóa, cả ba trường hợp đều bị từ chối. Chạy lại bằng hai lệnh sau.

~~~powershell
python -m unittest discover -s tests -p test_runtime_integration.py
python -m unittest discover -s tests -p test_selector_cli.py
~~~

Hai lần đọc không tạo ảnh chụp nguyên tử của cụm. Thay đổi sau lần đọc thứ hai hoặc thay đổi rồi quay về giá trị ban đầu giữa hai lần đọc vẫn có thể không được phát hiện. Đây là kiểm thử mã, không cộng vào số lượt kind hay EC2 đã đo.

## Hai bản sao nguồn nằm trên hai nút

[Lượt 50635787116](https://github.com/hutusnov/KLTN/actions/runs/50635787116) tại 4c563e9d ngày 20/12/2026 dùng kind 0.28.0, Kubernetes 1.33.0 và Cilium 1.18.3. Một nút điều khiển và ba nút làm việc dùng chung máy chạy GitHub Actions. Hai bản sao frontend ở nút A và B, một API ở B. Nguồn đối chứng và nguồn ngoài ở A. Mỗi giai đoạn có ba quan hệ TAM, bốn lần thử TCP chính, mỗi lần thử đúng một lần với thời hạn hai giây và năm phép đối chứng. Ba Pod thăm dò ở A và một ở B. Đối chiếu UID, nút, danh tính Cilium và việc thu hồi đủ 20 lượt Pod thăm dò.

| Giai đoạn | frontend A đến API B | frontend B đến API B | Sai lệch so với TAM |
|---|---|---|---|
| Chính sách nền | Kết nối được | Kết nối được | Không |
| Chặn frontend | Hết thời gian chờ | Hết thời gian chờ | Thiếu quyền ở frontend-to-api |
| Khôi phục | Kết nối được | Kết nối được | Không |
| Mở cho nguồn ngoài | Kết nối được | Kết nối được | Thừa quyền ở outsider-to-api |
| Khôi phục | Kết nối được | Kết nối được | Không |

[Phát lại năm giai đoạn](multinode-spread-source.json) khớp cả 20 lần thử chính và 100 phép đối chứng. Hai lần hết thời gian chờ thuộc cùng một quan hệ. Kết luận thiếu quyền dựa trên đối chứng hợp lệ và phép đo trước, sau thay đổi. Trường hợp chỉ một bản sao nguồn bị chặn được thử riêng ở mục tiếp theo. Đây là lượt toàn ma trận trên ứng dụng mô phỏng, tách khỏi 108 cặp EC2 và tập 457 báo cáo trước đó.

Chọn spread_source trong placement-kind, tắt các tùy chọn khác. ZIP placement-50635787116-1 có SHA-256 7a43e9c8adbebd4c3c875b32a5811396947017697422e408fbff32be500a5865. Từ gốc kho, thay evidence bằng thư mục giải nén và dùng tên đầu ra mới.

~~~powershell
$env:PYTHONPATH = 'src;.'
python -m scripts.audit_multinode evidence/trial/inputs evidence/trial source-replay-new.json
~~~

## Chỉ một bản sao nguồn mất quyền

[Lượt 50636965903](https://github.com/hutusnov/KLTN/actions/runs/50636965903) tại ba9838ff ngày 20/12/2026 giữ nguyên bố trí hai bản sao frontend và một API, Kubernetes 1.33.0, Cilium 1.18.3. Nhóm gắn nhãn netpolguard.io/replica lần lượt là a và b cho hai Pod frontend. Cả hai đều phải kết nối được đến API qua TCP 8080 theo TAM. Trong giai đoạn gây lỗi, quy tắc nhận kết nối của API chỉ cho phép frontend có nhãn a và nguồn đối chứng.

| Giai đoạn | Nguồn A khác nút API | Nguồn B cùng nút API | Kết quả |
|---|---|---|---|
| Nền | Kết nối được | Kết nối được | Khớp |
| Giới hạn theo nhãn a | Kết nối được | Hết thời gian chờ | Thiếu quyền frontend-to-api |
| Khôi phục | Kết nối được | Kết nối được | Khớp |
| Mở cho nguồn ngoài | Kết nối được | Kết nối được | Thừa quyền outsider-to-api |
| Khôi phục | Kết nối được | Kết nối được | Khớp |

Nếu chỉ thử từ A, kết nối thành công sẽ che mất lỗi của B. Khi đo cả hai bản sao, NetPolGuard phát hiện một quan hệ thiếu quyền dù một trong hai đường truyền vẫn hoạt động. Nhãn và vị trí nút được gắn cố định trong lượt này nên chưa thể tách riêng ảnh hưởng của vị trí nút. Không dùng kết quả toàn ma trận này để tính độ bao phủ S2.

[Phát lại dữ liệu](multinode-one-source.json) xác nhận 20 phép thử chính, 100 phép đối chứng và 20 lượt Pod thăm dò được thu hồi. Mỗi cặp Pod được thử một lần với thời hạn hai giây. Chọn one_source trong placement-kind và tắt các tùy chọn khác. Dùng cùng lệnh phát lại ở trên với ZIP placement-50636965903-1, SHA-256 a79384a115bba1cde8e02a5a0a6178d80f0441d96b57b3d9bc7f0842bae99225.

## S2 khi chỉ một bản sao nguồn mất quyền

[Lượt 50638240547](https://github.com/hutusnov/KLTN/actions/runs/50638240547) tại ad27a717 dùng lại bố trí one-source với Kubernetes 1.33.0 và Cilium 1.18.3. Trong mỗi ca, nhóm chạy S2 trước rồi chạy toàn ma trận trên cùng các Pod và cùng chính sách. Các lần đo nền và khôi phục chỉ chạy toàn ma trận. Đối chiếu UID, nhãn, nút của Pod, nội dung chính sách, tham số và thứ tự chạy cho từng cặp.

| Thay đổi | Kết quả của cả hai chiến lược | Thử chính S2 / toàn ma trận | Giây S2 / toàn ma trận |
|---|---|---:|---:|
| Giới hạn frontend theo nhãn a | A kết nối được, B hết thời gian chờ. Thiếu quyền frontend-to-api | 4 / 4 | 76,02 / 78,17 |
| Mở cho nguồn ngoài | A và B kết nối được. Thừa quyền outsider-to-api | 4 / 4 | 71,01 / 71,14 |

**S2 phát hiện cùng hai sai lệch, mức giảm số lần thử là 0%.** Cả ba quan hệ đều đi đến API có chính sách nhận kết nối bị sửa. S2 chọn cả ba theo bộ chọn đích, không kích hoạt cơ chế chuyển sang toàn ma trận do dữ liệu thiếu. Hai bản sao frontend tạo hai đường truyền cho cùng một quan hệ nên có bốn lần thử chính. Ví dụ này cho thấy thu hẹp phạm vi phụ thuộc vào các quan hệ trong TAM và chính sách thay đổi. Không suy ra lợi thế thời gian từ một lần đo cho mỗi ca với thứ tự cố định.

Trong [kết quả phát lại](multinode-source-pair.json), tổng cấp cao nhất chỉ gồm năm lượt toàn ma trận với 20 phép thử chính và 100 đối chứng. Hai bản ghi s2 lồng trong blocked và open bổ sung 8 phép thử chính và 40 đối chứng. Toàn đợt có 7 mã lượt khác nhau, 28 phép thử chính và 140 đối chứng. Khi so sánh chỉ lấy hai ca ghép cặp, mỗi chiến lược có 8 phép thử chính và 40 đối chứng. Thời gian tính từ lúc gọi đến lúc kết thúc từng lệnh trong tệp *-guard-command.json và *-probe.json. Không gộp với các cặp EC2.

Để tái lập, bật one_source và guard trong placement-kind, tắt các tùy chọn khác. ZIP placement-50638240547-1 có SHA-256 53ac66beb653ae16b0ea39cd7ca12c6132b91fc2354e93e4534c06b164701d21. Sau khi giải nén vào evidence, dùng lệnh phát lại ở trên với tên đầu ra mới.

### Vị trí dịch vụ và cơ sở dữ liệu Train Ticket

[Lượt 50839649574](https://github.com/hutusnov/KLTN/actions/runs/50839649574) tại 49434540 dùng hai cụm kind riêng, mỗi cụm một nút điều khiển và ba nút thực thi, Kubernetes 1.33.0, Cilium 1.18.3. Các nút trong mỗi cụm dùng chung một máy chủ. Có bốn Pod ứng dụng (config, station và hai MongoDB), ba Pod hỗ trợ và 21 Pod hệ thống. Mỗi Deployment ứng dụng có một bản sao. Thời hạn 1 giây, một lần thử mỗi cặp, chờ sẵn sàng tối đa 240 giây.

Giữ nguồn ts-config-service và Pod thăm dò của nó trên worker, giữ station và cơ sở dữ liệu của station trên worker3. Chỉ thay đổi nút đặt ts-config-mongo giữa hai cấu hình. Cùng một thay đổi bộ chọn nguồn làm mất quyền truy cập MongoDB qua TCP 27017. Mỗi bố trí đo một cặp, toàn ma trận trước.

| Nút đặt MongoDB | Toàn ma trận (6 quan hệ, 4 Pod thăm dò) | S2 (2 quan hệ, 3 Pod thăm dò) | Kết quả chung |
|---|---:|---:|---|
| worker, cùng nguồn | 47,73 giây | 30,02 giây | r023 thiếu quyền |
| worker2, khác nguồn | 54,50 giây | 36,04 giây | r023 thiếu quyền |

[Phát lại theo UID](ticket-placement.json) kiểm tra vị trí và danh tính Cilium của Pod nguồn và Pod thăm dò, UID đích, mẫu kết nối và trạng thái thu hồi. Cả hai bố trí kết nối được khi mở, ở chính sách nền và sau khôi phục. S2 chọn r023 và r162. Không có sai lệch khác trong sáu quan hệ theo toàn ma trận. Đây là kiểm chứng chức năng bổ sung, không dùng chênh lệch giữa hai máy chạy để suy ra độ trễ liên nút, không gộp với EC2 hoặc 34 cặp đơn nút.

Với hai ZIP theo tên trong tệp kết quả, chạy từ gốc kho mã và dùng tệp đầu ra mới.

```powershell
python -m scripts.replay_ticket_placement ../.. placement-new.json
git diff --no-index --ignore-cr-at-eol docs/experiments/ticket-placement.json placement-new.json
```

### Chuẩn bị cho bốn máy ảo độc lập

Lưu ảnh chụp từ `kubectl get nodes -o json` vào nodes.json và xuất machines.json từ danh sách máy đang chạy của đúng đợt đo. Tệp thứ hai là đối tượng JSON ánh xạ IPv4 nội bộ sang mã máy ảo, chỉ gồm bốn máy. Không suy ra danh sách này từ chính nút Kubernetes. Giữ cả hai tệp trong hồ sơ gốc của đợt đo.

~~~powershell
python -m scripts.prepare_ticket_workers nodes.json machines.json prepared.json
~~~

Công cụ đối chiếu địa chỉ và mã máy khi nút có providerID, yêu cầu bốn mã khởi động khác nhau, một nút điều khiển và ba nút thực thi sẵn sàng. Thứ tự mã máy xác định lần lượt nút nguồn, nút đích ở ca khác nút và nút của nhóm station. Dùng tên nút khi kiểm tra vị trí quan sát, dùng nhãn hostname khi lập nodeSelector. Tệp xuất giữ mã băm hai đầu vào, bảng phân vai và hai bộ cấu hình. Công cụ chỉ chuẩn bị dữ liệu. Khi chạy cần lưu lại vị trí Pod thực tế, đối chiếu với bảng phân vai và kiểm tra lại danh tính Cilium. Bốn máy ảo riêng vẫn có thể dùng chung máy chủ vật lý.
Kết quả triển khai thực tế trên bốn máy ảo được trình bày riêng trong [thử nghiệm EC2](vm-placement.md).
