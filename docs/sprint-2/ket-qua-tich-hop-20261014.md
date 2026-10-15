# Kết quả tích hợp với Hữu Tú — 14/10/2026

## Yêu cầu và kết luận

Hoàn thiện tích hợp tuần 3–4 ngay trong KLTN theo bộ `DOCS FROM HUU TU`, sửa các vấn đề đã ghi nhận và có kiểm chứng thật. **Đã hoàn tất tích hợp trong phạm vi prototype được hỗ trợ trên Docker Desktop/kind/Cilium một node.** Không đồng nghĩa hoàn tất benchmark nghiên cứu, đa node, mọi CNI hoặc toàn bộ Job 4.1 runtime/change-aware.

Đã chạy đạt **110 unit test**, **7 ca cluster đúng kỳ vọng**, với **93 mẫu socket chính và 465 phép đo control**. Bảy OAM đều hợp lệ, kết quả comparator tái tính khớp chính xác các trường đã lưu; cleanup, barrier và kiểm tra danh tính đều đạt. Bảy lượt replay thêm qua `run-offline` cũng khớp kết quả và hash artifact.

Bằng chứng tổng hợp: [verification.json](../../results/s2-final-verification-20261014/verification.json), [runtime-summary.json](../../results/s2-final-verification-20261014/runtime-summary.json), [tests.txt](../../results/s2-final-verification-20261014/tests.txt), [acceptance.json](../../results/s2-acceptance-20261014/acceptance.json).

## Tổng hợp kiến thức

Tương thích cần đồng thời đúng cấu trúc TAM/OAM, đúng quy tắc comparator và đúng ý nghĩa bằng chứng producer. Schema hợp lệ không chứng minh một boolean control là có căn cứ. Vì vậy listener phải độc lập expected, control phải gắn với từng attempt và thời gian đo, còn lỗi cleanup phải tách khỏi kết luận connectivity.

Đồng hồ Windows và máy ảo Docker có thể lệch nhau. Không kiểm tra thứ tự control bằng cách so UTC của host với UTC socket của VM. Bản cuối dùng monotonic của cùng tiến trình để kiểm tra trước/sau; giữ nguyên UTC/raw socket để truy vết và đối chiếu Hubble.

`run-offline` chỉ chạy lại dữ liệu đã có. Cả bảy replay sau tích hợp đều ghi `runtimeExecuted: false`; không cộng chúng vào số ca cluster hoặc số mẫu mới.

## Nội dung đã làm

| Thành phần | Thay đổi và căn cứ |
|---|---|
| Phần Tú | Giữ nguyên TAM/OAM schemas, validators, comparator, Change Analyzer/Planner. Đưa nguyên byte module [orchestration](../../src/netpolguard/orchestration/offline.py) và [10 test offline](../../tests/test_offline_run.py) từ bộ mới vào KLTN; hash nguồn/đích trong acceptance.json |
| CLI chung | [cli.py](../../src/netpolguard/cli.py) có cả `probe` và `run-offline`, giữ các lệnh validate/diff/analyze/plan |
| Listener | [controls.py](../../src/netpolguard/runtime/controls.py) dùng socket riêng witness → target trước/sau attempt, không tra expected=allow trong TAM |
| Control mạng | Source → sentinel allow và deny theo cùng TCP/UDP; negative control yêu cầu timeout cùng Hubble POLICY_DENIED khớp tuple/cửa sổ. Lưu raw kết quả, UID, protocol/port, UTC và monotonic theo attempt |
| Danh tính và Service | [runner.py](../../src/netpolguard/runtime/runner.py) và [dedicated.py](../../src/netpolguard/runtime/dedicated.py) kiểm tra owner/namespace/labels/node, Cilium identity và EndpointSlice trước/sau; probe không được là backend ready; từ chối source/probe có sidecar/init/ephemeral container ngoài phạm vi |
| Lifecycle | Giữ nguyên các trường của `compare(TAM,OAM)`; `orchestration.exitCode` quyết định process exit. Cleanup failure có thể có connectivity=0 nhưng process=3, có trường và tài liệu rõ ràng |
| Tái lập | [run_s2_lab.py](../../scripts/run_s2_lab.py), [run_s2_edges.py](../../scripts/run_s2_edges.py), [verify_s2_integrated.py](../../scripts/verify_s2_integrated.py); thư mục output mới, giữ cả lượt lỗi |

