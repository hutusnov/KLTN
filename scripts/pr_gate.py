"""Bind a manually approved AWS run to an immutable same-repository PR head."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request

try:
    from scripts.render_ci_summary import build, read
except ModuleNotFoundError:
    from render_ci_summary import build, read

CONTEXT = 'NetPolGuard / AWS PR gate'


def api(path, payload=None):
    repository = os.environ['GITHUB_REPOSITORY']
    request = urllib.request.Request('https://api.github.com/repos/' + repository + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def validate(pr, repository, expected_sha):
    if not re.fullmatch(r'[0-9a-f]{40}', expected_sha):
        raise ValueError('Expected a complete lowercase commit SHA')
    if pr.get('state') != 'open' or pr.get('base', {}).get('ref') != 'main':
        raise ValueError('PR must be open and target main')
    if pr.get('head', {}).get('repo', {}).get('full_name') != repository:
        raise ValueError('Fork PRs are not permitted to use the AWS lab')
    if pr['head'].get('sha') != expected_sha:
        raise ValueError('PR head changed; review and request its new SHA')


def status(sha, state, message):
    return api('/statuses/' + sha, {'state': state, 'context': CONTEXT,
        'description': message, 'target_url': os.environ['GITHUB_SERVER_URL'] + '/' +
        os.environ['GITHUB_REPOSITORY'] + '/actions/runs/' + os.environ['GITHUB_RUN_ID']})


def prepare(number, sha, output):
    if number < 1:
        raise ValueError('Invalid PR number')
    pr = api('/pulls/' + str(number))
    validate(pr, os.environ['GITHUB_REPOSITORY'], sha)
    subprocess.run(['git', 'fetch', '--no-tags', 'origin', f'refs/pull/{number}/head'], check=True, timeout=120)
    fetched = subprocess.check_output(['git', 'rev-parse', 'FETCH_HEAD'], text=True).strip()
    if fetched != sha:
        raise ValueError('Fetched PR no longer matches approved SHA')
    metadata = {'number': number, 'headSha': sha, 'baseSha': pr['base']['sha'],
                'repository': os.environ['GITHUB_REPOSITORY'], 'url': pr['html_url'],
                'controllerCommit': os.environ['GITHUB_SHA']}
    with Path(output).open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, indent=2)
    status(sha, 'pending', 'Running the approved PR commit on a temporary AWS lab')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as stream:
        stream.write('source_ref=' + sha + '\n')


def multiport_report_ok(report, fault=False):
    expected = {source + '-to-api' + suffix: 'match'
                for source in ('frontend', 'control', 'outsider') for suffix in ('', '-9090')}
    if fault:
        expected['outsider-to-api'] = 'over-permission'
    summary = report.get('summary', {})
    rows = report.get('relations', [])
    return (report.get('executionMode') == 'runtime' and report.get('runtimeExecuted') is True
        and report.get('runtimeStatus') == 'complete' and report.get('strategy') == 'full-matrix'
        and report.get('exitCode') == int(fault)
        and report.get('orchestration', {}).get('exitCode') == int(fault)
        and summary.get('totalRelations') == summary.get('fullyObservedRelations') == 6
        and summary.get('untested') == summary.get('inconclusive') == 0
        and isinstance(rows, list) and len(rows) == 6
        and all(isinstance(row, dict) for row in rows)
        and {row.get('relationId'): row.get('classification') for row in rows} == expected)


def decision(outcome, current_sha, metadata, evidence):
    if current_sha != metadata['headSha']:
        return 'error', 'PR head changed during validation; rerun the new commit'
    cleanup = read(evidence / 'cleanup.json')
    instances = cleanup.get('instances', [])
    cleanup_ok = (cleanup.get('exported') is True and bool(cleanup.get('artifactId'))
                  and isinstance(instances, list) and bool(instances)
                  and all(isinstance(i, dict) and i.get('state') == 'terminated' for i in instances))
    remediation = read(evidence / 'evidence/runtime/remediation/verification.json')
    cases = remediation.get('cases', [])
    remediation_ok = (remediation.get('passed') is True and remediation.get('namespaceDeleted') is True
        and len(cases) == 2 and {c.get('case') for c in cases} == {'blocked', 'open'}
        and all(c.get('accepted') is True and c.get('restored') is True for c in cases))
    multiport = evidence / 'evidence/runtime/remediation-multiport'
    multiport_ok = False
    if multiport.is_dir():
        suite = read(multiport / 'verification.json')
        verified = read(multiport / 'verified/verification.json')
        multiport_ok = (suite.get('passed') is True and suite.get('baselineVerified') is True
            and suite.get('namespaceDeleted') is True
            and all(verified.get(key) is True for key in
                    ('accepted', 'restored', 'apiAccepted', 'targetFixed', 'allIntentRestored', 'completeEvidence'))
            and verified.get('newDrift') == []
            and multiport_report_ok(read(multiport / 'baseline/report.json'))
            and multiport_report_ok(read(multiport / 'fault/report.json'), True)
            and multiport_report_ok(read(multiport / 'verified/before/report.json'), True)
            and multiport_report_ok(read(multiport / 'verified/after/report.json')))
    if outcome == 'success' and cleanup_ok and (multiport_ok or remediation_ok or build(evidence, 'runtime')['suiteAccepted']):
        return 'success', 'Runtime cases passed; evidence saved and AWS lab removed'
    return ('failure' if outcome != 'cancelled' else 'error'), 'Runtime validation or evidence/cleanup did not complete successfully'


def publish(metadata_path, evidence, outcome):
    metadata = read(Path(metadata_path))
    pr = api('/pulls/' + str(metadata['number']))
    state, message = decision(outcome, pr['head']['sha'], metadata, Path(evidence))
    result = status(metadata['headSha'], state, message)
    Path(evidence).mkdir(parents=True, exist_ok=True)
    (Path(evidence) / 'pr-status.json').write_text(json.dumps({
        'context': CONTEXT, 'state': state, 'headSha': metadata['headSha'],
        'statusId': result['id'], 'description': message}, indent=2), encoding='utf-8')
    return 0 if state == 'success' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'publish'])
    parser.add_argument('--number', type=int)
    parser.add_argument('--sha')
    parser.add_argument('--metadata', default='pr-source.json')
    parser.add_argument('--evidence', default='ci-evidence')
    parser.add_argument('--outcome')
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.number, args.sha, args.metadata)
        return 0
    return publish(args.metadata, args.evidence, args.outcome)


if __name__ == '__main__':
    raise SystemExit(main())
