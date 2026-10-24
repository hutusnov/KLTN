"""Render the Vietnamese NetPolGuard explainer to a readable Word document."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tmp/document-tools'))
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT

parser = argparse.ArgumentParser()
parser.add_argument('--source', default='docs/hieu-de-tai-netpolguard.md')
parser.add_argument('--output', default='docs/NetPolGuard_HieuDeTai_TuDauDenCuoi.docx')
args = parser.parse_args()
output = ROOT/args.output
if output.exists():
    raise SystemExit('Choose a new output path; refusing to overwrite an existing document.')
doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21), Cm(29.7)
section.top_margin, section.bottom_margin = Cm(2.0), Cm(1.8)
section.left_margin, section.right_margin = Cm(2.1), Cm(2.1)
section.header_distance, section.footer_distance = Cm(0.8), Cm(0.8)
normal = doc.styles['Normal']
normal.font.name, normal.font.size = 'Calibri', Pt(11)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
for name, size in [('Title',28), ('Heading 1',17), ('Heading 2',13)]:
    style = doc.styles[name]
    style.font.name, style.font.size = 'Calibri', Pt(size)
    style.font.color.rgb = RGBColor.from_string('12465B')
    style.paragraph_format.space_before = Pt(15)
    style.paragraph_format.space_after = Pt(7)
    style.paragraph_format.keep_with_next = True
doc.styles['Title'].paragraph_format.space_before = Pt(35)
for style in doc.styles:
    if style.type == 1:
        pr = style.element.get_or_add_rPr()
        lang = OxmlElement('w:lang'); lang.set(qn('w:val'),'vi-VN'); pr.append(lang)

header = section.header.paragraphs[0]
header.text = 'NETPOLGUARD   /   TÀI LIỆU HIỂU ĐỀ TÀI'
header.runs[0].font.size = Pt(9)
header.runs[0].font.color.rgb = RGBColor.from_string('647681')
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('15/10/2026  •  Trang ').font.size = Pt(9)
field = OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)


def inline(p, text):
    for part in re.split(r'(\[[^\]]+\]\([^)]+\)|`[^`]+`|\*\*[^*]+\*\*)', text):
        link = re.fullmatch(r'\[([^\]]+)\]\(([^)]+)\)', part)
        if link:
            h = OxmlElement('w:hyperlink')
            h.set(qn('r:id'), p.part.relate_to(link[2],RT.HYPERLINK,is_external=True))
            run = OxmlElement('w:r');pr=OxmlElement('w:rPr')
            color=OxmlElement('w:color');color.set(qn('w:val'),'156082');pr.append(color)
            run.append(pr);t=OxmlElement('w:t');t.text=link[1];run.append(t);h.append(run);p._p.append(h)
        else:
            bold=part.startswith('**') and part.endswith('**')
            code=part.startswith('`') and part.endswith('`')
            value=part[2:-2] if bold else part[1:-1] if code else part
            # Allow Word to wrap long repository paths without changing visible text.
            value=re.sub(r'(?<=/)(?=[A-Za-z0-9_.-])','\u200b',value)
            r=p.add_run(value);r.bold=bold
            if code:r.font.name='Consolas';r.font.size=Pt(10)


def table(lines):
    rows=[]
    for line in lines:
        cells=[x.strip() for x in line.strip().strip('|').split('|')]
        if all(re.fullmatch(r':?-+:?',c) for c in cells):continue
        rows.append(cells)
    t=doc.add_table(rows=0,cols=len(rows[0]));t.style='Light Shading Accent 1'
    t.autofit=False
    widths={2:[5.4,11.4],3:[4.1,6.3,6.4],4:[3.5,4.5,4.5,4.3]}[len(rows[0])]
    for col,width in zip(t.columns,widths):col.width=Cm(width)
    for i,values in enumerate(rows):
        row=t.add_row();pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if i==0:pr.append(OxmlElement('w:tblHeader'))
        for cell,text,width in zip(row.cells,values,widths):
            cell.width=Cm(width)
            p=cell.paragraphs[0];p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
            p.paragraph_format.line_spacing=1.05
            if i==0:p.paragraph_format.keep_with_next=True
            inline(p,text)
            for r in p.runs:r.font.size=Pt(9.5);r.bold=i==0
    doc.add_paragraph().paragraph_format.space_after=Pt(1)


lines=(ROOT/args.source).read_text(encoding='utf-8').splitlines()
i=0;in_code=False
while i<len(lines):
    line=lines[i]
    if line.startswith('```'):
        in_code=not in_code;i+=1;continue
    if in_code:
        p=doc.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.keep_with_next=True
        r=p.add_run(line);r.font.name='Consolas';r.font.size=Pt(10)
    elif line.startswith('|'):
        block=[]
        while i<len(lines) and lines[i].startswith('|'):block.append(lines[i]);i+=1
        table(block);continue
    elif line.startswith('# '):doc.add_paragraph(line[2:].replace('NETPOLGUARD TỪ','NETPOLGUARD\nTỪ'),style='Title')
    elif line.startswith('## '):
        if line.startswith('## 1. '):doc.add_page_break()
        doc.add_heading(line[3:],level=1)
    elif line.startswith('### '):doc.add_heading(line[4:],level=2)
    elif line.strip():
        p=doc.add_paragraph();inline(p,line)
    i+=1
doc.core_properties.title='Hiểu đề tài NetPolGuard từ đầu đến cuối'
doc.core_properties.subject='Giải thích bài toán, phương pháp, bằng chứng và lộ trình khóa luận'
doc.core_properties.author='Nhóm thực hiện NetPolGuard'
doc.core_properties.keywords='KLTN, Kubernetes, NetworkPolicy, TAM, OAM, mutation, nghiên cứu'
doc.save(output)
print(f'Created {output.name}; {len(doc.paragraphs)} paragraphs; {len(doc.tables)} tables.')
