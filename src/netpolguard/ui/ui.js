'use strict'
const $ = (s) => document.querySelector(s)
const html = (x) =>
  String(x ?? '').replace(
    /[&<>"']/g,
    (s) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[s],
  )
const icons = {
  home: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  projects: 'M3 6V4h7l2 3h9v13H3zM3 10h18',
  tam: 'M3 4h18v16H3zM3 9h18M3 14h18M9 4v16M15 4v16',
  run: 'M6 3l14 9-14 9z',
  results: 'M3 5h18M3 12h18M3 19h18M8 4v16',
  patch: 'M14 5l-3 3 5 5 4-4a6 6 0 01-8 7l-6 6-4-4 6-6a6 6 0 016-7z',
  history: 'M3 4v6h6M3 10a9 9 0 119 11 9 9 0 01-8-5M12 7v6l4 2',
  graph: 'M9 2h6v5H9zM12 7v5M5 17v-5h14v5M2 17h6v5H2zM16 17h6v5h-6z',
  plus: 'M12 5v14M5 12h14',
  help: 'M12 21a9 9 0 100-18 9 9 0 100 18M9 9a3 3 0 116 0c0 2-3 2-3 5M12 17v.3',
  export: 'M12 3v12M7 10l5 5 5-5M3 15v6h18v-6',
  file: 'M5 3h10l4 4v14H5zM9 11h6M9 15h4',
}
const icon = (n) =>
  '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7"><path d="' +
  icons[n] +
  '"/></svg>'
const titles = {
  home: 'Tổng quan',
  projects: 'Dự án',
  tam: 'Ma trận TAM',
  run: 'Kiểm thử',
  results: 'Kết quả',
  patch: 'Khắc phục',
  history: 'Lịch sử',
  help: 'Hướng dẫn',
}
const labels = {
  match: 'Khớp',
  'under-permission': 'Thiếu quyền',
  'over-permission': 'Thừa quyền',
  inconclusive: 'Chưa kết luận',
  untested: 'Chưa đo',
}
const colors = { match: '#4fd3a0', 'under-permission': '#ff797e', 'over-permission': '#f2bb65' }
const modes = { full: 'Toàn ma trận', s1: 'S1 · Không gian tên', s2: 'S2 · Quan hệ' }
const verdict = ['Đạt', 'Có sai lệch', 'Lỗi đầu vào', 'Chưa đủ bằng chứng']
const opts = (o, k) =>
  Object.entries(o)
    .map(([x, t]) => `<option value="${html(x)}" ${x === k ? 'selected' : ''}>${html(t)}</option>`)
    .join('')
const btn = (id, text, ic = '', primary = false) =>
  `<button id="${id}" class="${primary ? 'primary' : ''}">${ic ? icon(ic) : ''}${text}</button>`
const box = (title, body, ic = 'file', extra = '') =>
  `<div class="box"><div class="bar">${icon(ic)}${title}${extra}</div>${body}</div>`
const mark = (c) =>
  `<span class="${html(c)}">${c === 'match' ? '✓' : colors[c] ? '◆' : '○'} ${html(labels[c] || c)}</span>`
const when = (s) => new Date(s).toLocaleString('vi-VN')
let state,
  project,
  run,
  page = 'home',
  mode = 'full',
  selected = '',
  draft,
  compareId = '',
  busy = false,
  filter = '',
  search = '',
  planLog = '',
  patchData
const rows = () => run?.report?.relations || []
let cacheWork, cacheNames
function work() {
  const source = (run?.tam || project.tam).workloads
  if (cacheWork !== source) {
    cacheWork = source
    cacheNames = Object.fromEntries(source.map((w) => [w.id, w]))
  }
  return cacheNames
}
const name = (id) => html(work()[id]?.name || id)
const selectedRow = () => rows().find((r) => r.relationId === selected) || rows()[0]
const val = (e) => (e === 'deny' ? 'Từ chối' : e === 'allow' ? 'Cho phép' : 'Chưa rõ')
async function api(op, params = {}) {
  const r = await fetch('/api', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-NetPolGuard': $('meta[name=session]').content },
    body: JSON.stringify({ op, id: state?.id, ...params }),
  })
  const data = await r.json()
  if (!r.ok) throw Error(data.error || 'Không thể thực hiện thao tác.')
  return data
}
function error(e) {
  $('#error').textContent = e.message
  $('#error').hidden = false
  $('main').scrollTop = 0
}
async function wait(fn) {
  if (busy) return
  busy = true
  document.body.classList.add('busy')
  $('#error').hidden = true
  $('#status').textContent = 'Đang xử lý…'
  try {
    await fn()
  } catch (e) {
    error(e)
  } finally {
    busy = false
    document.body.classList.remove('busy')
    statusLine()
  }
}
function statusLine() {
  $('#status').textContent = run
    ? modes[run.meta.mode] + '   /   ' + verdict[run.meta.code] + ' · ' + run.meta.code
    : 'Sẵn sàng'
}
function download(filename, text) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }))
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1500)
}
function setRun(r) {
  run = r
  selected =
    (rows().find((x) => ['over-permission', 'under-permission'].includes(x.classification)) || rows()[0])
      ?.relationId || ''
  search = ''
  filter = ''
  patchData = null
}
async function openProject(id) {
  state = await api('state', { id })
  project = state.project
  mode = project.mode || state.history[0]?.mode || 'full'
  planLog = ''
  compareId = ''
  resetGuide()
  setRun(state.history.length ? await api('result', { run: state.history[0].id }) : null)
  if (id === 'demo' && !run) {
    await execute('test')
    return
  }
  show(project.children ? 'run' : 'home')
}
function show(next, reset = true) {
  page = next
  $('#error').hidden = true
  $('#switch').innerHTML = icon('projects') + html(project.name) + ' ▾'
  $('#nav').innerHTML = Object.keys(titles)
    .slice(0, -1)
    .map(
      (k) =>
        `<button class="${page === k ? 'active' : ''}" data-nav="${k}">${icon(k)}${titles[k]}</button>`,
    )
    .join('')
  $('#side').innerHTML =
    '<div class="eyebrow">Dự án gần đây</div>' +
    Object.entries(state.projects)
      .slice(-6)
      .map(
        ([k, n]) =>
          `<button class="item ${k === state.id ? 'active' : ''}" data-project="${k}">${icon('projects')}${html(n)}</button>`,
      )
      .join('') +
    '<button class="item" data-nav="projects">' +
    icon('plus') +
    'Thêm dự án</button>'
  $('#tab').innerHTML =
    `<b>${icon(page)} &nbsp; ${titles[page]}</b><span>${html(page === 'tam' && draft ? draft.metadata.name : project.name)} &nbsp; / &nbsp; ${html(page === 'tam' && draft ? 'TAM' : project.tam.metadata.name)}</span>`
  $('#connection').textContent =
    state.id === 'live' || project.binding
      ? '● Kubernetes'
      : state.id === 'demo'
        ? '◈ Dữ liệu minh họa'
        : '◈ Ngoại tuyến'
  $('#view').innerHTML = {
    home: overview,
    projects: projectsPage,
    tam: tamPage,
    run: runPage,
    results: resultsPage,
    patch: patchPage,
    history: historyPage,
    help: helpPage,
  }[page]()
  if (page === 'tam') feedback()
  if (page === 'run' && $('#replay') && !project.oam) $('#test').disabled = true
  if (reset) $('main').scrollTop = 0
  statusLine()
}
function head(title, sub, buttons = '') {
  return `<div class="row"><div><h1>${html(title)}</h1><span class="muted">${html(sub)}</span></div><div class="row right">${buttons}</div></div>`
}
function overview() {
  let h = head(
    'Tổng quan kiểm thử',
    state.id === 'demo'
      ? 'Dữ liệu minh họa · Không kết nối cụm'
      : project.context || 'Phát lại OAM đã lưu',
    btn('goRun', 'Chạy kiểm thử', 'run', true),
  )
  if (!run?.report?.summary) return h + empty()
  let s = run.report.summary
  h +=
    '<div class="metrics">' +
    [
      ['Tổng quan hệ', s.totalRelations, 'blue'],
      ['Khớp', s.match, 'match'],
      ['Thừa quyền', s['over-permission'], 'over-permission'],
      ['Thiếu quyền', s['under-permission'], 'under-permission'],
    ]
      .map(
        ([l, v, c]) =>
          `<div class="metric ${c}"><b>${v}</b><span>${l}</span><div class="line"><i style="width:${(100 * v) / (s.totalRelations || 1)}%"></i></div></div>`,
      )
      .join('') +
    '</div>'
  if (run.fallback)
    h += `<div class="note">Đã mở rộng phạm vi đo. ${run.fallback === 'missing-deployment' ? 'Thiếu Deployment trong ảnh cấu hình. Hãy thêm Deployment vào cả hai tệp trước và sau.' : html(run.fallback)}</div>`
  if (s.untested || s.inconclusive)
    h += `<div class="note">${s.untested} quan hệ chưa đo · ${s.inconclusive} chưa kết luận. Chỉ đánh giá trong phạm vi đã đo.</div>`
  return (
    h +
    '<div class="split"><div>' +
    box('Sơ đồ kết nối', graph(), 'graph', '<span class="right">' + modes[run.meta.mode] + '</span>') +
    '</div><div>' +
    detail(false) +
    '</div></div>' +
    table()
  )
}
function graph() {
  const left = [...new Set(rows().map((r) => r.source))],
    right = [...new Set(rows().map((r) => r.destination))]
  const H = Math.max(235, Math.max(left.length, right.length) * 72 + 30),
    W = 704
  const y = (a, id) => 26 + ((a.indexOf(id) + 0.5) * (H - 30)) / a.length
  let svg = `<svg viewBox="0 0 ${W} ${H}" aria-label="Quan hệ giữa nguồn và đích"><text x="6" y="16" font-size="12" fill="#9caabb">NGUỒN</text><text x="524" y="16" font-size="12" fill="#9caabb">ĐÍCH</text>`
  const edges = rows()
    .slice()
    .sort((a, b) => Number(a.relationId === selected) - Number(b.relationId === selected))
  const groups = new Map()
  for (const r of edges) {
    const pair = JSON.stringify([r.source, r.destination])
    if (!groups.has(pair)) groups.set(pair, [])
    groups.get(pair).push(r)
  }
  for (const r of edges) {
    const a = y(left, r.source),
      b = y(right, r.destination),
      active = r.relationId === selected,
      c = colors[r.classification] || '#a1adbe'
    const siblings = groups.get(JSON.stringify([r.source, r.destination]))
    const bend = (siblings.indexOf(r) - (siblings.length - 1) / 2) * 35
    let path = `M177 ${a} C326 ${a + bend} 375 ${b + bend} 520 ${b}`
    svg += `<g role="button" tabindex="0" data-rel="${html(r.relationId)}"><title>${name(r.source)} → ${name(r.destination)} · ${r.protocol}/${r.port} · ${labels[r.classification]}</title><path d="${path}" stroke="transparent" fill="none" stroke-width="14"/><path d="${path}" stroke="${c}" fill="none" opacity="${active ? 1 : 0.65}" stroke-width="${active ? 3 : 1.7}" stroke-dasharray="${r.classification === 'match' ? 'none' : '6 4'}"/><polygon points="523,${b} 513,${b - 5} 513,${b + 5}" fill="${c}"/>${active ? `<rect x="305" y="${(a + b) / 2 - 12 + bend * 0.75}" width="91" height="24" fill="#121721" stroke="${c}"/><text x="350" y="${(a + b) / 2 + 5 + bend * 0.75}" text-anchor="middle" font-size="14" fill="${c}">${r.protocol} ${r.port}</text>` : ''}</g>`
  }
  for (const [nodes, x, side] of [
    [left, 5, 'source'],
    [right, 523, 'destination'],
  ]) {
    for (const id of nodes) {
      const top = y(nodes, id) - 24,
        w = work()[id],
        active = selectedRow()?.[side] === id
      svg += `<g transform="translate(${x} ${top})"><title>${name(id)}</title><rect width="174" height="48" fill="${active ? '#18314e' : '#1b2330'}" stroke="${active ? '#5caaff' : '#435062'}"/><path d="M12 19l10-6 10 6v11l-10 6-10-6zM12 19l10 6 10-6M22 25v11" fill="none" stroke="#65b7ff" stroke-width="1.6"/><text x="42" y="21" fill="#e9eef4" font-size="14">${html((w?.name || id).slice(0, 15))}</text><text x="42" y="37" fill="#97a7bd" font-size="12">${html((w?.namespace || '').slice(0, 17))}</text></g>`
    }
  }
  return (
    '<div class="graph">' +
    svg +
    '</svg></div><div class="legend">' +
    Object.entries(labels)
      .map(([k, l]) => `<span class="${k}">${l}</span>`)
      .join('') +
    '</div>'
  )
}
function empty() {
  return (
    '<div class="note">Chưa có kết quả hợp lệ. Hãy kiểm tra đầu vào và chạy kiểm thử.</div>' +
    (run ? '<pre>' + html(run.log) + '</pre>' : '')
  )
}
function detail(full) {
  const r = selectedRow()
  if (!r) return ''
  const probes = r.probes || [],
    observed = [...new Set(probes.map((p) => val(p.observed)))].join(', ') || 'Chưa đo'
  const kv = {
    'Mã quan hệ': r.relationId,
    Nguồn: work()[r.source]?.name,
    Đích: work()[r.destination]?.name,
    'Giao thức': r.protocol + ' / ' + r.port,
    'Kỳ vọng': val(r.expected),
    'Quan sát': observed,
    'Số lần thử': probes.reduce((n, p) => n + p.attempts.length, 0),
  }
  const buttons =
    page !== 'patch' && colors[r.classification] && r.classification !== 'match'
      ? btn('goPatch', 'Xem cách khắc phục', 'patch')
      : ''
  return box(
    'Chi tiết quan hệ',
    `<div class="pad"><h2>${mark(r.classification)}</h2><div class="kv">${Object.entries(kv)
      .map(([k, v]) => '<span>' + k + '</span><span class="mono">' + html(v) + '</span>')
      .join(
        '',
      )}</div><div class="row">${buttons}${full ? '' : btn('inspect', 'Bằng chứng')}</div>${full ? probes.map((p, i) => `<details ${i === 0 ? 'open' : ''}><summary>${html(p.probeId)} · ${html(p.reason)}</summary><pre>${html(JSON.stringify(p, null, 2))}</pre></details>`).join('') : ''}</div>`,
    'file',
  )
}
function table() {
  if (!rows().length) return empty()
  return box(
    'Quan hệ kết nối',
    '<div class="wrap"><table><thead><tr><th>Mã</th><th>Nguồn</th><th>Đích</th><th>Cổng</th><th>Kỳ vọng</th><th>Kết quả</th></tr></thead><tbody id="list">' +
      list() +
      '</tbody></table></div>',
    'tam',
    `<input id="search" class="right" placeholder="Tìm nguồn, đích, cổng…" value="${html(search)}" aria-label="Tìm quan hệ"><select id="filter" aria-label="Phân loại">${opts({ '': 'Tất cả', ...labels }, filter)}</select>`,
  )
}
function list() {
  return (
    rows()
      .filter(
        (r) =>
          (!filter || filter === r.classification) &&
          [r.relationId, name(r.source), name(r.destination), r.port, r.protocol]
            .join(' ')
            .toLowerCase()
            .includes(search.toLowerCase()),
      )
      .map(
        (r) =>
          `<tr tabindex="0" class="${r.relationId === selected ? 'chosen' : ''}" data-rel="${html(r.relationId)}"><td><code>${html(r.relationId)}</code></td><td>${name(r.source)}</td><td>${name(r.destination)}</td><td class="mono">${r.protocol}/${r.port}</td><td>${val(r.expected)}</td><td>${mark(r.classification)}</td></tr>`,
      )
      .join('') || '<tr><td colspan="6" class="empty">Không tìm thấy quan hệ</td></tr>'
  )
}
let guideSource = 'library',
  guideInfo = null,
  guideName = '',
  guideStep = 0,
  validationTimer
