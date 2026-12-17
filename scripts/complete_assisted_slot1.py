"""Produce disclosed, non-independent draft answers without signing for a person."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('candidates', ROOT / 'scripts/prepare_extended_candidates.py')
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)

REASONS = {
    'peer-mismatch': 'Nguồn ứng dụng mang nhãn ứng dụng thật, không khớp nonexistent; grant vào đích không còn áp dụng cho nguồn này.',
    'extra-peer': 'Thêm peer npg-outsider vào cùng rule cấp quyền tại cổng đích; outsider được phép dù TAM yêu cầu từ chối.',
    'equivalent-peer': 'Lặp lại peer đã có trong danh sách lựa chọn không làm tăng tập nguồn được phép; quyền trên TAM giữ nguyên.',
    'port-mismatch': 'Grant chuyển sang cổng khác; cổng TCP trong TAM không còn được rule này cấp quyền.',
    'protocol-mismatch': 'Grant đổi TCP sang UDP; quan hệ đang xét là TCP nên không còn khớp. Không kết luận về khả năng kiểm thử UDP.',
    'missing-rule': 'Danh sách ingress của policy đích rỗng; đích vẫn bị cô lập ingress nhưng không còn grant cho nguồn ứng dụng.',
    'extra-open-rule': 'Thêm rule ingress rỗng, cấp quyền không giới hạn nguồn/cổng trong chiều ingress; outsider tới cổng khai báo trở thành thừa quyền.',
    'target-mismatch': 'Policy ứng dụng không còn chọn đích. Policy witness vẫn chọn đích và giữ cô lập ingress, chỉ cấp cho witness; nguồn ứng dụng mất quyền.',
    'missing-app-policy': 'Xóa policy ứng dụng nhưng giữ policy witness chọn đích. Vì vậy không trở thành mở toàn bộ: nguồn ứng dụng vẫn bị từ chối.',
}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def complete(packet, output, *, slot='slot-1'):
    if slot not in ('slot-1', 'slot-2'):
        raise ValueError('Unknown review slot')
    # Verify the packet bytes before deriving answers from snapshots.
    for name, expected in read(packet / 'artifact-hashes.json').items():
        if hashlib.sha256((packet / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Packet digest mismatch: ' + name)
    output.mkdir(parents=True, exist_ok=False)
    summary = []
    for app in ('teastore', 'online-boutique'):
        inputs = packet / 'inputs' / app
        form = read(packet / 'forms' / slot / (app + '.json'))
        if hashlib.sha256((inputs / 'input-hashes.json').read_bytes()).hexdigest() != form['inputManifestSha256']:
            raise ValueError('Form/input mismatch')
        data = {name: read(inputs / (name + '.json')) for name in ('app', 'baseline', 'control-policies', 'tam')}
        data['profile'] = {'namespace': data['tam']['workloads'][0]['namespace']}
        baseline = model.reference_labels(data, data['baseline']['items'])
        form.update(reviewMode='assisted-non-independent-draft', reviewSlot=slot, reviewer=None, reviewedAt=None,
                    preparedAt=datetime.now(timezone.utc).isoformat(),
                    humanConfirmationRequired=True,
                    priorExposureToCandidateLabels='Đã xem nhãn ứng viên và lời giải mẫu; bản điền có hỗ trợ, không phải rà soát mù.',
                    baselineMatchesIntent=all(v == 'match' for v in baseline.values()),
                    baselineReasoning='Kiểm tra tĩnh đủ mọi quan hệ TAM: policy ứng dụng cấp cho nguồn ứng dụng ở cổng khai báo; outsider không khớp. Policy witness chỉ cấp cho witness; không có hạn chế egress trong bundle. Không xác nhận readiness, listener hoặc connectivity runtime.',
                    labelFieldNotice='independentLabels giữ tên trường của mẫu, nhưng các giá trị trong bản này KHÔNG độc lập.',
                    decision='pending', evaluationEligible=False)
        candidate = {c['caseId']: c for c in read(packet / 'candidate-labels' / (app + '.json'))['cases']}
        for case in form['cases']:
            policies = read(inputs / case['caseId'] / 'after.json')['items']
            labels = model.reference_labels(data, policies)
            original = candidate[case['caseId']]['originalCaseId']
            counts = {label: list(labels.values()).count(label) for label in ('match', 'over-permission', 'under-permission')}
            affected = [r['id'] for r in data['tam']['relations'] if labels[r['id']] != 'match']
            case.update(apiValid=True, apiValidityBasis='Nhận định cấu trúc trong tập tính năng được mô hình hỗ trợ; chưa API dry-run.',
                        category='valid-changing' if affected else 'equivalent-on-F', independentLabels=labels,
                        reasoning=REASONS[original] + ' Xét hợp các policy còn lại, gồm witness và sentinel. Các đích khác giữ nguyên cấu hình; baseline được kiểm tra riêng trên toàn TAM.',
                        uncertainties='Chưa xác nhận trên API server hoặc runtime của cohort này. Đã biết nhãn; chưa có người ký rà soát.',
                        relationChecks=[dict(r, derivedPolicyResult=(r['expected'] if labels[r['id']] == 'match' else 'deny' if r['expected'] == 'allow' else 'allow'),
                                             classification=labels[r['id']]) for r in data['tam']['relations']])
            summary.append({'application': app, 'caseId': case['caseId'], 'mutation': original,
                            'affected': affected, **counts,
                            'candidateAgreement': labels == candidate[case['caseId']]['expected']['labels']})
        save(output / (app + '.json'), form)
    save(output / 'summary.json', {'reviewMode': 'assisted-non-independent-draft', 'reviewSlot': slot, 'runtimeExecuted': False,
                                  'humanReviewerCount': 0, 'evaluationEligible': False, 'cases': summary})
    return summary


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--slot', choices=('slot-1', 'slot-2'), default='slot-1')
    args = parser.parse_args()
    rows = complete(args.packet, args.output, slot=args.slot)
    print(json.dumps({'cases': len(rows), 'candidateAgreement': sum(r['candidateAgreement'] for r in rows),
                      'humanReviewerCount': 0, 'runtimeExecuted': False}))
