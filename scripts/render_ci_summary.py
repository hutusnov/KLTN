"""Render reviewer-facing CI evidence; never replace the runtime gate decision."""
import argparse
from datetime import datetime
import html
import json
import os
from pathlib import Path

try:
    from scripts.run_s2_lab import EXPECTED, assess_case, assess_restore
except ModuleNotFoundError:
    from run_s2_lab import EXPECTED, assess_case, assess_restore


def read(path):
    try:
        value = json.loads(path.read_text(encoding='utf-8-sig'))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def cell(value):
    return html.escape(str(value), quote=True).replace('|', '&#124;').replace('\n', ' ').replace('\r', ' ').replace('`', '&#96;')


def objects(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def elapsed(start, finish):
    try:
        seconds = (datetime.fromisoformat(finish) - datetime.fromisoformat(start)).total_seconds()
        return round(seconds, 3) if seconds >= 0 else None
    except (ValueError, TypeError):
        return None


def cluster_timing(data):
    """Read only complete ordered monotonic markers from the same bootstrap run."""
    start, kind, ready = (data.get(k) for k in ('startNs', 'kindEndNs', 'readyEndNs'))
    if not (all(type(v) is int and 0 < v < 2**63 for v in (start, kind, ready))
            and start < kind < ready):
        return None
    return {'kindSeconds': round((kind - start) / 1e9, 3),
            'ciliumAndReadinessSeconds': round((ready - kind) / 1e9, 3),
            'clusterCreationSeconds': round((ready - start) / 1e9, 3)}


def build(evidence, mode):
    runtime = evidence / 'evidence' / 'runtime'
    verification = read(runtime / 'verification.json')
    steps = {str(s.get('step')): s for s in objects(verification.get('steps'))}
    pr = read(evidence / 'pr-source.json')
    scope = pr.get('fixtureScope') if pr.get('suite') == 'regression' else None
    cases = []
    for case in EXPECTED:
        step = steps.get('probe-' + case, {})
        report_path = runtime / case / 'report.json'
        report = read(report_path)
        check = assess_case(case, step.get('exitCode'), report_path)
        deviations = []
        for relation in objects(report.get('relations')):
            if relation.get('classification') == 'match':
                continue
            probes = objects(relation.get('probes'))
            deviations.append({k: relation.get(k, '?') for k in
                               ('relationId', 'source', 'destination', 'port', 'protocol', 'expected', 'classification')})
            deviations[-1]['observed'] = sorted({str(p.get('observed', '?')) for p in probes})
            deviations[-1]['reasons'] = sorted({str(p.get('reason', '?')) for p in probes})
        cases.append({'case': case, 'accepted': check['passed'], 'error': check.get('error'),
                      'exitCode': step.get('exitCode'), 'summary': report.get('summary') if isinstance(report.get('summary'), dict) else {},
                      'durationSeconds': elapsed(step.get('startedAt'), step.get('finishedAt')),
                      'deviations': deviations})
    restored = verification.get('baselineRestoreSucceeded') is True
    legacy = (mode == "historical-replay" and "restoreCheck" not in verification
              and "probe-restored" not in steps and not verification.get("restoredBaselineProbed"))
    order = [s.get('step') for s in objects(verification.get('steps'))]
    required = ['probe-' + case for case in EXPECTED] + ['restore-baseline', 'probe-restored']
    confirmed = ([s for s in order if s in required] == required and restored and verification.get("restoredBaselineProbed") is True
                 and steps.get("restore-baseline", {}).get("exitCode") == 0
                 and assess_restore(runtime, steps.get("probe-restored", {}).get("exitCode"))["passed"])
    accepted = ((legacy or confirmed) and verification.get('passed') is True and verification.get('exitCode') == 0
                and verification.get('failure') is None and restored and all(c['accepted'] for c in cases))
    return {'fixtureScope': scope, 'renderMode': mode, 'suiteAccepted': accepted,
            'source': read(evidence / 'source.json'), 'export': read(evidence / 'export-verified.json'),
            'clusterTiming': cluster_timing(read(runtime.parent / 'bootstrap/cluster-timing.json')),
            'durationSeconds': elapsed(verification.get('startedAt'), verification.get('timeUTC')),
            'baselineRestored': restored, 'restoredConnectivityConfirmed': confirmed,
            'restoredBaselineProbed': verification.get('restoredBaselineProbed') is True,
            'failure': verification.get('failure') or read(evidence / 'failure.json').get('error'),
            'cases': cases}


LABELS = {'match': 'So khớp', 'under-permission': 'Thiếu quyền', 'over-permission': 'Thừa quyền',
          'untested': 'Chưa kiểm tra', 'inconclusive': 'Chưa kết luận'}


def markdown(summary):
    lines = ['# NetPolGuard — kết quả kiểm thử CI', '']
    if summary['renderMode'] == 'historical-replay':
        lines += ['**Đọc lại bằng chứng đã lưu; không chạy thăm dò hoặc tạo lab mới.**', '']
    lines += ['Phạm vi kiểm thử là bộ ca trong `examples/runtime`. Kết quả không xác nhận '
              'các chính sách của ứng dụng khác trong PR.', '']
    scope = summary.get('fixtureScope')
    if isinstance(scope, dict) and isinstance(scope.get('changedFromBase'), list):
        names = scope['changedFromBase']
        lines += [('Đầu vào khác với commit nhánh đích gồm ' + ', '.join(cell(n) for n in names) + '.'
                   if names else 'Bảy tệp đầu vào giống commit nhánh đích.'), '']
    timing = summary.get('clusterTiming')
    if timing:
        lines += [f"Dựng cụm đến khi nút sẵn sàng mất {timing['clusterCreationSeconds']} giây "
                  f"(kind {timing['kindSeconds']} giây, chuẩn bị Cilium và chờ nút "
                  f"{timing['ciliumAndReadinessSeconds']} giây).", '']
    else:
        lines += ['Chưa đủ mốc thời gian để tính thời gian dựng cụm.', '']
    lines += ['Kết quả bộ kiểm thử: **' + ('ĐẠT KỲ VỌNG' if summary['suiteAccepted'] else 'KHÔNG ĐẠT / THIẾU BẰNG CHỨNG') + '**.',
              '', 'Các ca chặn sai và mở thừa là lỗi được tạo có chủ đích. Bộ kiểm thử đạt khi nhận diện đúng lỗi; '
              'điều đó không có nghĩa mọi chính sách đều phù hợp TAM.', '',
              f"Mã nguồn: `{cell(summary['source'].get('commit', 'chưa có'))}`. "
              f"Thời gian bộ kiểm thử: {cell(summary['durationSeconds'])} giây (gồm kiểm tra sẵn sàng và khôi phục).", '',
              '| Ca | Đối chiếu kỳ vọng | Mã thoát | So khớp | Thừa quyền | Thiếu quyền | Chưa kiểm tra / chưa kết luận | Số probe / lần thử | Thời gian ca (s) |',
              '|---|---|---|---|---|---|---|---|---|']
    for case in summary['cases']:
        s = case['summary']
        values = [case['case'], 'Đạt' if case['accepted'] else 'Không đạt', case['exitCode'],
                  s.get('match', '?'), s.get('over-permission', '?'), s.get('under-permission', '?'),
                  f"{s.get('untested', '?')} / {s.get('inconclusive', '?')}",
                  f"{s.get('plannedProbes', '?')} / {s.get('attemptCount', '?')}", case['durationSeconds']]
        lines.append('| ' + ' | '.join(cell(v) for v in values) + ' |')
    lines += ['', '## Quan hệ cần chú ý', '',
              '| Ca | Quan hệ | Nguồn → đích | Cổng/giao thức | TAM | Quan sát | Phân loại | Lý do |',
              '|---|---|---|---|---|---|---|---|']
    for case in summary['cases']:
        for r in case['deviations']:
            values = [case['case'], r['relationId'], f"{r['source']} → {r['destination']}",
                      f"{r['port']}/{r['protocol']}", r['expected'], ', '.join(r['observed']) or 'chưa có',
                      LABELS.get(r['classification'], r['classification']), ', '.join(r['reasons']) or 'chưa có']
            lines.append('| ' + ' | '.join(cell(v) for v in values) + ' |')
    lines += ['', f"Khôi phục chính sách nền: {'thành công' if summary['baselineRestored'] else 'chưa xác nhận'}. "
              f"Thăm dò lại sau khôi phục: {'có' if summary['restoredBaselineProbed'] else 'không'}."]
    lines.append("Kết nối sau khôi phục " + ("khớp toàn bộ TAM." if summary["restoredConnectivityConfirmed"]
                                              else "chưa được xác nhận."))
    if summary['failure']:
        lines += ['', 'Lỗi thực thi: ' + cell(summary['failure'])]
    lines += ['', '## Bằng chứng', '',
              '- `evidence/runtime/<ca>/`: TAM, OAM, báo cáo và nhật ký thăm dò.',
              '- `evidence/runtime/verification.json`: kết luận theo từng ca và nhật ký điều phối.']
    if summary['source'].get('environment') == 'kind-local':
        lines += ['- `commit.txt` ghi phiên bản mã nguồn. Xem `kind.yaml` để kiểm tra cấu hình cụm.',
                  '- `evidence/bootstrap/cluster-timing.json` ghi các mốc dựng cụm.',
                  '- Xem bước Record status and remove cluster trong GitHub Actions để xác nhận thu hồi.']
    else:
        lines += ['- `source.json`, `source.tar.gz` ghi mã commit, bản nguồn và mã băm.',
                  '- `export-verified.json` ghi mã băm bản xuất. Biên nhận thu hồi nằm trong gói `aws-cleanup-*`.']
    lines += ['', 'Phạm vi gồm ba ca chức năng trên cụm nhỏ. Kết quả ứng dụng đánh giá được báo cáo riêng.', '']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--output', required=True, help='New output directory')
    parser.add_argument('--mode', choices=['runtime', 'historical-replay'], required=True)
    args = parser.parse_args(argv)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    summary = build(Path(args.evidence), args.mode)
    report = markdown(summary)
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'summary.md').write_text(report, encoding='utf-8')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as stream:
            stream.write(report)
    # This command renders evidence. The runtime command remains the CI gate.
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
