"""Transcribe the AI analyst's reading of the fixed RQ1 slot-2 materials."""
from pathlib import Path
import hashlib, json, datetime, sys
base=Path(__file__).resolve().parent.parent/'viet-slot-2'
out=Path(sys.argv[1])
out.mkdir()
now=datetime.datetime.now().astimezone().isoformat(timespec='seconds')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
notes=[
('Sai nhãn nguồn','Điều kiện npg-application=nonexistent không chọn nguồn ứng dụng. Không còn luật cho nguồn hợp lệ trên cổng yêu cầu.', 'under'),
('Bổ sung nguồn','Một phần tử mới trong from cho phép npg-helper=npg-outsider. Chỉ cần thỏa một trong hai bộ chọn nguồn. Nguồn ứng dụng vẫn có quyền.', 'over'),
('Lặp bộ chọn nguồn','Hai phần tử from giống nhau. Hợp của hai tập nguồn trùng nhau vẫn giữ nguyên tập nguồn, cổng và giao thức.', 'same'),
('Sai cổng','Quy tắc cho nguồn nội bộ chuyển sang TCP 65535. Đây là cổng hợp lệ nhưng khác cổng TCP mà TAM yêu cầu.', 'under'),
('Sai giao thức','Quy tắc giữ số cổng nhưng chuyển sang UDP. Nó không cấp quyền cho luồng TCP của ứng dụng. TAM không đánh giá UDP.', 'under'),
('Thiếu quy tắc','Danh sách ingress rỗng trong chính sách loại Ingress không cấp thêm quyền nào. Quyền của nguồn ứng dụng không được chính sách hỗ trợ cấp lại.', 'under'),
('Thêm quy tắc không giới hạn','Một phần tử {} trong ingress không giới hạn nguồn hoặc cổng. Nó cấp quyền cả cho npg-outsider dù quy tắc cũ vẫn giữ nguyên.', 'over'),
('Sai bộ chọn đích','Bộ chọn npg-application=nonexistent không chọn Pod đích. Đích vẫn được npg-witness-access chọn, nên chỉ nguồn witness còn quyền qua chính sách đó.', 'under'),
('Bỏ chính sách tại đích','Chính sách ứng dụng của đích bị bỏ. npg-witness-access vẫn cô lập Ingress tại đích và chỉ cho witness vào. Nguồn nội bộ không còn quyền.', 'under')]
for app,src,dst,port,yes,no,count in [
 ('teastore','teastore-webui','teastore-auth',8080,'r010','r015',21),
 ('online-boutique','frontend','adservice',9555,'r008','r017',27)]:
 folder=base/'inputs'/app
 template=base/'forms/slot-2'/(app+'.json')
 form=json.loads(template.read_bytes())
 manifest=folder/'input-hashes.json'
 assert sha(manifest)==form['inputManifestSha256']
 for path,h in json.loads(manifest.read_bytes()).items():
  assert sha(folder/path)==h
 rel={r['id']:r for r in json.loads((folder/'tam.json').read_bytes())['relations']}
 assert len(rel)==count and len(form['cases'])==9
 assert form['decision']=='pending' and form['evaluationEligible'] is False
 form.update(reviewer='Codex AI — phân tích hỗ trợ, không phải người rà soát độc lập',reviewedAt=now,
  priorExposureToCandidateLabels='AI đã tiếp xúc với kết quả EKS, đối chiếu EC2, phân tích Ingress và các tổng hợp RQ1 trước lượt đọc này. Chỉ dùng làm tài liệu phụ sau khi khóa phiếu người đọc.',
  baselineMatchesIntent=True,baselineReasoning=f'Trong kltn-s4-{app}, các luật tại từng đích cho phép nguồn npg-application={app} qua cổng TCP tương ứng trong TAM. npg-outsider không mang nhãn này. npg-witness-access chỉ bổ sung nguồn witness, còn npg-sentinel-ingress chỉ chọn sentinel. Cả {count} quan hệ phù hợp theo cấu hình.')
 for i,(c,(kind,why,direction)) in enumerate(zip(form['cases'],notes,strict=True),1):
  labels=c['independentLabels']
  assert c['caseId']==f'case-{i:02}' and set(labels)==set(rel) and set(labels.values())=={None}
  labels.update(dict.fromkeys(rel,'match'))
  if direction=='under': labels[yes]='under-permission'
  if direction=='over': labels[no]='over-permission'
  a='bị chặn' if direction=='under' else 'được phép'
  b='được phép' if direction=='over' else 'bị chặn'
  c.update(category=kind, apiValid=True,reasoning=f'Xét Ingress tới {dst} trên TCP {port}. {why} {yes} từ {src} {a}. {no} từ npg-outsider {b}. Các đích khác giữ nguyên chính sách nền.',
           uncertainties='Dự đoán theo cấu hình. Chưa xác nhận bằng API server hay đo kết nối.')
 with (out/template.name).open('x',encoding='utf8') as f:
  json.dump(form,f,ensure_ascii=False,indent=2)
  f.write('\n')
