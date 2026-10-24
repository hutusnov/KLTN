"""Create editable draw.io, SVG and print-resolution PNG for thesis Figure 2.1."""
from pathlib import Path
import argparse
import math
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tmp/figure-tools'))
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', default='docs/figures/hinh-2-1')
args = parser.parse_args()
out = ROOT / args.output
out.mkdir(parents=True, exist_ok=False)
W, H, SCALE = 1200, 800, 3
INK, BLUE, GRAY = '#182D40', '#195B91', '#586574'
items = []

def box(x, y, w, h, fill='white', stroke=INK, dash=False):
    items.append(dict(kind='box', x=x, y=y, w=w, h=h, fill=fill, color=stroke, dash=dash))

def text(x, y, value, size=21, color=INK, bold=False, anchor='middle'):
    items.append(dict(kind='text', x=x, y=y, value=value, size=size, color=color, bold=bold, anchor=anchor))

def arrow(points, dash=False, color=BLUE, head=True):
    items.append(dict(kind='arrow', points=points, dash=dash, color=color, head=head))

# Two line conventions are sufficient; metadata is never in the packet path.
box(20, 20, 1160, 670, '#FFFFFF', '#ADB8C3')
text(45, 49, 'Namespace: demo — ví dụ minh họa', 22, bold=True, anchor='start')
text(55, 125, 'Quan hệ logic', 22, bold=True, anchor='start')
text(55, 158, 'frontend → api', 24, anchor='start')
text(55, 199, 'IP và tên Pod chỉ để minh họa.', 18, GRAY, anchor='start')

box(400, 95, 300, 145, '#F3F5F7', GRAY)
text(550, 125, 'EndpointSlice của api', 23, bold=True)
text(550, 160, '10.244.0.21:8080', 21)
text(550, 190, '10.244.0.22:8080', 21)
text(550, 220, 'Thông tin điểm cuối sẵn sàng', 18, GRAY)

box(810, 270, 350, 340, '#F7FAFC', GRAY)
text(985, 297, 'Thành phần đích: api (2 bản sao)', 20, bold=True)
for y, name, ip in [(315, 'api-1', '10.244.0.21'), (475, 'api-2', '10.244.0.22')]:
    box(840, y, 290, 100, '#FFFFFF', BLUE)
    text(985, y+26, f'Pod {name}  •  app=api', 21, bold=True)
    text(985, y+57, f'{ip}:8080', 22)
    text(985, y+84, 'Sẵn sàng phục vụ', 18, GRAY)

box(55, 370, 245, 130, '#EDF4FA', BLUE)
text(177.5, 400, 'Thành phần nguồn', 21, bold=True)
text(177.5, 431, 'Pod frontend-1', 22)
text(177.5, 462, 'app=frontend', 20)
text(177.5, 488, '10.244.0.10', 18, GRAY)

box(400, 370, 260, 130, '#EDF4FA', BLUE)
text(530, 400, 'Service api', 23, bold=True)
text(530, 431, 'ClusterIP 10.96.0.50:80', 20)
text(530, 461, 'port: 80 → targetPort: 8080', 18)
text(530, 488, 'selector: app=api', 19)

# Traffic: one eligible backend per connection, not broadcasting to both Pods.
arrow([(300, 435), (400, 435)])
text(350, 417, 'TCP :80', 18, BLUE)
arrow([(660, 435), (750, 435), (750, 365), (840, 365)])
arrow([(660, 435), (750, 435), (750, 525), (840, 525)])
text(750, 327, 'TCP :8080', 18, BLUE)
text(742, 563, 'Chọn một Pod', 17, BLUE)
text(742, 585, 'cho mỗi kết nối', 17, BLUE)

# Configuration/reference arrows, explicitly distinct from traffic.
arrow([(530, 370), (530, 240)], True, GRAY)
text(505, 291, 'Liên kết với Service', 18, GRAY, anchor='end')
text(505, 316, '(nhãn service-name=api)', 17, GRAY, anchor='end')
arrow([(700, 165), (985, 165), (985, 270)], True, GRAY)
text(840, 146, 'Tham chiếu điểm cuối', 19, GRAY)
arrow([(530, 500), (530, 650), (985, 650), (985, 610)], True, GRAY)
text(744, 640, 'Bộ chọn xác định tập Pod: app=api', 19, GRAY)

arrow([(45, 723), (125, 723)], False, BLUE)
text(140, 730, 'Lưu lượng (đường đi trừu tượng)', 19, anchor='start')
arrow([(640, 723), (720, 723)], True, GRAY)
text(735, 730, 'Quan hệ chọn / tham chiếu', 19, anchor='start')
text(600, 772, 'EndpointSlice lưu thông tin; gói tin không đi xuyên qua EndpointSlice.', 21, bold=True)

# SVG with selectable Unicode text.
svg = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(W), height=str(H), viewBox=f'0 0 {W} {H}')
ET.SubElement(svg, 'title').text = 'Mối liên hệ giữa thành phần ứng dụng, Service và Pod đích'
ET.SubElement(svg, 'desc').text = 'Nét liền chỉ lưu lượng tới một Pod; nét đứt chỉ quan hệ chọn và tham chiếu EndpointSlice.'
ET.SubElement(svg, 'rect', width=str(W), height=str(H), fill='white')
image = Image.new('RGB', (W*SCALE, H*SCALE), 'white')
draw = ImageDraw.Draw(image)
mxfile = ET.Element('mxfile', host='app.diagrams.net')
diagram = ET.SubElement(mxfile, 'diagram', id='figure-2-1', name='Hình 2.1')
model = ET.SubElement(diagram, 'mxGraphModel', page='1', pageWidth=str(W), pageHeight=str(H), grid='1', gridSize='10')
cells = ET.SubElement(model, 'root')
ET.SubElement(cells, 'mxCell', id='0')
ET.SubElement(cells, 'mxCell', id='1', parent='0')