const catalogDetails = {
  minimal: '2 quan hệ · Khớp',
  shop: '8 quan hệ · Hai chiều sai lệch',
  teastore: '21 quan hệ · Chính sách nền',
  'online-boutique': '27 quan hệ · Chính sách nền',
  both: '48 quan hệ · Chỉ TAM',
  aws: '3 quan hệ · Thiếu quyền',
  eks: '4 quan hệ · Thiếu quyền',
}
function steps(n) {
  return (
    '<div class="steps">' +
    ['Chọn nguồn', 'Xem thành phần', 'Khai báo quyền', 'Kiểm tra', 'Chạy thử']
      .map(
        (x, i) =>
          `<span class="${i === n ? 'current' : i < n ? 'past' : ''}"><b>${i < n ? '✓' : '0' + (i + 1)}</b> ${x}</span>`,
      )
      .join('') +
    '</div>'
  )
}
function projectsPage() {
  const input = (key, title, required = false) =>
    `<label>${title}<input type="file" accept=".json,.yaml,.yml" data-upload="${key}"><textarea name="${key}" ${required ? 'required' : ''} placeholder="Chọn tệp hoặc dán YAML / JSON"></textarea></label>`
  const choices = {
    library: 'Thư viện mẫu',
    manifest: 'Từ manifest',
    cluster: 'Đọc từ cụm',
    files: 'Nhập TAM / OAM',
  }
  const s = state.discovery
  const panels = {
    library: `<div class="gallery">${Object.entries(state.catalog)
      .map(
        ([k, v]) =>
          `<div class="sample"><h2>${icon('projects')} ${html(v)}</h2><p class="muted">${catalogDetails[k]}</p><div class="row"><button data-sample="${k}" class="primary">${k === 'both' ? 'Lập kế hoạch' : 'Mở và chạy'}</button><button data-copy="${k}">Sao chép</button></div><div class="sampleFiles"><button data-tam="${k}">↓ TAM.yaml</button>${k === 'both' ? '' : '<button data-oam="' + k + '">↓ OAM.json</button>'}</div></div>`,
      )
      .join(
        '',
      )}</div><p class="muted">Mẫu chạy ngoại tuyến. Minimal và Shop Demo là dữ liệu minh họa. Các bản phát lại khác đã thay thông tin nhận dạng Pod. Mẫu 48 quan hệ chỉ có TAM, không ghép kết quả từ hai lần đo riêng.</p>`,
    manifest: `<p>Chọn một hoặc nhiều tệp YAML/JSON chứa Deployment, Service hoặc NetworkPolicy. Chỉ dùng tệp cấu hình ứng dụng, không nhập Secret hoặc kubeconfig.</p><div class="tools"><input type="file" id="manifest" multiple accept=".yaml,.yml,.json" aria-label="Tệp manifest">${btn('draft', 'Đọc manifest', 'file', true)}</div>`,
    cluster: s
      ? `<p>Chỉ đọc Deployment, Service và NetworkPolicy. Không tạo Pod, không sao chép cấu hình đăng nhập.</p><div class="note">Context <b>${html(s.context)}</b> · Namespace ${html(s.namespaces.join(', '))}</div><label>Chọn context<input id="readContext" list="approved" autocomplete="off" placeholder="Chọn hoặc nhập context"><datalist id="approved"><option value="${html(s.context)}"></option></datalist></label><button id="useContext">Chọn ${html(s.context)}</button><div class="tools">${s.namespaces.map((ns) => `<label><input type="checkbox" class="scopePick" checked value="${html(ns)}"> ${html(ns)}</label>`).join('')}</div>${btn('discover', 'Đọc thành phần', 'graph', true)}`
      : `<p>Chưa cấp quyền đọc từ cụm. Dừng Web UI và mở lại với context và namespace được phép. Thay hai giá trị minh họa bên dưới.</p><pre>netpolguard ui --discover-context ten-cum --namespace ten-ung-dung</pre><p>Bộ cài Windows</p><pre>.\\Mo-Web-UI.cmd --discover-context ten-cum --namespace ten-ung-dung</pre><p class="muted">Có thể lặp --namespace. Chế độ này chỉ đọc cấu hình. Dùng --live-config lab.yaml riêng để đo thực tế.</p>`,
    files: `<form id="new"><label>Tên dự án<input required name="name" maxlength="80" placeholder="VD: TeaStore"></label><div class="cols">${input('tam', 'TAM · Bắt buộc', true)}${input('oam', 'OAM · Chỉ cần để phát lại')}</div>
 <div id="importCheck" role="status"></div>
 <details><summary>Đầu vào S1, S2 và khắc phục</summary><p class="muted">Mỗi ảnh cấu hình nhận một tài nguyên hoặc danh sách YAML. Không nhập khóa truy cập hay kubeconfig.</p><div class="cols">${input('baseline', 'TAM gốc')}${input('policy', 'NetworkPolicy hiện tại')}${input('before', 'Cấu hình trước thay đổi')}${input('after', 'Cấu hình sau thay đổi')}</div></details>
 <button class="primary" type="submit" disabled>Kiểm tra TAM và tạo dự án</button></form>`,
  }
  return (
    head('Dự án', 'Bắt đầu từ ví dụ hoặc khai báo kết nối cho ứng dụng của bạn.') +
    steps(0) +
    '<div class="tools">' +
    Object.entries(choices)
      .map(
        ([k, l]) =>
          `<button data-source="${k}" class="${guideSource === k ? 'primary' : ''}">${l}</button>`,
      )
      .join('') +
    '</div>' +
    box(choices[guideSource], '<div class="pad">' + panels[guideSource] + '</div>', 'plus') +
    box(
      'Dự án đã lưu',
      Object.entries(state.projects)
        .map(
          ([k, n]) =>
            `<div class="row"><button class="item" data-project="${k}">${icon('projects')}${html(n)}</button>${k !== 'live' ? '<button data-clone="' + k + '">Sao chép TAM</button>' : ''}</div>`,
        )
        .join(''),
      'projects',
    )
  )
}
function resetGuide() {
  guideInfo = null
  guideStep = 0
  guideName = ''
  draft = null
}
function beginGuide(info, title) {
  resetGuide()
  guideInfo = info
  draft = structuredClone(info.tam)
  guideName = title
  guideStep = 1
  show('tam')
}
function choicesFor(id) {
  return guideInfo?.hints?.[id]?.ports || []
}
function suggestions(r, i) {
  return `<datalist id="ports${i}">${choicesFor(r.destination)
    .filter((x) => x[1] === r.protocol)
    .map((x) => `<option value="${html(x[0])}"></option>`)
    .join('')}</datalist>`
}
function inventoryPage() {
  return (
    head(
      'Thành phần ứng dụng',
      'Kiểm tra tên, nhãn và cổng trước khi chọn quyền.',
      btn('backSource', 'Quay lại') + btn('toEdit', 'Khai báo quyền →', 'tam', true),
    ) +
    steps(1) +
    '<div class="note">Cổng gợi ý là cổng trên Pod đích. Cổng của Service có thể khác. Chính sách đang triển khai không quyết định quyền mong muốn.</div>' +
    box(
      'Thành phần · ' + draft.workloads.length,
      `<div class="wrap"><table><thead><tr><th>Thành phần</th><th>Namespace</th><th>Nhãn chọn</th><th>Service</th><th>Cổng gợi ý</th></tr></thead><tbody>${draft.workloads
        .map(
          (w) =>
            `<tr><td>${html(w.name)}</td><td>${html(w.namespace)}</td><td><code>${html(
              Object.entries(w.matchLabels || {})
                .map((x) => x.join('='))
                .join(', '),
            )}</code></td><td>${html(guideInfo.hints?.[w.id]?.services.join(', ') || '—')}</td><td>${html(
              choicesFor(w.id)
                .map((x) => x.join('/'))
                .join(', ') || 'Nhập thủ công',
            )}</td></tr>`,
        )
        .join('')}</tbody></table></div>`,
      'graph',
    ) +
    (guideInfo.policies?.length
      ? '<div class="note">NetworkPolicy trong phạm vi đọc · ' +
        html(guideInfo.policies.join(', ')) +
        '</div>'
      : '') +
    (guideInfo.skipped?.length
      ? '<p class="warn">Bỏ qua Deployment có bộ chọn không hỗ trợ · ' +
        html(guideInfo.skipped.join(', ')) +
        '</p>'
      : '')
  )
}
function tamPage() {
  if (guideStep === 1) return inventoryPage()
  if (guideStep === 3) return reviewPage()
  draft ??= structuredClone(project.tam)
  const workloads = Object.fromEntries(draft.workloads.map((w) => [w.id, w.namespace + '/' + w.name]))
  const cell = (r, i, k, items) => {
    const props = `aria-label="${k}" data-i="${i}" data-key="${k}"`
    return `<td>${items ? `<select ${props}>${opts(items, r[k])}</select>` : `<input ${props} value="${html(r[k])}" ${k === 'port' ? `type="number" min="1" max="65535" list="ports${i}" placeholder="Cổng"` : ''}>`}${k === 'port' ? suggestions(r, i) : ''}<small></small></td>`
  }
  return (
    head(
      'Ma trận truy cập mục tiêu',
      'Khai báo kết nối có hướng từ nguồn đến đích.',
      (guideInfo ? btn('inventory', '← Thành phần') : '') +
        btn('exportTam', 'Xuất YAML', 'export') +
        btn('review', 'Kiểm tra →', 'tam', true),
    ) +
    steps(2) +
    `<div class="tools">${btn('add', 'Thêm quan hệ', 'plus')}${btn('discard', 'Đặt lại')}<span class="muted">Mỗi quan hệ cần một quyền do bạn chọn.</span></div>
 <div id="checks" role="status"></div>` +
    box(
      'Quan hệ · ' + draft.relations.length,
      `<div class="wrap"><table class="edit"><thead><tr><th>Mã</th><th>Nguồn</th><th>Đích</th><th>Cổng</th><th>Giao thức</th><th>Quyền</th><th></th></tr></thead><tbody>${draft.relations.map((r, i) => '<tr>' + cell(r, i, 'id') + cell(r, i, 'source', workloads) + cell(r, i, 'destination', workloads) + cell(r, i, 'port') + cell(r, i, 'protocol', { TCP: 'TCP', UDP: 'UDP' }) + cell(r, i, 'expected', { '': 'Chọn quyền', allow: 'Cho phép', deny: 'Từ chối' }) + `<td><button data-delete="${i}">Xóa</button></td></tr>`).join('')}</tbody></table></div>`,
      'tam',
    ) +
    (draft.relations.length ? '' : '<div class="empty">Chọn “Thêm quan hệ” để bắt đầu.</div>')
  )
}
function feedback() {
  if (!$('#checks')) return
  let count = 0
  const ids = new Map(),
    pairs = new Map()
  document.querySelectorAll('.edit [data-key]').forEach((el) => {
    el.removeAttribute('aria-invalid')
    el.closest('td').querySelector('small').textContent = ''
  })
  function flag(i, k, msg) {
    const el = $(`[data-i="${i}"][data-key="${k}"]`)
    el.setAttribute('aria-invalid', 'true')
    el.closest('td').querySelector('small').textContent = msg
    count++
  }
  draft.relations.forEach((r, i) => {
    if (!/^[a-z][a-z0-9_-]{0,63}$/.test(r.id))
      flag(i, 'id', 'Bắt đầu bằng a–z, tối đa 64 ký tự a–z, 0–9, _ hoặc -.')
    else if (ids.has(r.id)) flag(i, 'id', 'Trùng mã dòng ' + ids.get(r.id))
    else ids.set(r.id, i + 1)
    if (!Number.isInteger(r.port) || r.port < 1 || r.port > 65535) flag(i, 'port', 'Số nguyên 1–65535')
    if (!r.expected) flag(i, 'expected', 'Cần chọn quyền')
    const pair = JSON.stringify([r.source, r.destination, r.port, r.protocol])
    if (pairs.has(pair) && r.expected) {
      const n = pairs.get(pair)
      flag(
        i,
        'expected',
        (draft.relations[n].expected === r.expected ? 'Trùng' : 'Xung đột') + ' với dòng ' + (n + 1),
      )
    } else if (r.expected) pairs.set(pair, i)
  })
  const failed = count || !draft.relations.length
  $('#checks').innerHTML = failed
    ? '<span class="fail">' + (count ? count + ' ô cần sửa' : 'Chưa có quan hệ') + '</span>'
    : '<span class="ok">✓ Không có lỗi trong bảng. Chọn Kiểm tra để xác nhận với bộ kiểm tra TAM.</span>'
  $('#review').disabled = $('#exportTam').disabled = !!failed
}
function reviewPage() {
  return (
    head(
      'Kiểm tra và lưu',
      'TAM đã qua bộ kiểm tra cấu trúc. Hãy xác nhận lại quyền nghiệp vụ.',
      btn('toEdit', '← Sửa bảng') + btn('exportTam', 'Xuất YAML', 'export'),
    ) +
    steps(3) +
    box(
      'Bản mới',
      `<div class="pad"><label>Tên dự án<input id="version" maxlength="80" value="${html(guideName || draft.metadata.name + ' · bản mới')}"></label>
 <p>${draft.workloads.length} thành phần · ${draft.relations.length} quan hệ · ${draft.relations.filter((r) => r.expected === 'allow').length} cho phép · ${draft.relations.filter((r) => r.expected === 'deny').length} từ chối</p>
 ${state.canProbe && (guideInfo?.fromCluster || (!guideInfo && project.binding)) ? `<div class="note">Đo toàn ma trận trên ${html(state.discovery.context)}. Nếu có nhiều namespace đích, hệ thống sẽ chia thành các lượt riêng và tổng hợp kết quả. Bản đo giữ các quan hệ đã khai báo cùng thành phần liên quan và nguồn đối chứng. Chưa tạo Pod ở bước này.</div><div class="tools">${btn('prepareLive', 'Lưu và chuẩn bị đo trên cụm', 'run', true)}</div>` : ''}
 <label>OAM để phát lại (tùy chọn)<input id="attach" type="file" accept=".yaml,.yml,.json"></label>
 <div id="checkOam" class="muted">Bỏ trống để lập kế hoạch. Khi đo thật, NetPolGuard tự tạo OAM.</div>
 <div class="tools">${btn('saveTam', 'Lưu bản ngoại tuyến →', 'plus', true)}</div></div>`,
      'tam',
    )
  )
}
function messages(issues) {
  return issues
    .slice(0, 6)
    .map((x) => x.source + x.path + ' · ' + x.message)
    .join('\n')
}
async function checkInputs(data) {
  const result = await api('check', { tam: data.tam, oam: data.oam })
  if (result.issues.length) throw Error(messages(result.issues))
}
let tick = 0
function inputCheck() {
  const form = $('#new'),
    seq = ++tick
  if (!form) return
  const button = form.querySelector('[type=submit]'),
    output = $('#importCheck')
  button.disabled = true
  output.textContent = 'Đang kiểm tra…'
  clearTimeout(validationTimer)
  validationTimer = setTimeout(async () => {
    try {
      const data = Object.fromEntries(new FormData(form))
      if (!data.tam.trim()) throw Error('Cần tệp TAM.')
      await checkInputs(data)
      if (seq !== tick) return
      output.textContent = data.oam.trim()
        ? '✓ TAM và OAM tương thích.'
        : '✓ TAM hợp lệ. Có thể lập kế hoạch khi chưa có OAM.'
      output.className = 'ok'
      button.disabled = false
    } catch (e) {
      if (seq === tick) {
        output.className = 'fail'
        output.textContent = e.message
      }
    }
  }, 260)
}
async function savedRun(saved) {
  await openProject(saved.id)
  show('run')
}

