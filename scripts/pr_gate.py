"""Bind a manually approved AWS run to an immutable same-repository PR head."""
import argparse
import hashlib
import tarfile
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


FIXTURE = tuple('examples/runtime/' + f for f in (
    'app.yaml', 'controls-app.yaml', 'tam.yaml', 'controls.json',
    'baseline.yaml', 'blocked.yaml', 'open.yaml'))


def fixture_blobs(commit):
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('Invalid fixture commit')
    lines = subprocess.check_output(['git', 'ls-tree', '-r', '--full-tree', commit, '--', *FIXTURE],
                                    text=True, timeout=30)
    blobs = {}
    for line in lines.splitlines():
        info, path = line.split('\t', 1)
        mode, kind, sha = info.split()
        if mode not in ('100644', '100755') or kind != 'blob' or path not in FIXTURE:
            raise ValueError('Expected regular regression inputs')
        blobs[path] = sha
    if set(blobs) != set(FIXTURE):
        raise ValueError('Incomplete regression fixture')
    return blobs


def fixture_scope(base, head):
    before, after = fixture_blobs(base), fixture_blobs(head)
    return {'baseBlobs': before, 'headBlobs': after,
            'changedFromBase': [p for p in FIXTURE if before[p] != after[p]]}


def prepare(number, sha, output, suite):
    if suite not in ('regression', 'remediation', 'remediation-model'):
        raise ValueError('Unknown validation suite')
    if number < 1:
        raise ValueError('Invalid PR number')
    pr = api('/pulls/' + str(number))
    validate(pr, os.environ['GITHUB_REPOSITORY'], sha)
    subprocess.run(['git', 'fetch', '--no-tags', 'origin', f'refs/pull/{number}/head'], check=True, timeout=120)
    fetched = subprocess.check_output(['git', 'rev-parse', 'FETCH_HEAD'], text=True).strip()
    if fetched != sha:
        raise ValueError('Fetched PR no longer matches approved SHA')
    metadata = {'suite': suite, 'number': number, 'headSha': sha, 'baseSha': pr['base']['sha'],
                'repository': os.environ['GITHUB_REPOSITORY'], 'url': pr['html_url'],
                'controllerCommit': os.environ['GITHUB_SHA']}
    if suite == 'regression':
        base = metadata['baseSha']
        if not re.fullmatch(r'[0-9a-f]{40}', base):
            raise ValueError('Invalid base commit')
        if base != metadata['controllerCommit']:
            subprocess.run(['git', 'fetch', '--no-tags', '--depth=1', 'origin', base],
                           check=True, timeout=120)
        metadata['fixtureScope'] = fixture_scope(base, sha)
    with Path(output).open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, indent=2)
    if suite == 'regression':
        status(sha, 'pending', 'Running the approved PR commit on a temporary AWS lab')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as stream:
        stream.write('source_ref=' + sha + '\n')


def replay_case(folder, expected_tam):
    from netpolguard.diff import compare

    from netpolguard.documents import load_document

    try:
        tam, oam, report = (load_document(folder / name) for name in ('tam.json', 'oam.json', 'report.json'))
    except (ValueError, OSError):
        return False
    if not all(isinstance(d, dict) for d in (tam, oam, report)):
        return False
    if tam != expected_tam or oam.get('strategy') != 'full-matrix':
        return False
    result = compare(tam, oam)
    return (result.get('exitCode') in (0, 1) and result.get('issues') == []
            and all(k in report and report[k] == v for k, v in result.items()))


def replay_suite(evidence):
    """Recompute using the controller checkout, never import code from the PR bundle."""
    try:
        from netpolguard.documents import load_document

        expected = load_document(Path(__file__).resolve().parents[1] / 'examples/runtime/tam.yaml')
        runtime = evidence / 'evidence' / 'runtime'
        stages = ('baseline', 'blocked', 'open', 'restored')
        if not all(replay_case(runtime / name, expected) for name in stages):
            return False
        from netpolguard.runtime.audit import replay
        runs = [replay(expected, runtime / name) for name in stages]
        return (len({r['runId'] for r in runs}) == len(stages)
                and [r['exitCode'] for r in runs] == [0, 1, 1, 0])
    except (ImportError, KeyError, OSError, TypeError, ValueError, AttributeError, IndexError):
        return False


