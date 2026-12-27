"""Read-only, offline view of a saved verdict."""
from collections import Counter
from html import escape
import json


def e(value):
    return escape(str(value))


def render(path):
    report = json.loads(path.read_text(encoding='utf-8-sig'))
    relations = report.get('relations', [])
    counts = Counter(row['classification'] for row in relations)
    status = report['status']
    code = report.get('orchestration', report)['exitCode']
    if code != report['exitCode']:
        status = 'Orchestration incomplete / connectivity: ' + status
    print(status, 'exit', code, dict(counts))
    cards = ''.join(f'<article>{e(k)}<strong>{v}</strong></article>' for k, v in counts.items())
    options = ''.join(f'<option>{e(k)}</option>' for k in counts)
    chart = []
    rows = []
    for row in relations:
        kind = row['classification']
        values = {str(p.get('observed', '?')) for p in row.get('probes', [])}
        label = f"{row.get('protocol', '?')} / {row.get('port', '?')}"
        color = {'match': '#006b55', 'over-permission': '#b33b25',
                 'under-permission': '#985511'}.get(kind, '#657585')
        chart.append(f"""<g transform="translate(0 {len(chart)*42+23})" data-kind="{e(kind)}">
        <text x="235" text-anchor="end">{e(row.get('source','?'))}</text>
        <path d="M250 3H505l-7 -6m7 6l-7 6" fill="none" stroke="{color}" stroke-width="2"/>
        <text x="378" text-anchor="middle" y="-4">{e(label)}</text>
        <text x="520">{e(row.get('destination','?'))}</text>
        <text x="820" fill="{color}">{e(kind)}</text></g>""")
        rows.append(f"""<tr data-kind="{e(kind)}"><td>{e(row.get('relationId',''))}</td>
        <td><b>{e(row.get('source','?'))}</b> <span>── {e(label)} →</span>
        <b>{e(row.get('destination','?'))}</b></td><td>{e(row.get('expected','?'))}</td>
        <td>{e(', '.join(sorted(values)) or '—')}</td><td>{e(kind)}</td></tr>""")
    page = """<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NetPolGuard · Kết quả</title><style>
body{font:16px/1.55 system-ui;background:#f4f7fb;color:#132d42;margin:5vw}
main{max-width:1140px;margin:auto}header{background:#102e42;color:white;padding:26px;border-radius:16px}
h1{margin:6px 0}section{display:flex;flex-wrap:wrap;gap:14px;margin:22px 0}
article,table,input,select{background:white;border-radius:10px;border:1px solid #dae3ec}
article{padding:16px;flex:1}strong{display:block;font-size:28px}
table{width:100%;border-spacing:0;text-align:left}td,th,input,select{padding:14px}
td{border-top:1px solid #dee6eb}tr[data-kind] td:last-child{color:#9d4218;font-weight:600}
tr[data-kind=match] td:last-child{color:#006b55}span{color:#526980}div{overflow:auto}
input,select{font:inherit;margin:6px 0 18px}p{overflow-wrap:anywhere}
</style><main>"""
    page += f"""<header>NetPolGuard · {e(report.get('executionMode','report'))}
<h1>{e(status)} · Mã {e(code)}</h1>{e(report.get('strategy',''))}</header>
<section>{cards}</section><p>{e(report.get('logicalPlanSummary', ''))}</p>
<p>{e(report.get('issues') or '')}</p>
<input id="query" placeholder="Tìm nguồn, đích, cổng…" aria-label="Tìm quan hệ">
<select id="filter" aria-label="Phân loại"><option value="">Tất cả phân loại</option>{options}</select>
<details><summary>Sơ đồ kết nối</summary><div>
<svg width="1100" height="{42*len(chart)}">{''.join(chart)}</svg></div></details>
<div><table><thead><tr><th>Quan hệ</th><th>Nguồn → Đích</th><th>Kỳ vọng</th>
<th>Quan sát</th><th>Phân loại</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p>{e(report.get('provenanceLimit',''))}</p></main>"""
    page += """<script>
const q=document.getElementById('query'), f=document.getElementById('filter');
function update(){let y=23;
document.querySelectorAll('tbody tr,svg g').forEach(row=>{
 const hide=(f.value && row.dataset.kind!==f.value) ||
 !row.textContent.toLowerCase().includes(q.value.toLowerCase().trim());
 row.style.display=hide?'none':'';
 if(!hide && row.tagName==='g'){row.setAttribute('transform','translate(0 '+y+')'); y+=42;}
 document.querySelector('svg').setAttribute('height',y);
});}
q.oninput=update; f.onchange=update;
</script></html>"""
    output = path.with_suffix('.html')
    with output.open('x', encoding='utf8') as out:
        out.write(page)
    print(output)
