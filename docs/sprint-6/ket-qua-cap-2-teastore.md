# Kết quả cặp đo số 2 TeaStore

## Phạm vi và bằng chứng

Lượt [47183358379](https://github.com/hutusnov/KLTN/actions/runs/47183358379) dùng commit `d63dbf4366c596c1c90dd121b29a1cade72325f0`, chạy full-matrix rồi change-aware trên mutation `peer-mismatch`. Dữ liệu lưu tại `results/teastore-pair-2-47183358379/`; workflow, xuất bằng chứng và thu hồi đều success. Gói `lab/evidence.tar.gz` được kiểm tra lại SHA-256 và kích thước theo `lab/export-verified.json`.

## Kết quả đã đối chiếu

Bộ tổng hợp đã kiểm tra hash, nguồn mã, các cửa sổ baseline và so sánh lại TAM/OAM. Kết quả `paired-summary.json` là `diagnostic-summary`, chưa đủ điều kiện đánh giá chính thức.

| Đại lượng tại cửa sổ mutant | Full-matrix | Change-aware |
|---|---:|---:|
| Probe chính | 21 | 21 |
| Lần thử kết nối chính | 21 | 21 |
| Thời gian (giây) | 98,822229 | 97,870342 |

Mức giảm probe bằng 0%; mức giảm thời gian quan sát là 0,963232%. Không diễn giải chênh lệch một cặp thành ưu thế có ý nghĩa thống kê. Không suy mức tiêu thụ CPU/RAM hoặc chi phí tiền từ thời gian này.

## Ghép dữ liệu và giới hạn

Định nghĩa thí nghiệm cùng hash `7fba0473f26ff84b655d06ae757f879241bd7b055ce434cfea02938df3d0668f` với cặp 1. Bộ ghép đã tạo bản sao tại `results/teastore-pairs-1-2-merged-20261204-01/`, giữ nguyên raw nguồn và biên nhận từng lượt. Cùng hash đầu vào không tự chứng minh tính tương đương môi trường; `environmentEquivalenceVerified=false`. Các cặp 3–6 chưa có dữ liệu. Cặp làm nóng theo định nghĩa cũ không được ghép vào nhóm này.

Tái kiểm tra cặp 2:

```powershell
$env:PYTHONPATH = 'src'
python scripts/summarize_paired_experiment.py --input results/teastore-pair-2-47183358379/lab/evidence/runtime/teastore-pair --output results/teastore-pair-2-summary-NEW.json
```

## Thu hồi

`cleanup/cleanup.json` ghi `exported=true`, máy `i-0bb135bd001ae1e41` terminated và EBS `vol-0b18c2b85cb69727b`. Mã cleanup của lượt chạy chỉ trả thành công sau khi kiểm tra volume không còn. Quyền triển khai tạm của nhánh đã được gỡ sau tải bằng chứng. Phiên AWS local hết hạn khi hậu kiểm; kết luận thu hồi dựa trên biên nhận và bước cleanup, không phải một truy vấn EC2 local mới.