for n, item in enumerate(items, 2):
    c = item['color']; kind = item['kind']
    if kind == 'box':
        x,y,w,h = [item[k] for k in ('x','y','w','h')]
        attrs = dict(x=str(x), y=str(y), width=str(w), height=str(h), fill=item['fill'], stroke=c, **{'stroke-width':'1.5'})
        ET.SubElement(svg, 'rect', attrs)
        draw.rectangle((x*SCALE,y*SCALE,(x+w)*SCALE,(y+h)*SCALE),fill=item['fill'],outline=c,width=4)
        cell = ET.SubElement(cells, 'mxCell', id=str(n), parent='1', vertex='1', style=f'rounded=0;whiteSpace=wrap;html=0;fillColor={item["fill"]};strokeColor={c};strokeWidth=1.5;')
        ET.SubElement(cell,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h), **{'as':'geometry'})
    elif kind == 'text':
        x,y,size = item['x'],item['y'],item['size']
        attrs = dict(x=str(x),y=str(y),fill=c, **{'font-family':'Arial, sans-serif','font-size':str(size),'text-anchor':item['anchor'],'font-weight':'bold' if item['bold'] else 'normal'})
        ET.SubElement(svg,'text',attrs).text=item['value']
        font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if item['bold'] else 'C:/Windows/Fonts/arial.ttf',size*SCALE)
        anchor={'start':'ls','middle':'ms','end':'rs'}[item['anchor']]
        draw.text((x*SCALE,y*SCALE),item['value'],font=font,fill=c,anchor=anchor)
        width=draw.textlength(item['value'],font=font)/SCALE+12
        tx=x if item['anchor']=='start' else x-width if item['anchor']=='end' else x-width/2
        align={'start':'left','middle':'center','end':'right'}[item['anchor']]
        cell=ET.SubElement(cells,'mxCell',id=str(n),parent='1',vertex='1',value=item['value'],style=f'text;html=0;whiteSpace=wrap;overflow=visible;align={align};verticalAlign=middle;fontFamily=Arial;fontSize={size};fontColor={c};fontStyle={1 if item["bold"] else 0};')
        ET.SubElement(cell,'mxGeometry',x=str(tx),y=str(y-size),width=str(width),height=str(size+7),**{'as':'geometry'})
    else:
        points=item['points'];dash=item['dash']
        attrs=dict(points=' '.join(f'{x},{y}' for x,y in points),fill='none',stroke=c,**{'stroke-width':'2.4'})
        if dash:attrs['stroke-dasharray']='8 6'
        ET.SubElement(svg,'polyline',attrs)
        for (x1,y1),(x2,y2) in zip(points,points[1:]):
            length=math.hypot(x2-x1,y2-y1)
            for start in range(0,math.ceil(length),14 if dash else math.ceil(length)):
                stop=min(length,start+8 if dash else length)
                draw.line(((x1+(x2-x1)*start/length)*SCALE,(y1+(y2-y1)*start/length)*SCALE,(x1+(x2-x1)*stop/length)*SCALE,(y1+(y2-y1)*stop/length)*SCALE),fill=c,width=7)
        x,y=points[-1];px,py=points[-2];angle=math.atan2(y-py,x-px)
        triangle=[(x,y),(x-11*math.cos(angle)+5*math.sin(angle),y-11*math.sin(angle)-5*math.cos(angle)),(x-11*math.cos(angle)-5*math.sin(angle),y-11*math.sin(angle)+5*math.cos(angle))]
        ET.SubElement(svg,'polygon',points=' '.join(f'{a},{b}' for a,b in triangle),fill=c)
        draw.polygon([(a*SCALE,b*SCALE) for a,b in triangle],fill=c)
        cell=ET.SubElement(cells,'mxCell',id=str(n),parent='1',edge='1',style=f'edgeStyle=none;rounded=0;html=0;endArrow=block;endFill=1;strokeWidth=2.4;strokeColor={c};dashed={int(dash)};')
        geo=ET.SubElement(cell,'mxGeometry',relative='1',**{'as':'geometry'})
        ET.SubElement(geo,'mxPoint',x=str(points[0][0]),y=str(points[0][1]),**{'as':'sourcePoint'})
        ET.SubElement(geo,'mxPoint',x=str(x),y=str(y),**{'as':'targetPoint'})
        if len(points)>2:
            arr=ET.SubElement(geo,'Array',**{'as':'points'})
            for a,b in points[1:-1]:ET.SubElement(arr,'mxPoint',x=str(a),y=str(b))

ET.ElementTree(svg).write(out/'hinh-2-1.svg',encoding='utf-8',xml_declaration=True)
ET.ElementTree(mxfile).write(out/'hinh-2-1.drawio',encoding='utf-8',xml_declaration=True)
image.save(out/'hinh-2-1.png',dpi=(300,300))
print(out)
