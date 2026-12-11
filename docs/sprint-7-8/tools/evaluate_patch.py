"""Read-only research audit of verifier artifacts; never applies a policy.

Input: manifest with attempts containing id, caseId, method, evidenceKind,
independentReview, and a verificationDir relative to --root. Missing artifacts
are not passes. Development/unit records never enter main-evaluation metrics.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from netpolguard.remediation.core import validate_proposal
from netpolguard.remediation.verify import qualified


def audit(attempt, root):
    result = {k: attempt.get(k) for k in
              ('id', 'caseId', 'method', 'evidenceKind', 'independentReview')}
    result.update(status='unverified', checks={}, errors=[], hashes={}, mainEligible=False)
    def read(name):
        path = (folder / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Artifact path escapes root')
        raw = path.read_bytes()
        result['hashes'][name] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    try:
        root = Path(root).resolve()
        folder = (root / attempt['verificationDir']).resolve()
        if not folder.is_relative_to(root):
            raise ValueError('Verification directory escapes root')
        tam, proposal, verification = [read(p) for p in
            ('tam.json', 'proposal.json', 'verification.json')]
        validate_proposal(proposal, tam)
        checks = result['checks']
        checks['proposalValid'] = True
        checks['methodMatches'] = proposal.get('method') == attempt['method']
        checks['candidateBound'] = verification.get('candidateSha256') == proposal['afterSha256']
        target = proposal['targetRelationId']
        checks['targetBound'] = verification.get('targetRelationId') == target
        ids = {r['id'] for r in tam['relations']}
        reports = {phase: read(phase + '/report.json') for phase in ('before', 'after')}
        maps = {}
        for phase, report in reports.items():
            rows = report.get('relations', [])
            mapping = {r['relationId']: r['classification'] for r in rows}
            maps[phase] = mapping
            checks[phase + 'Complete'] = (qualified(report) and len(rows) == len(ids)
                and set(mapping) == ids and report['summary']['totalRelations'] == len(ids)
                and all(v in ('match', 'under-permission', 'over-permission') for v in mapping.values()))
        before, after = maps['before'], maps['after']
        checks['driftReproduced'] = before.get(target) == proposal['targetClassification']
        checks['targetFixed'] = after.get(target) == 'match'
        checks['noNewDrift'] = all(after.get(k) == 'match' for k, v in before.items() if v == 'match')
        checks['allIntentRestored'] = set(after) == ids and all(v == 'match' for v in after.values())
        checks['apiAccepted'] = verification.get('apiAccepted') is True
        checks['configurationRestored'] = verification.get('restored') is True
        checks['verifierAccepted'] = verification.get('accepted') is True
        checks['verifierComplete'] = verification.get('completeEvidence') is True
        checks['humanGate'] = verification.get('humanReviewRequired') is True
        result['restoredStateProbed'] = verification.get('restoredStateProbed') is True
        result['status'] = 'accepted-artifacts' if all(checks.values()) else 'rejected-artifacts'
        # This is an artifact consistency audit, not independent raw-network certification.
        result['mainEligible'] = (attempt.get('evidenceKind') == 'independent-runtime'
            and attempt.get('independentReview') is True
            and bool(attempt.get('reviewArtifact')))
        if result['mainEligible']:
            review_path = (root / attempt['reviewArtifact']).resolve()
            if not review_path.is_relative_to(root) or not review_path.is_file():
                raise ValueError('Missing independent review artifact')
            result['hashes']['reviewArtifact'] = hashlib.sha256(review_path.read_bytes()).hexdigest()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result.update(status='unverified', mainEligible=False)
        result['errors'].append(str(exc))
    return result


def summarize(rows):
    groups = {}
    for method in sorted({r['method'] for r in rows}):
        group = [r for r in rows if r['method'] == method]
        eligible = [r for r in group if r['mainEligible']]
        accepted = sum(r['status'] == 'accepted-artifacts' for r in eligible)
        groups[method] = {'records': len(group), 'statuses': dict(Counter(r['status'] for r in group)),
            'mainEvaluable': len(eligible), 'mainAccepted': accepted,
            'conditionalAcceptedRate': accepted / len(eligible) if eligible else None,
            'note': 'Conditional on supplied review and complete files; not end-to-end success rate.'}
    return groups


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    manifest = json.loads(a.manifest.read_text(encoding='utf-8'))
    attempts = manifest['attempts']
    keys = [(r['caseId'], r['method']) for r in attempts]
    if len(keys) != len(set(keys)) or len({r['id'] for r in attempts}) != len(attempts):
        raise ValueError('Duplicate attempt or case/method: retain retries separately, not as new cases')
    if any(r['method'] not in ('rule-based', 'model-import') for r in attempts):
        raise ValueError('Unsupported method')
    rows = [audit(r, a.root) for r in attempts]
    a.output.mkdir(parents=True, exist_ok=False)
    result = {'createdAt': datetime.now(timezone.utc).isoformat(), 'runtimeExecuted': False,
        'scope': 'artifact-consistency-audit', 'manifestSha256': hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
        'rows': rows, 'metrics': summarize(rows)}
    (a.output / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(a.output), 'statuses': dict(Counter(r['status'] for r in rows))}))
    return 0 if rows and all(r['status'] == 'accepted-artifacts' for r in rows) else 2


if __name__ == '__main__':
    raise SystemExit(main())