Hợp đồng cấu hình, thứ tự control, phạm vi và mã thoát: [runtime-controls.md](../runtime-controls.md). Hướng dẫn phần Tú: [offline-orchestration.md](../offline-orchestration.md).

## Kết quả thực nghiệm mới

Môi trường: cụm `kind-netpolguard`, Kubernetes v1.33.0, Cilium 1.18.3, một node trên Docker Desktop; namespace `kltn-s2`. Xem [versions](../../results/s2-integrated-final-20261014/versions.txt), [Cilium manifest](../../results/s2-integrated-final-20261014/cilium.txt), [nodes](../../results/s2-integrated-final-20261014/nodes.txt).

| Ca | Mẫu chính | Control | Kết quả relation | Process exit |
|---|---:|---:|---|---:|
| [Baseline](../../results/s2-integrated-final-20261014/baseline/report.json) | 18 | 90 | 3 match | 0 |
| [Chặn nhầm](../../results/s2-integrated-final-20261014/blocked/report.json) | 18 | 90 | 2 match, 1 under-permission | 1 |
| [Mở thừa](../../results/s2-integrated-final-20261014/open/report.json) | 18 | 90 | 2 match, 1 over-permission | 1 |
| [TAM toàn deny, policy mở](../../results/s2-edges-final-20261014/all-deny/report.json) | 18 | 90 | 3 over-permission | 1 |
| [UDP echo/deny](../../results/s2-edges-final-20261014/udp/report.json) | 9 | 45 | 2 match, 1 inconclusive | 3 |
| [Control mạng lỗi](../../results/s2-edges-final-20261014/network-control-failure/report.json) | 6 | 30 | 3 inconclusive | 3 |
| [Control listener lỗi](../../results/s2-edges-final-20261014/listener-control-failure/report.json) | 6 | 30 | 3 inconclusive | 3 |

Mỗi thư mục ca chứa `tam.json`, `oam.json`, `report.json`, `report.md` và `evidence.json`. `evidence.json` lưu inventory, snapshot/hash policy, barrier trước/sau, source mapping, raw samples, control theo attempt và cleanup. [artifact-hashes.json](../../results/s2-final-verification-20261014/artifact-hashes.json) lưu hash tất cả artifact; [code-hashes.json](../../results/s2-final-verification-20261014/code-hashes.json) lưu phiên bản nội dung code/test/config/script đã kiểm tra. Lượt acceptance xác nhận các nội dung đó không đổi.

TCP baseline/blocked/open dùng 3 attempts/cặp replica, timeout 1.5s, khoảng giữa attempts 0.2s. All-deny/UDP dùng 3 attempts, timeout 1s; hai ca control lỗi dùng 1 attempt, timeout 1s. Gate timeout 180s, poll 2s. Các cấu hình thực tế nằm trong `effectiveConfig`, không suy từ mặc định CLI. Số mẫu không phải số case thống kê độc lập.

Ca control mạng lỗi chủ động đảo hai port allow/deny trong cấu hình control; socket tới sentinel chứng minh check thất bại thật. Ca listener lỗi chọn witness `outsider` bị policy chặn tới target. Đây là **lỗi đường kiểm tra listener**, không phải thí nghiệm giết tiến trình listener. Cả hai giữ ứng dụng và TAM baseline, không coi lỗi phép đo là pass hay thiếu quyền nghiệp vụ.

Ca UDP vẫn inconclusive cho relation bị chặn: hợp đồng OAM v1alpha1 chưa suy deny từ UDP timeout. Hubble không được dùng để âm thầm nới comparator. Kết quả này là hành vi đúng kỳ vọng, không phải tất cả bảy ca đều trả pass/0.

EndpointSlice thực tế của Service `frontend-identity-check` chứa probe với `ready: false`, `serving: false`; ghi trong `identitySafetyBefore/After` của [baseline evidence](../../results/s2-integrated-final-20261014/baseline/evidence.json). Cả bảy run dọn probe thành công và các script đã khôi phục policy baseline; sentinel cùng ứng dụng lab được giữ để chạy lại.

## Unit test, replay và lỗi đã sửa

