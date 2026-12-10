"""Export review inputs separately from candidate labels; no approval is inferred."""
import hashlib
import json
from pathlib import Path

from netpolguard.experiments.runner import compile_mutant, validate_bundle


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def prepare(source, output):
    applications = ('teastore', 'online-boutique')
    bundles = {app: validate_bundle(source / app) for app in applications}
    output.mkdir(parents=True, exist_ok=False)
    for app, data in bundles.items():
        folder = output / 'inputs' / app
        folder.mkdir(parents=True)
        # Explicit allowlist: never export cases.json, candidate provenance or OAM.
        for name in ('app', 'baseline', 'control-policies', 'tam', 'controls'):
            (folder / (name + '.json')).write_bytes((source / app / (name + '.json')).read_bytes())
        answers = []
        for index, case in enumerate(data['cases'], 1):
            anonymous = f'case-{index:02d}'
            after = compile_mutant(data['baseline']['items'], data['tam'], case, data['profile']['namespace'])
            write(folder / anonymous / 'after.json', {'apiVersion': 'v1', 'kind': 'List', 'items': after})
            answers.append({'caseId': anonymous, 'originalCaseId': case['id'], 'expected': case['expected'],
                            'rationale': case.get('rationale'), 'review': case['review']})
        input_hashes = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(folder.rglob('*.json'))}
        write(folder / 'input-hashes.json', input_hashes)
        for slot in ('slot-1', 'slot-2'):
            write(output / 'forms' / slot / (app + '.json'), {
                'application': app, 'reviewer': None, 'reviewedAt': None,
                'priorExposureToCandidateLabels': None,
                'inputManifestSha256': hashlib.sha256((folder / 'input-hashes.json').read_bytes()).hexdigest(),
                'baselineMatchesIntent': None, 'baselineReasoning': None,
                'cases': [{'caseId': a['caseId'], 'apiValid': None, 'category': None,
                           'independentLabels': {r['id']: None for r in data['tam']['relations']},
                           'reasoning': None, 'uncertainties': None} for a in answers],
                'decision': 'pending', 'evaluationEligible': False})
        write(output / 'candidate-labels' / (app + '.json'), {
            'sourceBundleManifestSha256': hashlib.sha256((source / app / 'bundle-hashes.json').read_bytes()).hexdigest(),
            'cases': answers})
    (output / 'README.md').write_text(
        '# Gói rà soát nhãn ứng viên\n\n'
        'Chỉ gửi `inputs/` và một bộ phiếu `forms/slot-1` hoặc `forms/slot-2` cho mỗi người. '
        'Giữ `candidate-labels/` riêng đến khi nhận cả hai bản lập luận. Không gửi cả thư mục này.\n\n'
        'Kiểm tra mã băm đầu vào; tự xét baseline, chính sách đối chứng và cấu hình sau từng ca. '
        'Điền mọi quan hệ TAM: match, over-permission hoặc under-permission; '
        'nếu chưa xác định được, giữ null và ghi lý do. Xét cả ingress và egress; '
        'không suy deny cho ngoài TAM. Ca API không hợp lệ phải ghi lý do, không gán nhãn kết nối.\n\n'
        'Ghi người thực hiện, thời gian, lập luận và việc từng xem nhãn ứng viên. '
        'Lưu câu trả lời vào thư mục mới, không sửa phiếu gốc. Sau hai bản trả lời mới đối chiếu '
        'nhãn và ghi cách giải quyết bất đồng; không dùng detector làm trọng tài. '
        'TAM có expected allow/deny là ý định cần cung cấp, khác với nhãn sai lệch được giữ riêng.\n\n'
        'Tách thư mục không phải kiểm soát truy cập hay bảo đảm độc lập. '
        'Đây là phiếu trống, chưa có rà soát thực tế, chưa chạy runtime, chưa duyệt dùng cho đánh giá chính.\n',
        encoding='utf-8')
    write(output / 'artifact-hashes.json', {p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
          for p in sorted(output.rglob('*')) if p.is_file()})


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    prepare(args.source, args.output)
