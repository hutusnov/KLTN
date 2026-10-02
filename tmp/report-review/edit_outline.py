from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from copy import deepcopy
import re
from lxml import etree as E

base=Path('tmp/report-review')
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns={'w':W}
def tag(s): return '{'+W+'}'+s
with ZipFile(base/'before-edit.docx') as z: parts={n:z.read(n) for n in z.namelist()}
r=E.fromstring(parts['word/document.xml']); body=r.find('w:body',ns); ps=body.findall('w:p',ns)
def paragraph(text,style='Normal',page=False):
 p=E.Element(tag('p')); pr=E.SubElement(p,tag('pPr')); E.SubElement(pr,tag('pStyle')).set(tag('val'),style)
 if page:E.SubElement(pr,tag('pageBreakBefore'))
 run=E.SubElement(p,tag('r')); E.SubElement(run,tag('t')).text=text
 return p
def replace_text(p,text):
 for child in list(p):
  if child.tag!=tag('pPr'):p.remove(child)
 E.SubElement(E.SubElement(p,tag('r')),tag('t')).text=text
replace_text(ps[75],'TÓM TẮT KHÓA LUẬN')
for p in ps[76:89]:body.remove(p)
abstract='NetPolGuard hướng đến kiểm thử hồi quy chính sách mạng Kubernetes bằng cách đối chiếu ý định kết nối do nhà phát triển khai báo trong TAM với kết quả quan sát OAM. Phương pháp dự kiến sử dụng Pod thăm dò chuyên dụng, phân loại sai lệch thừa quyền và thiếu quyền, đồng thời so sánh thăm dò toàn ma trận với thăm dò nhận biết thay đổi. Cơ chế hỗ trợ khắc phục đề xuất bản vá để kiểm chứng trong môi trường cô lập trước khi con người xem xét áp dụng.'
ps[89].addprevious(paragraph(abstract))
ps[89].addprevious(paragraph('Đến thời điểm báo cáo tiến độ, phần kiểm tra TAM/OAM và so sánh offline đã được hiện thực; 35 kiểm thử tự động đạt. Các ví dụ hiện có sử dụng dữ liệu tổng hợp. Kết quả thăm dò trên Kubernetes, đánh giá bằng bộ chuẩn đột biến và chất lượng bản vá sẽ được bổ sung sau thực nghiệm.'))
# Preserve existing section boundary after chapter 2, while replacing outline content.
section=deepcopy(ps[109]);
for child in list(section):
 if child.tag!=tag('pPr'):section.remove(child)
for p in ps[90:123]:body.remove(p)
anchor=ps[123]
md=Path('docs/dan-y-bao-cao-va-demo.md').read_text(encoding='utf-8')
chapters=re.findall(r'### Chương (\d+) (.*?)\n(.*?)(?=\n### |\n## 4\.)',md,re.S)
for num,title,content in chapters:
 anchor.addprevious(paragraph(title.upper(),'Heading1',page=num!='1'))
 for heading,desc in re.findall(r'^- \*\*(.*?)\*\*:? (.*)$',content,re.M):
  heading=re.sub(r'^\d+\.\d+\s+','',heading).rstrip(':')
  anchor.addprevious(paragraph(heading,'Heading2'))
  short={
   'Thiết kế phép đo runtime':'Pod chuyên dụng, danh tính nguồn, endpoint/node, readiness và kiểm soát nhiễu; timeout/retry.',
   'Chuẩn hóa và phân loại sai lệch':'Quy tắc allow/deny, match/over/under, inconclusive/untested và mã thoát.',
   'Hai chiến lược thăm dò':'Full-matrix và change-aware; đồ thị phụ thuộc, lập kế hoạch, fallback và nguy cơ bỏ sót.',
   'Thiết kế tích hợp CI/CD':'Phạm vi PR, cụm tạm, báo cáo, pass/fail và thu hồi tài nguyên.',
   'Môi trường và ứng dụng':'NC Cloud, phiên bản, tài nguyên; ba ứng dụng và quy mô. Phân biệt cấu hình dự kiến với đã triển khai.',
   'TAM nền và bộ chuẩn đột biến':'Chấp nhận baseline, nguồn mutation, ground truth độc lập và đối chứng không thay đổi.',
   'Quy trình đo và chỉ số':'Lặp đo, kiểm soát nhiễu, lưu raw; precision/recall/F1/FPR, chi phí và chất lượng bản vá.'
  }.get(heading,desc)
  anchor.addprevious(paragraph('Nội dung dự kiến: '+short))
 if num=='2':anchor.addprevious(section)
# Remove empty/sample gratitude and apply existing body style to its prose.
body.remove(ps[42])
pr=ps[43].find('w:pPr',ns)
if pr is not None:
 s=pr.find('w:pStyle',ns)
 if s is not None:s.set(tag('val'),'Normal')
# Keep TOC field; Word will regenerate its cache. Use only three outline levels.
for t in r.findall('.//w:instrText',ns):
 if 'TOC' in (t.text or ''):t.text=t.text.replace('"1-4"','"1-3"')
for t in r.findall('.//w:t',ns):
 if 'No table of figures entries found.' in (t.text or ''):t.text=''
# Empty figure/table catalogues remain as template slots, without an error field.
for idx in [63,66]:replace_text(ps[idx],'')
pr=ps[123].find('w:pPr',ns)
if pr is None:pr=E.SubElement(ps[123],tag('pPr'))
E.SubElement(pr,tag('pageBreakBefore'))
# The original appendix heading remains; add useful draft appendix subjects.
for text in reversed(['Phụ lục A Hợp đồng TAM và OAM','Phụ lục B Hướng dẫn cài đặt và trình diễn','Phụ lục C Cấu hình tái lập và danh mục đột biến','Phụ lục D Kết quả thực nghiệm chi tiết']):
 ps[133].addnext(paragraph(text))
parts['word/document.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
settings=E.fromstring(parts['word/settings.xml']); u=settings.find('w:updateFields',ns)
if u is None:u=E.SubElement(settings,tag('updateFields'))
u.set(tag('val'),'true');parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(base/'edited.docx','w',ZIP_DEFLATED) as z:
 for n,data in parts.items():z.writestr(n,data)
print('Chapters:',len(chapters),'Styles and numbering preserved byte-for-byte')
