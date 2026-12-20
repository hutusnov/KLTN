"""Render per-pair medians in an editable SVG."""
import json
from pathlib import Path
import sys

data=json.loads(Path(sys.argv[1]).read_bytes())["timing"]
out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 870 438" font-family="Arial, sans-serif" font-size="15">',
     '<rect width="870" height="438" fill="white"/>',
     '<text x="20" y="30" font-size="20">Trung vị mức giảm so với toàn ma trận (%)</text>']
for x,c,t in [(238,"#125585","Lần thử chính"),(455,"#a94612","Thời gian toàn nhánh")]:
    out.append(f'<rect x="{x}" y="49" width="17" height="12" fill="{c}"/><text x="{x+24}" y="60">{t}</text>')
for i,(strategy,size) in enumerate([("S1","small"),("S1","medium"),("S2","small")]):
    for j,app in enumerate(["teastore","online-boutique"]):
        row=data[f"{strategy}/{size}/{app}"]
        y=88+56*(2*i+j)
        label=strategy+(" nhỏ" if size=="small" else " vừa")+(" · TeaStore" if j==0 else " · Online Boutique")
        out.append(f'<text x="20" y="{y+16}">{label}</text>')
        for k,(field,color) in enumerate([("medianAttemptReduction","#125585"),("medianTimeReduction","#a94612")]):
            value=row[field]
            w=5.4*value
            num=f"{value:.2f}".replace(".",",")
            out.append(f'<rect x="235" y="{y+19*k}" width="{w}" height="13" fill="{color}"/><text x="{243+w}" y="{y+12+19*k}">{num}</text>')
out.append('<text x="20" y="428">45 cặp mỗi dòng. S1 và S2 sử dụng các đợt đo riêng.</text></svg>')
with Path(sys.argv[2]).open("x",encoding="utf8",newline="\n") as f:
    f.write("\n".join(out)+"\n")