let liveTicket = ''
const stages = {
  workloads: 'Kiểm tra thành phần',
  preflight: 'Kiểm tra điều kiện đo',
  createProbePods: 'Tạo Pod thăm dò',
  probeReadinessAndPolicy: 'Chờ Pod và chính sách sẵn sàng',
  probeWindow: 'Thăm dò kết nối',
  stabilityChecks: 'Đối chiếu trạng thái sau đo',
  cleanup: 'Thu hồi Pod',
  finished: 'Ghi báo cáo',
}
async function runWithProgress(args) {
  const panel = $('#running')
  if (!panel || args.action !== 'test') return api('run', args)
  liveTicket = ''
  panel.hidden = false
  const display = $('#stage'),
    stop = $('#cancelLive')
  stop.disabled = true
  display.textContent = 'Kiểm tra quyền và phạm vi…'
  let ended = false,
    pending = false
  async function poll() {
    if (ended || pending) return
    pending = true
    try {
      const info = await api('progress')
      if (!info.busy || ended) return
      liveTicket = info.ticket
      const completed = info.total != null ? ' · ' + info.done + '/' + info.total + ' quan hệ' : ''
      display.textContent =
        (info.target ? info.target + ' · ' : '') +
        (stages[info.stage] || 'Kiểm tra quyền và phạm vi') +
        completed +
        ' · ' +
        info.seconds +
        ' giây' +
        (info.cancel ? ' · Đang dừng an toàn' : '')
      stop.disabled = info.cancel || ['cleanup', 'finished'].includes(info.stage)
    } catch {
      display.textContent = 'Mất kết nối cập nhật. Kiểm tra lịch sử trước khi chạy lại.'
    } finally {
      pending = false
    }
  }
  const interval = setInterval(poll, 1000)
  try {
    return await api('run', args)
  } finally {
    ended = true
    clearInterval(interval)
    panel.hidden = true
    liveTicket = ''
  }
}
async function snapshots() {
  if (!$('#beforeFile')) return
  const read = async (id) => {
    const f = $(id).files[0]
    if (!f || f.size > 1048576 || !f.size)
      throw Error(
        'Chọn các tệp trước và sau thay đổi, mỗi tệp tối đa 1 MiB. Cần TAM gốc nếu quyền thay đổi.',
      )
    return f.text()
  }
  const sameTam = $('#sameTam').checked
  return {
    sameTam,
    before: await read('#beforeFile'),
    after: await read('#afterFile'),
    baseline: sameTam ? null : await read('#oldTam'),
  }
}
function batchTable(data) {
  const title = {pass: 'Đạt', drift: 'Có sai lệch', incomplete: 'Chưa đủ bằng chứng'}
  const summary = data.summary
  const overall = summary
    ? '<div class="pad" role="status"><b>' + title[data.status] + '</b> · ' +
      data.completed + '/' + data.count + ' nhóm hoàn tất · ' +
      (summary.totalRelations - summary.unconfirmed.length) + '/' + summary.totalRelations +
      ' quan hệ đã xác nhận<br>Khớp ' + summary.match + ' · Thừa quyền ' +
      summary['over-permission'] + ' · Thiếu quyền ' + summary['under-permission'] +
      (summary.unconfirmed.length ? '<br>Chưa xác nhận ' + html(summary.unconfirmed.join(', ')) : '') +
      (data.pendingTargets.length ? '<br>Chưa chạy ' + html(data.pendingTargets.join(', ')) : '') +
      '</div>'
    : '<div class="pad">Báo cáo cũ chỉ có kết quả từng nhóm.</div>'
  const body = data.items
    .map((item) => {
      const summary = item.report?.summary
      return (
        '<tr><td><button data-project="' +
        html(item.id) +
        '">' +
        html(item.target) +
        '</button></td><td>' +
        item.count +
        '</td><td>' +
        html(item.error || (item.complete === false ? 'Chưa đủ bằng chứng' : verdict[item.meta?.code]) || 'Chưa có kết quả') +
        '</td><td>' +
        (summary
          ? summary.match + ' / ' + summary['over-permission'] + ' / ' + summary['under-permission']
          : '—') +
        '</td></tr>'
      )
    })
    .join('')
  return box(
    'Kết quả theo namespace đích',
    overall +
    '<div class="wrap"><table><thead><tr><th>Mở dự án</th><th>Quan hệ</th><th>Trạng thái</th><th>Khớp / Thừa / Thiếu</th></tr></thead><tbody>' +
      body +
      '</tbody></table></div><div class="pad">' +
      (data.cancelled ? 'Đã dừng. ' : '') +
      btn('batchJson', 'Tải báo cáo tổng hợp JSON', 'export') +
      '<p>Mỗi nhóm dùng bộ đối chứng và OAM riêng. Chọn tên nhóm để xem lịch sử đo.</p></div>',
    'history',
  )
}

