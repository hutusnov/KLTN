# Đối chiếu đề cương với dữ liệu ngày 27/12/2026

Mốc đối chiếu là Decuong_KLTN_23521696_23521782.pdf, mục 2, 3, 7, 8 và 9. Báo cáo Word [NT505-NetPolGuard.docx](../thesis/NT505-NetPolGuard.docx) ghi phạm vi quy mô ở mục 1.3, kết quả Relay ở Phụ lục F và đối chứng Qwen2.5-Coder ở Phụ lục G.

| Mục tiêu | Bằng chứng hiện có | Ranh giới kết luận |
|---|---|---|
| 1. Biểu diễn ý định và quan sát kết nối | [Kiểm tra phạm vi](../check-scope.md), [Relay](relay.md) và [kịch bản trình diễn](../demo-thesis.md) | Cần người phát triển xác nhận TAM. Việc khớp các quan hệ đã khai báo chưa xác nhận đủ quyền cho nghiệp vụ. |
| 2. Hai chiến lược, phân loại và tích hợp CI | [Tính lại kết quả](recalculate-thesis.md), [số liệu từng ứng dụng](scale-by-application.json), [thử nghiệm Train Ticket](train-ticket-pilot.md) | Tách số lần thử, thời gian lệnh và toàn phiên. S2 có thể chọn toàn bộ quan hệ như trên Relay. |
| 3. Bộ đột biến và nhãn | [Phát lại RQ1](rq1-replay.md), [nhãn đã xác nhận](rq1-reference-confirmed.json), [thay đổi bộ chọn](rq1-selector-transfer.md) | 180 cặp EC2 lặp lại 18 ca, 160 lượt sai lệch tập trung ở bốn quan hệ. Không diễn giải thành 160 lỗi độc lập hay độ chính xác chung của Kubernetes. |
| 4. Giải thích, tạo và kiểm chứng bản vá | [Bảng từng giai đoạn](rq3-stages.md), [Ledger](ledger-outcomes.md), [Relay](relay.md), [mô hình chuyên mã nguồn](coder-transfer.md) | Tách đề xuất bị loại trước triển khai, chính sách đã thử trên cụm và nhận xét về lời giải thích. Không suy ra mô hình nào tốt hơn trên mọi ứng dụng. |

## Phần cần xử lý trước khi chốt báo cáo

1. Trang 3 và mục 7 nêu ba mức 10–15, 25–35 và 50–80 Pod. TeaStore và Online Boutique đã có chuỗi nhỏ và vừa. Với 57 Pod mỗi ứng dụng, nhóm đã kiểm tra [12/12 cặp bổ sung](large-progress.md) theo [lịch rút gọn](p0-plan-29.md). Đây là một phần của [lịch 90 cặp ban đầu](s2-large-plan.md). Hai cấu hình bộ nhớ được thống kê riêng. Không dùng kết quả trên mẫu này để kết luận về khả năng phát hiện thừa quyền ở mức lớn. Train Ticket có sáu cặp trên nhóm dịch vụ ở 10, 25 và 50 Pod với một lỗi r110. Không dùng sáu cặp này để lấp các ô trống của hai ứng dụng kia.
2. Trang 8 nêu mô hình chuyên mã nguồn cục bộ, mô hình đám mây và quy tắc. Đã kiểm chứng [Gemini 3.1 Flash-Lite](gemini-verified.md) trên bốn ca tổng hợp, đối chiếu với quy tắc và Qwen2.5-Coder. Báo cáo [NT505-NetPolGuard.docx](../thesis/NT505-NetPolGuard.docx) trình bày kết quả ở Phụ lục H và I.
3. Phân biệt thiết kế hạ tầng dự kiến ở trang 4–5 với nơi đo thực tế. Giữ số liệu EC2, cụm kind của GitHub Actions và WSL2 thành các nhóm riêng. Phần kiểm chứng môi trường bổ sung ở trang 3 là tùy chọn.
4. Trang 7–8 phân biệt cổng kiểm soát CI với gợi ý bản vá. [Thử nghiệm gợi ý](gemini-review.md) đã xác nhận bốn gợi ý trên bốn tệp mới của [PR số 10](https://github.com/hutusnov/KLTN/pull/10#pullrequestreview-6520062863). Chưa thử sinh bản vá tự động từ một PR đang mở.
5. Trang 9 yêu cầu thời gian triển khai, thăm dò và toàn quy trình. [Thời gian Train Ticket](ticket-job-times.md) tách những thành phần này. Mức giảm thời gian trong bảng 57 Pod chỉ xét hai lệnh kiểm thử sau thay đổi. Không diễn giải thành mức giảm toàn bộ thời gian CI hoặc hóa đơn hạ tầng.

## Tài liệu liên quan

Đã đối chiếu [11 nguồn trong Bảng 2.1](../../literature/notes/chapter2-sources.md) với các bản PDF và [ma trận công trình](../../literature/related-work-matrix.md). Bản PDF tổng hợp có [71 lượt trích dẫn của 27 nguồn](../../literature/notes/thesis-citations-27.md) trong nội dung và phụ lục. Đã kiểm tra thêm căn cứ cho [4], [5] và [20]. Đã đối chiếu [13 nguồn kỹ thuật](../../literature/notes/technical-sources-27.md) và tách dự toán Train Ticket khỏi lần kiểm tra tài nguyên ban đầu.

## Đã kiểm tra trên Windows

Đã cài từ bản mã sạch cbdbecd5, chạy pip check, diff và plan-probes theo [hướng dẫn cài đặt](../install-cli.md). Gói NetPolGuard-Demo-25.zip ở 890fef26 chạy ngoại tuyến với CPython 3.12 x64. Bốn chế độ blocked, open, both và plans trả mã 0. Đây là phát lại dữ liệu đã ghi. Bản Word đối chiếu ngày 27/12 gồm 82 trang. Sáu ca EKS ở chương 5 khớp [bảng quan sát và khôi phục](../eks/runs/e1-20261214144050.md), gồm hai ca thiếu quyền, hai ca thừa quyền và hai ca đối chứng.


### Kiểm thử cục bộ ngày 27/12

Trên mã nguồn c25cd9d5, lần chạy đầu báo ba lỗi gọi Git trong các kho tạm. Hai nhóm liên quan chạy lại đạt 6/6. Sau khi tách cấu hình Git của tiến trình kiểm thử, 1.004/1.004 kiểm thử đạt trong 407,733 giây. Đây là kết quả trên Windows với Python 3.12, không tính là lượt đo trên Kubernetes hoặc kết quả GitHub Actions. Lệnh tái lập tại thư mục gốc dùng Python đã cài phụ thuộc.

~~~python
import os
import subprocess
import sys

env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           PYTHONPATH=os.pathsep.join(["src", ".", "tests"]))
subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
               env=env, check=True)
~~~

Phụ lục J, Bảng J.1 (trang in 72) dùng [21 bản ghi nền](baseline-inventory.md). Phụ lục B dùng gói NetPolGuard-Demo-27.zip và lệnh [trình diễn ngoại tuyến](../demo-thesis.md).

Phụ lục G (trang in 69) tách [tám lượt sinh trên CPU](cpu-diff-check.md) khỏi bốn đề xuất gốc của Qwen2.5-Coder. Phần thay đổi Git được dựng lại từ hai chính sách đã lưu. Chưa đánh giá việc lấy thay đổi từ một PR đang mở trong lần chạy này.