[110 tests](../../results/s2-final-verification-20261014/tests.txt) gồm test đã có của nhóm, 10 test điều phối mới của Tú, tests lifecycle/adapter và các regression: TAM toàn deny; thiếu/stale/sai target/protocol của control; listener mất sau đo; thứ tự control; negative control thiếu verdict; endpoint ready; lệch đồng hồ host/VM; cleanup failure.

Cleanup failure được kiểm tra bằng **unit test mô phỏng**, chưa chủ động gây lỗi cleanup trên cluster. Trong test, comparator/offline diff giữ exit 0 và orchestration trả exit 3. Trong bảy run cluster, cleanup đều thành công.

Thư mục [s2-integrated-20261014](../../results/s2-integrated-20261014/verification.json) giữ lượt thử ban đầu: baseline và blocked trả inconclusive do so UTC host/VM sai, open đạt sau khi sửa. Không ghi đè hay đưa các lượt đó vào bảng nghiệm thu cuối. Bản sửa được kiểm tra lại trong thư mục `s2-integrated-final-20261014` và `s2-edges-final-20261014`.

Bảy lượt [replay acceptance](../../results/s2-acceptance-20261014/acceptance.json) dùng đúng TAM/OAM của các run cuối qua CLI Tú. Từng lượt có artifact riêng dưới `results/s2-final-offline-replay-20261014`, hash hợp lệ và `run.json` hoàn chỉnh. Các replay này không tạo Pod hoặc quan sát mới.

## Cách tái lập

Từ KLTN, Docker Desktop đang chạy và kubeconfig trỏ tới cụm lab Cilium hỗ trợ. Dùng tên thư mục output chưa tồn tại và chạy tuần tự:

```powershell
.venv\Scripts\python.exe scripts/run_s2_lab.py --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/s2-tcp-NEW
.venv\Scripts\python.exe scripts/run_s2_edges.py --context kind-netpolguard --kubeconfig .kube/netpolguard.config --output results/s2-edges-NEW
.venv\Scripts\python.exe scripts/verify_s2_integrated.py --runtime results/s2-tcp-NEW --edges results/s2-edges-NEW --output results/s2-verification-NEW
```

Hai script runtime thay policy fixture trong namespace `kltn-s2`, rồi khôi phục baseline trong `finally`. Không chạy chúng đồng thời vì snapshot policy và điều kiện đo phải ổn định. Kubeconfig là file local bị gitignore, không nằm trong báo cáo.

Replay một OAM đã đo:

```powershell
.venv\Scripts\python.exe -m netpolguard run-offline --tam results/s2-tcp-NEW/baseline/tam.json --oam results/s2-tcp-NEW/baseline/oam.json --output-dir results/replay-NEW
```

## Giới hạn và bàn giao

- Hoàn tất yêu cầu tích hợp chức năng 2.1–2.5 trong phạm vi lab nêu trên; hồ sơ từng mục đã cập nhật. Chưa thao tác cập nhật/nộp Google Sheet.
- Chưa khẳng định RQ1/RQ2/RQ3, multi-node, mọi controller, mesh, CNI khác, hay mọi NetworkPolicy construct. Runtime hiện đo full-matrix trên relation khai báo; planner/change-aware và `run-offline` có sẵn không biến thành thực nghiệm runtime change-aware.
- Control là bằng chứng có điều kiện. Sentinel khỏe và listener khỏe ở hai thời điểm không chứng minh mọi đường mạng luôn khỏe trong khoảng giữa.
- OAM gắn hash TAM nhưng chưa gắn manifest/plan digest theo schema; raw policy snapshot vẫn được giữ ở evidence. Không tuyên bố đã xác thực nguồn gốc OAM chỉ bằng hash.
- Lỗi cleanup có unit test, chưa có fault injection cluster. Hai ca control lỗi không thay cho toàn bộ thí nghiệm hạ tầng/listener crash.

Tài liệu nguồn: [bản đọc bộ Tú](doc-huu-tu-20261014.md), [audit trước sửa](doi-chieu-huu-tu.md), [TAM](../tam-v1alpha1.md), [OAM](../oam-v1alpha1.md), [thiết kế nghiên cứu](../../research-design/research-design-details-2026-09-28.md).
