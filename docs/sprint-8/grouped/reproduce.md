# Tái lập thí nghiệm ghép cặp

Dùng Python 3.12 và phụ thuộc của kho mã. Từ gốc kho, tải artifact tương ứng hai lượt ở [báo cáo](README.md), giải nén riêng sao cho có tea/trial và catalog/trial. Hai gói lưu tại máy thực nghiệm có SHA-256 lần lượt là `d0b25149ab12e659818a14cd086feb77d2f946ca8d95c7390ea5b7c2dc63a67a` và `85889370de90c3af6e527c81df027609fa5d2c9eb2a9ca30ae5763cf93a61362`. Quyền tải và thời hạn lưu do GitHub Actions quản lý. Nếu thiếu bản gốc, chỉ chạy kiểm tra tệp đã lưu. Không dựng OAM giả.

~~~powershell
$env:PYTHONPATH = 'src;.'
$d = 'docs/sprint-8/grouped'
python "$d/test_paired.py"
python -m scripts.rq3_group_inputs tea/trial catalog/trial group-new --group-missing
python "$d/paired.py" score group-new "$d/trial" --out score-new.json
python -c "import json, pathlib as p, sys; sys.exit(json.loads(p.Path('score-new.json').read_bytes()) != json.loads(p.Path('docs/sprint-8/grouped/scores.json').read_bytes()))"
~~~

Mỗi lệnh phải trả về 0. Sáu kiểm thử kiểm tra toàn vẹn byte, YAML, cấu hình, chống ghi đè, phép gộp nguồn và trường hợp thiếu phạm vi. Chấm lại yêu cầu các mã băm đầu vào khớp [bảng kê](../../experiments/rq3-paired-v1.json). Hàm expand chỉ xét quy tắc Ingress có nhãn tường minh và cổng TCP số. Ngoài miền này trả về chưa xác định. Đối chiếu cặp nguồn và cổng là phân tích bổ sung sau khi quan sát cấu trúc đầu ra.

Muốn sinh lại, dùng máy chủ Ollama 0.40.16 cục bộ tại 127.0.0.1 cổng 11589 và đúng mã băm [mô hình](trial/plan.json). Mỗi lần dùng tên thư mục và tệp chưa tồn tại. Dừng nếu bất kỳ lệnh nào lỗi.

~~~powershell
python "$d/paired.py" freeze group-new trial-new
python "$d/paired.py" run group-new trial-new
python "$d/paired.py" score group-new trial-new --out scores-new.json
~~~

Giữ kết quả đầu tiên kể cả bị loại. Nếu thiếu phản hồi hoặc bằng chứng, ghi nhận bước dừng và không tính đạt. Mã băm của lượt sinh mới có thể khác do thời điểm và phần cứng. Không dùng lệnh trên để triển khai chính sách.