def archive_matches(evidence):
    """Check that the files used for the verdict are also in the retained export."""
    receipt = read(evidence / 'export-verified.json')
    archive = evidence / 'evidence.tar.gz'
    required = {'runtime/verification.json'} | {
        f'runtime/{case}/{name}.json'
        for case in ('baseline', 'blocked', 'open', 'restored')
        for name in ('tam', 'oam', 'report', 'evidence')
    }
    try:
        verification = read(evidence / 'evidence/runtime/verification.json')
        if 'restorePolicySha256' in verification:
            key = 'runtime/controller-baseline.yaml'
            trusted = (Path(__file__).resolve().parents[1] / 'examples/runtime/baseline.yaml').read_bytes()
            if ((evidence / 'evidence' / key).read_bytes() != trusted
                    or verification['restorePolicySha256'] != hashlib.sha256(trusted).hexdigest()):
                return False
            required.add(key)
        if archive.stat().st_size != receipt.get('bytes'):
            return False
        with archive.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != receipt.get('sha256'):
                return False
        seen = set()
        with tarfile.open(archive, 'r:gz') as bundle:
            for member in bundle:
                key = member.name.removeprefix('./')
                if key not in required:
                    continue
                if key in seen or not member.isfile():
                    return False
                local = evidence / 'evidence' / key
                if local.stat().st_size != member.size:
                    return False
                with bundle.extractfile(member) as source, local.open('rb') as copy:
                    if hashlib.file_digest(source, 'sha256').digest() != hashlib.file_digest(copy, 'sha256').digest():
                        return False
                seen.add(key)
        return seen == required
    except (OSError, tarfile.TarError, EOFError, ValueError):
        return False


def decision(outcome, current_sha, metadata, evidence):
    if metadata.get('suite') != 'regression':
        return 'error', 'Only the regression suite can determine the PR gate'
    if current_sha != metadata['headSha']:
        return 'error', 'PR head changed during validation; rerun the new commit'
    cleanup = read(evidence / 'cleanup.json')
    instances = cleanup.get('instances', [])
    cleanup_ok = (cleanup.get('exported') is True and bool(cleanup.get('artifactId'))
                  and isinstance(instances, list) and bool(instances)
                  and all(isinstance(i, dict) and i.get('state') == 'terminated' for i in instances))
    if outcome == 'success' and cleanup_ok:
        summary = build(evidence, 'runtime')
        if summary.get('source', {}).get('commit') != current_sha:
            return 'error', 'Runtime evidence missing or bound to a different commit'
        if 'fixtureScope' in metadata and not read(
                evidence / 'evidence/runtime/verification.json').get('restorePolicySha256'):
            return 'failure', 'Missing controller policy recovery evidence'
        if summary['suiteAccepted']:
            if not replay_suite(evidence):
                return 'failure', 'Missing or inconsistent raw samples, TAM or OAM for the runtime suite'
            if not archive_matches(evidence):
                return 'failure', 'Retained archive missing or inconsistent with the runtime evidence'
            return 'success', 'examples/runtime regression cases passed; other application policies not assessed'
    return ('failure' if outcome != 'cancelled' else 'error'), 'Runtime validation or evidence/cleanup did not complete successfully'


def publish(metadata_path, evidence, outcome):
    metadata = read(Path(metadata_path))
    if metadata.get('suite') != 'regression':
        raise ValueError('Do not publish regression status for this suite')
    repository = os.environ['GITHUB_REPOSITORY']
    if metadata.get('repository') != repository or not all(
            re.fullmatch(r'[0-9a-f]{40}', metadata.get(key) or '') for key in ('headSha', 'baseSha')):
        raise ValueError('Invalid frozen repository or commit')
    path = '/pulls/' + str(metadata['number'])
    pr = api(path)
    state, message = decision(outcome, pr['head']['sha'], metadata, Path(evidence))
    # Re-read after evidence replay, which may take time on a large archive.
    current = api(path)
    try:
        validate(current, repository, metadata['headSha'])
        if current['base'].get('sha') != metadata['baseSha']:
            raise ValueError('PR base changed during validation; rerun against current main')
    except ValueError as exc:
        state, message = 'error', str(exc)
    result = status(metadata['headSha'], state, message)
    Path(evidence).mkdir(parents=True, exist_ok=True)
    (Path(evidence) / 'pr-status.json').write_text(json.dumps({
        'context': CONTEXT, 'state': state, 'headSha': metadata['headSha'],
        'baseSha': metadata['baseSha'], 'observedBaseSha': current.get('base', {}).get('sha'),
        'observedHeadSha': current.get('head', {}).get('sha'),
        'statusId': result['id'], 'description': message}, indent=2), encoding='utf-8')
    return 0 if state == 'success' else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'publish'])
    parser.add_argument('--number', type=int)
    parser.add_argument('--suite', choices=('regression', 'remediation', 'remediation-model'))
    parser.add_argument('--sha')
    parser.add_argument('--metadata', default='pr-source.json')
    parser.add_argument('--evidence', default='ci-evidence')
    parser.add_argument('--outcome')
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.number, args.sha, args.metadata, args.suite)
        return 0
    return publish(args.metadata, args.evidence, args.outcome)


if __name__ == '__main__':
    raise SystemExit(main())
