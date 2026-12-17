"""Run two real remediation cases on an explicitly selected disposable cluster."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import shutil

try:
    from scripts.run_s2_lab import assess_case
except ModuleNotFoundError:
    from run_s2_lab import assess_case


def review_text(proposal, result, tam, relation):
    """Render the isolated verifier's decision without issuing a PR status."""
    from difflib import unified_diff
    import yaml
    from netpolguard.remediation.core import validate_proposal, require

    before, after = validate_proposal(proposal, tam)
    require(proposal['targetRelationId'] == relation, 'Unexpected review target')
    require(result.get('candidateSha256') == proposal['afterSha256']
            and result.get('targetRelationId') == relation, 'Verification binding mismatch')
    def lines(policy):
        return yaml.safe_dump(policy, allow_unicode=True, sort_keys=True).splitlines(True)
    diff = ''.join(unified_diff(lines(before), lines(after), 'before.yaml', 'after.yaml'))
    fields = [('apiAccepted', 'API tiếp nhận'), ('targetFixed', 'Đã sửa sai lệch'),
              ('completeEvidence', 'Đủ quan sát'), ('allIntentRestored', 'Khớp toàn bộ TAM'),
              ('restored', 'Đã hoàn nguyên chính sách'), ('restoredStateProbed', 'Đã đo lại'),
              ('restoredStateMatches', 'Khôi phục đúng trạng thái ban đầu')]
    checks = [f"{label}: " + ('Có' if result.get(key) is True else 'Chưa xác nhận')
              for key, label in fields]
    verified = (result.get('accepted') is True and result.get('status') == 'verified-suggestion'
                and result.get('exitCode') == 0 and result.get('newDrift') == []
                and all(result.get(key) is True for key, _ in fields))
    return '\n'.join([
        'Đề xuất trong môi trường thử nghiệm. Cần người duyệt. Không tự động áp dụng.',
        f"Quan hệ: {relation} ({proposal['targetClassification']})",
        f"Phương pháp: {proposal['method']}",
        f"SHA-256: {proposal['afterSha256']}",
        'Kết quả: ' + ('Đã xác minh' if verified else 'Chưa xác minh thành công'),
        *checks, 'Sai lệch mới: ' + json.dumps(result.get('newDrift'), ensure_ascii=False),
        '', 'Giải thích của bên đề xuất (dữ liệu đầu vào):',
        json.dumps(proposal['explanation'], ensure_ascii=False), '', diff])


def copy_reviewed_proposal(root, case, relation, destination, tam_path):
    from netpolguard.documents import load_document
    from netpolguard.remediation.core import validate_proposal, policy, digest, require
    folder = Path(root) / case
    proposal = load_document(folder / 'proposal.json')
    _, after = validate_proposal(proposal, load_document(tam_path))
    require(proposal['targetRelationId'] == relation, 'Wrong target relation')
    generation = load_document(folder / 'generation.json')
    provenance = proposal.get('provenance', {})
    require(proposal['method'] == 'model-import' and provenance.get('provider') == 'ollama-local'
            and generation.get('status') == 'prepared-unverified' and generation.get('modelInvoked') is True
            and generation.get('requestedModel') == provenance.get('model')
            and generation.get('modelDigest') == provenance.get('digest'), 'Invalid model provenance')
    raw = load_document(folder / 'raw-response.json')
    response = json.loads(raw['message']['content'])
    require(digest(policy(response['policy'])) == digest(after), 'Proposal differs from model response')
    destination.mkdir(parents=True, exist_ok=False)
    for name in ('proposal.json', 'generation.json', 'raw-response.json', 'inference-request.json'):
        shutil.copyfile(folder / name, destination / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('context', 'kubeconfig', 'output'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--proposals', help='Reviewed frozen model proposals; no model is called in this lab')
    args = parser.parse_args()
    out = Path(args.output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    kube = ['kubectl', '--context', args.context, '--kubeconfig', args.kubeconfig, '--request-timeout=30s']
    fixture = out / 'fixture'
    report = {'passed': False, 'cases': [], 'namespaceDeleted': False}
    def run(command, name, allowed=(0,)):
        p = subprocess.run(command, capture_output=True, text=True, timeout=900)
        (out / (name + '.txt')).write_text(p.stdout + p.stderr, encoding='utf-8')
        if p.returncode not in allowed:
            raise RuntimeError(name + ' failed: ' + str(p.returncode))
        return p.returncode
    try:
        run([sys.executable, 'scripts/prepare_remediation_fixture.py', '--namespace',
             'npg-remediation-runtime', '--output', str(fixture)], 'prepare')
        for name in ('app.yaml', 'controls-app.yaml'):
            run(kube + ['apply', '-f', str(fixture / name)], 'apply-' + name)
        run(kube + ['rollout', 'status', 'deployment', '-n', 'npg-remediation-runtime', '--timeout=180s'], 'ready')
        common = ['--tam', str(fixture / 'tam.yaml')]
        runtime = ['--context', args.context, '--kubeconfig', args.kubeconfig,
                   '--controls', str(fixture / 'controls.json')]
        for case, relation in (('blocked', 'frontend-to-api'), ('open', 'outsider-to-api')):
            run(kube + ['apply', '-f', str(fixture / (case + '.yaml'))], 'apply-' + case)
            proposal = out / (case + '-proposal')
            if args.proposals:
                copy_reviewed_proposal(args.proposals, case, relation, proposal, fixture / 'tam.yaml')
            else:
                observed = out / (case + '-observed')
                code = run([sys.executable, '-m', 'netpolguard', 'probe'] + common + runtime +
                           ['--strategy', 'full-matrix', '--attempts', '3', '--output', str(observed)],
                           'observe-' + case, (1,))
                if not assess_case(case, code, observed / 'report.json')['passed']:
                    raise RuntimeError('Unexpected initial drift: ' + case)
                run([sys.executable, '-m', 'netpolguard.remediation', 'rule'] + common +
                    ['--oam', str(observed / 'oam.json'), '--policy', str(fixture / (case + '.yaml')),
                     '--relation', relation, '--output', str(proposal)], 'propose-' + case)
            verified = out / (case + '-verified')
            try:
                run([sys.executable, '-m', 'netpolguard.remediation', 'verify'] + common + runtime +
                    ['--proposal', str(proposal / 'proposal.json'), '--output', str(verified)], 'verify-' + case)
            finally:
                # A presentation failure must not change the verifier's decision.
                try:
                    from netpolguard.documents import load_document
                    text = review_text(load_document(proposal / 'proposal.json'),
                                       load_document(verified / 'verification.json'),
                                       load_document(fixture / 'tam.yaml'), relation)
                    with (out / (case + '-review.txt')).open('x', encoding='utf-8') as review:
                        review.write(text)
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
                    report.setdefault('reviewErrors', {})[case] = str(exc)
            result = json.loads((verified / 'verification.json').read_text())
            report['cases'].append({'case': case, 'accepted': result['accepted'], 'restored': result['restored']})
        report['passed'] = len(report['cases']) == 2 and all(c['accepted'] and c['restored'] for c in report['cases'])
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        report['error'] = str(exc)
    finally:
        try:
            run(kube + ['delete', 'namespace', 'npg-remediation-runtime', '--ignore-not-found', '--timeout=90s'], 'delete-namespace')
            report['namespaceDeleted'] = True
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
            report['cleanupError'] = str(exc)
        report['passed'] = report['passed'] and report['namespaceDeleted']
        (out / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