function runPage() {
  const live = state.id === 'live' || project.binding
  return (
    head(
      'Kiểm thử',
      live ? 'Đo kết nối thực tế trên cụm đã khai báo' : 'Phát lại dữ liệu · Không tạo Pod',
    ) +
    steps(4) +
    (live
      ? '<div class="note" id="running" hidden><b id="stage" role="status"></b> <button id="cancelLive">Dừng và dọn Pod</button></div>'
      : '') +
    (project.children
      ? '<div class="note">Chạy tuần tự theo namespace đích · ' +
        project.children.map((c) => html(c.target) + ' (' + c.count + ')').join(' · ') +
        '</div><div id="batch">' +
        (state.batch ? batchTable(state.batch) : '') +
        '</div>'
      : '') +
    (project.binding
      ? '<div class="note"><b>Đích · ' +
        html(project.target) +
        '</b> · ' +
        project.tam.relations.length +
        ' quan hệ · 3 lần thử, 2 giây mỗi lần. NetPolGuard tạo và dọn Pod thăm dò. Không thay đổi NetworkPolicy.</div>' +
        box(
          'Quan hệ sẽ đo',
          '<div class="pad">' +
            project.tam.relations
              .map((r) => {
                const label = (k) => {
                  const w = project.tam.workloads.find((x) => x.id === k)
                  return html(w.namespace + '/' + w.name)
                }
                return (
                  label(r.source) +
                  ' → ' +
                  label(r.destination) +
                  ' · ' +
                  r.protocol +
                  '/' +
                  r.port +
                  ' · ' +
                  val(r.expected)
                )
              })
              .join('<br>') +
            '</div>',
          'tam',
        )
      : '') +
    (!live && !project.oam && state.id !== 'demo'
      ? '<div class="note">Bạn có thể lập kế hoạch ngay. Để phát lại, hãy chọn OAM tương ứng. Để đo thật, xuất TAM và khởi động với --live-config.</div>'
      : '') +
    '<div class="cols">' +
    box(
      'Cấu hình',
      `<div class="pad"><label>Chiến lược<select id="mode" ${live && (!project.binding || project.children) ? 'disabled' : ''}>${opts(modes, mode)}</select></label>
 ${project.binding && mode !== 'full' ? `<div class="note">Chọn hai ảnh cùng phạm vi, gồm Deployment và NetworkPolicy trước và sau thay đổi. Thiếu Deployment có thể khiến hệ thống đo toàn ma trận. Chỉ dùng để lập kế hoạch. Không áp dụng tệp lên cụm.</div><label>Trước thay đổi<input id="beforeFile" type="file"></label><label>Sau thay đổi<input id="afterFile" type="file"></label><label><input type="checkbox" id="sameTam"> TAM không thay đổi</label><label>TAM gốc nếu có thay đổi<input type="file" id="oldTam"></label>` : ''}
 <p class="muted">${project.binding ? 'Đối chiếu kế hoạch trước khi đo. S1 và S2 có thể bỏ sót quan hệ.' : live ? 'Cấu hình cố định khi khởi động. Kiểm tra context, CNI và namespace trước khi chạy.' : state.id === 'demo' ? 'Mỗi chiến lược có một OAM minh họa tương ứng. S2 chọn các quan hệ tới payments.' : 'Chọn đúng chiến lược đã tạo OAM. Không thể chuyển đổi một OAM toàn ma trận thành lượt đo S2.'}</p>
 ${!live && state.id !== 'demo' ? '<label>OAM riêng cho lượt này (tùy chọn)<input type="file" id="replay" accept=".yaml,.yml,.json"></label>' : ''}
 ${live ? `<div class="note">${html(project.context)} · ${html(project.cni)} · ${html(project.namespaces.join(', '))}</div><label>Nhập lại context để cho phép tạo Pod thăm dò<input id="confirm" autocomplete="off"></label>` : ''}
 <div class="tools">${btn('validate', 'Kiểm tra đầu vào')}${btn('doctor', 'Chẩn đoán')}${btn('plan', 'Lập kế hoạch')}${btn('test', live ? 'Đo trên cụm' : 'Phát lại OAM', 'run', true)}</div></div>`,
      'run',
    ) +
    box(
      'Nhật ký CLI',
      `<pre id="log">${html(planLog || 'Chọn một thao tác để xem đầu ra CLI.')}</pre>`,
      'file',
    ) +
    '</div>' +
    '<div class="note">Toàn ma trận kiểm tra mọi quan hệ khai báo. S1 chọn theo không gian tên, S2 xét quan hệ bị ảnh hưởng. Phạm vi thu hẹp có thể bỏ sót sai lệch.</div>'
  )
}
async function execute(action) {
  const confirm = $('#confirm')?.value
  if ((state.id === 'live' || project.binding) && action === 'test' && confirm !== project.context)
    throw Error('Nhập đúng context để xác nhận.')
  $('#status').textContent = 'Đang chạy netpolguard ' + action + '…'
  if ($('#log')) $('#log').textContent = 'Đang chạy ' + action + '… Không đóng máy chủ.'
  const replay = await readOam($('#replay'))
  if (replay !== undefined) {
    if (!replay.trim()) throw Error('OAM trống.')
    await checkInputs({ tam: project.tam, oam: replay })
  }
  const changes = await snapshots()
  let data
  if ($('#mode')) $('#mode').disabled = true
  try {
    data = await runWithProgress({ action, mode, confirm, replay, changes })
  } finally {
    if (project.binding && !project.children && $('#mode')) $('#mode').disabled = false
    else if (!project.context && $('#mode')) $('#mode').disabled = false
  }
  if (data.items) {
    $('#log').textContent = data.items.map((i) => i.target + ' · ' + (i.error || i.log)).join('\n')
    if (action === 'test') {
      state.batch = data
      $('#batch').innerHTML = batchTable(data)
    }
    return
  }
  planLog = 'Exit ' + data.meta.code + ' · ' + verdict[data.meta.code] + '\n' + data.log
  if (action === 'test') {
    state.history.unshift(data.meta)
    setRun(data)
    show(data.report?.summary ? 'home' : 'run')
  } else $('#log').textContent = planLog
}
function resultsPage() {
  return (
    head(
      'Kết quả kiểm thử',
      run
        ? when(run.meta.time) + ' · ' + modes[run.meta.mode] + ' · ' + verdict[run.meta.code]
        : 'Chưa chạy',
      run?.report
        ? btn('json', 'report.json', 'export') +
            [
              'tam.json',
              'oam.json',
              'logical-plan.json',
              ...(run.report.runtimeExecuted ? ['evidence.json'] : []),
            ]
              .map((f) => '<button data-art="' + f + '">' + icon('export') + f + '</button>')
              .join('')
        : '',
    ) +
    (rows().length
      ? '<div class="split"><div>' + table() + '</div><div>' + detail(true) + '</div></div>'
      : empty()) +
    (run ? '<details><summary>Nhật ký CLI</summary><pre>' + html(run.log) + '</pre></details>' : '')
  )
}
function patchPage() {
  const drift = rows().filter((r) => ['over-permission', 'under-permission'].includes(r.classification))
  if (!drift.length)
    return head('Khắc phục', 'Chưa có sai lệch được xác nhận trong lượt đang xem.') + emptyPatch()
  if (!drift.some((r) => r.relationId === selected)) selected = drift[0].relationId
  return (
    head('Đề xuất khắc phục', 'Theo quy tắc · Chỉ xem trước, không áp dụng lên cụm') +
    '<div class="split"><div>' +
    box(
      'Chính sách hiện tại',
      `<div class="pad"><label>Quan hệ cần xử lý<select id="target">${opts(Object.fromEntries(drift.map((r) => [r.relationId, r.relationId + ' · ' + labels[r.classification]])), selected)}</select></label>
 <label>NetworkPolicy YAML hoặc JSON<input type="file" data-upload="policy" accept=".yaml,.yml,.json"><textarea name="policy" placeholder="Dán chính sách Ingress hiện tại">${html(project.policy ? JSON.stringify(project.policy, null, 2) : '')}</textarea></label>
 ${btn('suggest', 'Đề xuất bản vá', 'patch', true)}${state.model ? btn('modelSuggest', 'Đề xuất bằng ' + html(state.model), 'patch') : ''}</div>`,
      'patch',
    ) +
    '</div><div>' +
    detail(false) +
    '</div></div><div id="proposal"></div>' +
    emptyPatch()
  )
}
function emptyPatch() {
  return '<div class="note">Cần đủ quan sát cho toàn TAM và chính sách Ingress cùng namespace. Dùng chính sách tại thời điểm đo. Đề xuất chỉ xử lý quan hệ được chọn. Bản vá cần được kiểm chứng riêng và có người duyệt.</div>'
}
async function propose(useModel = false) {
  $('#proposal').innerHTML = ''
  patchData = null
  const relation = selected
  const policy = $('[name=policy]').value
  const data = await api('patch', { useModel, run: run.meta.id, relation, policy })
  if (selected !== relation || $('[name=policy]').value !== policy)
    throw Error('Đầu vào đã thay đổi. Hãy tạo lại đề xuất cho quan hệ và chính sách đang hiển thị.')
  patchData = data
  const other = rows().filter(
    (r) => r.relationId !== relation && ['over-permission', 'under-permission'].includes(r.classification),
  )
  const warning = patchData.proposal.after.spec.ingress?.length
    ? ''
    : '<p class="note">Bản vá không còn quy tắc Ingress nào. Chính sách này sẽ không cấp quyền kết nối đến Pod đích. Kiểm tra kỹ các nguồn cần được phép và các chính sách khác cùng chọn Pod đó.</p>'
  const review = other.length
    ? '<p>Sai lệch khác trong lần đo ban đầu cần kiểm tra lại sau khi thử bản vá: ' +
      other.map((r) => html(r.relationId) + ' (' + html(labels[r.classification]) + ')').join(', ') + '.</p>'
    : ''
  $('#proposal').innerHTML = box(
    useModel ? 'Bản vá mô hình cục bộ · Chưa kiểm chứng' : 'Bản vá theo quy tắc · Chưa kiểm chứng',
    `<div class="pad"><p>Đề xuất cho ${html(relation)}${useModel ? ' từ ' + html(state.model) : ''}. Chưa áp dụng lên cụm. Kiểm tra lại toàn bộ TAM trước khi phê duyệt.</p>${warning}${review}<pre>${patchData.diff
      .split('\n')
      .map(
        (l) =>
          `<span class="${l.startsWith('+') ? 'ok' : l.startsWith('-') ? 'fail' : ''}">${html(l)}</span>`,
      )
      .join(
        '\n',
      )}</pre><div class="tools">${btn('patchYaml', 'Tải YAML', 'export')}${btn('patchJson', 'Tải đề xuất JSON', 'export')}</div></div>`,
    'patch',
  )
  $('#proposal').scrollIntoView({ block: 'nearest' })
}
function historyPage() {
  const item = (m) => when(m.time) + ' · ' + modes[m.mode] + ' · ' + verdict[m.code]
  return (
    head('Lịch sử', project.name + ' · ' + state.history.length + ' lượt kiểm thử') +
    (state.history.length > 1
      ? `<div class="tools"><select id="compare" aria-label="Lượt so sánh">${opts(Object.fromEntries(state.history.filter((m) => m.id !== run.meta.id).map((m) => [m.id, item(m)])), compareId)}</select>${btn('diff', 'So với lượt đang xem')}</div><div id="delta"></div>`
      : '') +
    box(
      'Chọn lượt để xem',
      state.history
        .map(
          (m) =>
            `<button class="item ${m.id === run?.meta.id ? 'active' : ''}" data-run="${m.id}">${icon('history')}${html(item(m))}<code class="right">${m.id.slice(0, 8)}</code></button>`,
        )
        .join('') || '<div class="empty">Chưa có lượt kiểm thử</div>',
      'history',
    )
  )
}
async function compare() {
  const other = await api('result', { run: $('#compare').value })
  if (!other.report?.relations || !run.report?.relations) throw Error('Hai lượt cần có báo cáo quan hệ.')
  if (other.report.tamSha256 !== run.report.tamSha256) throw Error('Hai lượt không cùng phiên bản TAM.')
  const prior = new Map(other.report.relations.map((r) => [r.relationId, r.classification]))
  const changes = rows().filter((r) => prior.get(r.relationId) !== r.classification)
  const counts = [other, run].map((x) => {
    const a = x.report.summary
    return [a.match, a['over-permission'], a['under-permission'], a.untested, a.inconclusive]
  })
  $('#delta').innerHTML = box(
    'Từ lượt được chọn → lượt đang xem',
    `<div class="wrap"><table><thead><tr><th>Lượt</th><th>Khớp</th><th>Thừa</th><th>Thiếu</th><th>Chưa đo</th><th>Chưa kết luận</th></tr></thead><tbody>${counts.map((a, i) => '<tr><td>' + (i ? 'Đang xem' : 'Đối chiếu') + '</td>' + a.map((n) => '<td>' + html(n) + '</td>').join('') + '</tr>').join('')}</tbody></table></div><div class="pad">${changes.map((r) => `<p>${html(r.relationId)} &nbsp; ${mark(prior.get(r.relationId))} → ${mark(r.classification)}</p>`).join('') || 'Phân loại từng quan hệ giống nhau.'}</div>`,
    'history',
  )
}
function helpPage() {
  return (
    head('Hướng dẫn', 'Quy trình kiểm thử NetworkPolicy') +
    box(
      'Bắt đầu',
      `<div class="pad">
 <h2>1. Chọn đầu vào</h2><p>Dùng Shop Demo để thử giao diện với dữ liệu minh họa. Trong Dự án, chọn mẫu để chạy hoặc tải từng tệp. Nếu chưa có TAM, chọn Từ manifest, đọc Deployment và Service, sau đó thêm từng quan hệ. OAM được tạo khi đo trên cụm. Mỗi dự án lưu riêng trên máy chạy Web UI.</p>
 <h2>2. Kiểm tra ý định</h2><p>Mở Ma trận TAM để xem nguồn, đích, cổng và quyền mong muốn. Lưu thành bản mới để giữ lịch sử. Chỉ dùng OAM thu thập cho cùng phiên bản TAM.</p>
 <h2>3. Lập kế hoạch và kiểm thử</h2><p>Chọn chiến lược trong Kiểm thử rồi lập kế hoạch. Trên cụm thật, khởi động bằng <code>netpolguard ui --live-config lab.yaml</code> với tệp tin cậy. Chọn dự án Kubernetes, chẩn đoán trước rồi xác nhận context.</p>
 <h2>4. Đọc kết quả</h2><p>Chọn một đường hoặc dòng trong bảng để xem bằng chứng. Mã 0 là đạt, 1 có sai lệch, 2 đầu vào lỗi, 3 chưa đủ bằng chứng hoặc quy trình chưa hoàn tất. Quan hệ chưa đo không được tính là khớp.</p>
 <h2>5. Rà soát bản vá</h2><p>Đối chiếu phần thay đổi YAML, kiểm thử lại toàn ma trận ở môi trường cô lập rồi mới xem xét phê duyệt.</p></div>`,
      'help',
    )
  )
}
document.addEventListener('click', (event) => {
  const target = event.target.closest('button,[data-rel]')
  if (target?.id === 'cancelLive' && liveTicket) {
    target.disabled = true
    api('cancel', { ticket: liveTicket }).catch(error)
    return
  }
  if (!target || busy) return
  wait(async () => {
    const ds = target.dataset,
      id = target.id
    if (ds.art)
      return download(
        ds.art,
        JSON.stringify(await api('artifact', { run: run.meta.id, file: ds.art }), null, 2),
      )
    if (ds.source) {
      guideSource = ds.source
      return show('projects')
    }
    if (ds.tam || ds.oam) {
      const code = ds.tam || ds.oam,
        data = await api('template', { code })
      if (ds.tam) return download(code + '-tam.yaml', (await api('yaml', { data: data.tam })).text)
      return download(code + '-oam.json', JSON.stringify(data.oam, null, 2))
    }
    if (ds.sample || ds.copy) {
      const code = ds.sample || ds.copy,
        data = await api('template', { code })
      if (ds.copy) return beginGuide(data, data.name + ' · bản sao')
      const saved = await api('save', { data })
      await savedRun(saved)
      return execute(data.oam ? 'test' : 'plan')
    }
    if (id === 'backSource') return show('projects')
    if (id === 'toEdit' || id === 'inventory') {
      guideStep = id === 'inventory' ? 1 : 2
      return show('tam')
    }
    if (id === 'review') {
      await checkInputs({ tam: draft })
      guideStep = 3
      return show('tam')
    }
    if (id === 'useContext') {
      $('#readContext').value = state.discovery.context
      return
    }
    if (id === 'discover')
      return beginGuide(
        {
          ...(await api('discover', {
            confirm: $('#readContext').value,
            namespaces: Array.from(document.querySelectorAll('.scopePick:checked'), (el) => el.value),
          })),
          fromCluster: true,
        },
        state.discovery.context.slice(0, 80),
      )
    if (ds.nav) return show(ds.nav)
    if (ds.clone) {
      await openProject(ds.clone)
      guideName = project.name.slice(0, 65) + ' · bản sao'
      return show('tam')
    }
    if (ds.project) return openProject(ds.project)
    if (ds.rel) {
      selected = ds.rel
      return show(page, false)
    }
    if (ds.run) {
      setRun(await api('result', { run: ds.run }))
      return show('results')
    }
    if (ds.delete != null) {
      draft.relations.splice(Number(ds.delete), 1)
      return show('tam', false)
    }
    if (['test', 'doctor', 'plan', 'validate'].includes(id)) return execute(id)
    if (id === 'goRun') show('run')
    if (id === 'inspect') show('results')
    if (id === 'goPatch') show('patch')
    if (id === 'batchJson') download('netpolguard-batch.json', JSON.stringify(state.batch, null, 2))
    if (id === 'json') download('report.json', JSON.stringify(run.report, null, 2))
    if (id === 'draft') {
      const files = Array.from($('#manifest').files)
      if (!files.length || files.reduce((n, f) => n + f.size, 0) > 1048576)
        throw Error('Chọn manifest có Deployment, tổng tối đa 1 MiB.')
      const manifests = (await Promise.all(files.map((f) => f.text()))).join('\n---\n')
      return beginGuide(await api('inventory', { manifests }), files[0].name.slice(0, 80))
    }
    if (id === 'add') {
      let i = draft.relations.length + 1
      while (draft.relations.some((r) => r.id === 'r' + i)) i++
      draft.relations.push({
        id: 'r' + i,
        source: draft.workloads[0].id,
        destination: draft.workloads.at(-1).id,
        port: singlePort(draft.workloads.at(-1).id, 'TCP'),
        protocol: 'TCP',
        expected: '',
      })
      show('tam', false)
      $('.edit tbody tr:last-child input').focus()
    }
    if (id === 'discard') {
      draft = structuredClone(guideInfo?.tam || project.tam)
      show('tam')
    }
    if (id === 'exportTam') download('tam.yaml', (await api('yaml', { data: draft })).text)
    if (id === 'prepareLive') {
      if ($('#attach').files.length) throw Error('Bỏ tệp OAM trước khi đo thật.')
      return savedRun(
        await api('prepare', {
          split: true,
          name: $('#version').value,
          tam: draft,
          confirm: state.discovery.context,
        }),
      )
    }
    if (id === 'saveTam') {
      const data = { name: $('#version').value, tam: draft, oam: await readOam($('#attach')) }
      await checkInputs(data)
      return savedRun(await api('save', { data }))
    }
    if (id === 'modelSuggest') return propose(true)
    if (id === 'suggest') await propose()
    if (id === 'patchYaml') download('candidate.yaml', patchData.yaml)
    if (id === 'patchJson') download('proposal.json', JSON.stringify(patchData.proposal, null, 2))
    if (id === 'diff') await compare()
  })
})
document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && e.target.dataset.rel)
    e.target.dispatchEvent(new MouseEvent('click', { bubbles: true }))
})
document.addEventListener('input', (e) => {
  const t = e.target
  if (t.id === 'search') {
    search = t.value
    $('#list').innerHTML = list()
  }
  if (t.dataset.key) {
    const { i, key } = t.dataset,
      r = draft.relations[i]
    r[key] = key === 'port' && t.value ? Number(t.value) : t.value
    if (['destination', 'protocol'].includes(key)) {
      r.port = singlePort(r.destination, r.protocol)
      $(`[data-i="${i}"][data-key=port]`).value = r.port
      $('#ports' + i).outerHTML = suggestions(r, i)
    }
    feedback()
  }
  if (t.closest('#new') && ['tam', 'oam'].includes(t.name)) inputCheck()
  if (t.id === 'version') guideName = t.value
  if (t.name === 'policy' && $('#proposal')) $('#proposal').innerHTML = ''
})
function singlePort(id, proto) {
  const ports = choicesFor(id).filter((p) => p[1] === proto)
  return ports.length === 1 ? ports[0][0] : ''
}
async function readOam(input) {
  const f = input?.files[0]
  if (!f) return
  if (f.size > 1048576) throw Error('Tệp vượt quá 1 MiB.')
  const text = await f.text()
  if (!text.trim()) throw Error('OAM trống.')
  return text
}
document.addEventListener('change', async (e) => {
  const t = e.target
  if (t.id === 'attach' || t.id === 'replay') {
    const review = t.id === 'attach',
      button = $(review ? '#saveTam' : '#test'),
      output = $(review ? '#checkOam' : '#log'),
      file = t.files[0]
    button.disabled = true
    try {
      const oam = await readOam(t)
      await checkInputs({ tam: review ? draft : project.tam, oam })
      if (file !== t.files[0]) return
      output.textContent = oam ? '✓ OAM tương thích với TAM.' : 'Chưa chọn OAM riêng.'
      button.disabled = !review && !oam && !project.oam
    } catch (e) {
      if (file === t.files[0]) output.textContent = e.message
    }
  }
  if (t.id === 'mode') {
    mode = t.value
    planLog = ''
    show('run')
  }
  if (t.id === 'filter') {
    filter = t.value
    $('#list').innerHTML = list()
  }
  if (t.id === 'target') {
    selected = t.value
    const policy = $('[name=policy]').value
    show('patch', false)
    $('[name=policy]').value = policy
  }
  if (t.dataset.upload && t.files[0]) {
    const box = $('[name=' + t.dataset.upload + ']')
    const file = t.files[0]
    box.value = ''
    if (['tam', 'oam'].includes(t.dataset.upload)) {
      ++tick
      clearTimeout(validationTimer)
      $('#new [type=submit]').disabled = true
    }
    if (file.size > 1048576 || !file.size) return error(Error('Chọn tệp có nội dung, tối đa 1 MiB.'))
    const content = await file.text()
    if (file !== t.files[0]) return
    box.value = content
    box.dispatchEvent(new Event('input', { bubbles: true }))
  }
})
document.addEventListener('submit', (e) => {
  e.preventDefault()
  if (e.target.id === 'new')
    wait(async () => {
      const data = Object.fromEntries(new FormData(e.target))
      const saved = await api('save', { data })
      await savedRun(saved)
    })
})
wait(() => openProject('demo'))
