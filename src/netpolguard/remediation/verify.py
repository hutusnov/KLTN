"""Verify one proposal only in an explicitly marked, existing disposable namespace."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time

from ..diff import compare
from ..runtime.audit import replay as replay_raw
from ..documents import load_document
from .core import require, policy, digest, validate_proposal


def live_digest(document, before, after):
    """Allow API omission of empty ingress only on explicit ingress-only policies."""
    actual = policy(document)
    for expected in (before, after):
        if "ingress" not in actual["spec"] and expected["spec"].get("ingress") == []:
            expanded = deepcopy(actual)
            expanded["spec"]["ingress"] = []
            if expanded == expected:
                return digest(expected)
    return digest(actual)


def qualified(report):
    summary = report.get('summary', {})
    return (report.get('executionMode') == 'runtime' and report.get('runtimeExecuted') is True
            and report.get('runtimeStatus') == 'complete'
            and report.get('orchestration', {}).get('exitCode') == report.get('exitCode')
            and summary.get('totalRelations', 0) > 0
            and summary.get('fullyObservedRelations') == summary.get('totalRelations')
            and summary.get('untested') == summary.get('inconclusive') == 0
            and report.get('strategy') == 'full-matrix')


def classifications(report):
    return {r['relationId']: r['classification'] for r in report['relations']}


def check_measurement(report, tam, proposal, runs, exit_code, name):
    relation_ids = {r['id'] for r in tam['relations']}
    require(qualified(report), 'Incomplete runtime evidence: ' + name)
    labels = classifications(report)
    require(report['tamSha256'] == proposal['tamSha256'] and set(labels) == relation_ids
            and len(report['relations']) == report['summary']['totalRelations'] == len(labels)
            and set(labels.values()) <= {'match', 'under-permission', 'over-permission'},
            'Unexpected TAM or relation coverage: ' + name)
    require(report['runId'] and report['runId'] not in runs, 'Repeated measurement: ' + name)
    runs.add(report['runId'])
    require(exit_code == report['exitCode'] == int(any(
        v != 'match' for v in labels.values())), 'Inconsistent probe status: ' + name)


def replay_measurement(report, oam, tam, proposal, runs, exit_code, name):
    replay = compare(tam, oam)
    require(replay['exitCode'] in (0, 1) and oam['config']['attempts'] == 3
            and all(report.get(k) == v for k, v in replay.items()),
            'OAM replay differs from runtime report: ' + name)
    check_measurement(report, tam, proposal, runs, exit_code, name)


def verdict(before, after, target):
    previous = {r['relationId']: r['classification'] for r in before.get('relations', [])}
    current = {r['relationId']: r['classification'] for r in after.get('relations', [])}
    return {'targetFixed': current.get(target) == 'match',
            'newDrift': sorted(k for k, v in previous.items() if v == 'match' and current.get(k) != 'match'),
            'allIntentRestored': bool(current) and set(previous) == set(current) and
                                all(v == 'match' for v in current.values()),
            'completeEvidence': qualified(before) and qualified(after)}


def verify(proposal_path, tam_path, controls_path, context, kubeconfig, output, *, probe_timeout=900,
           probe_cpu_limit='100m'):
    require(probe_cpu_limit in ('100m', '500m', '1000m'), 'Unsupported probe CPU limit')
    require(type(probe_timeout) is int and probe_timeout > 0, 'Expected positive probe timeout in seconds')
    proposal, tam, controls = map(load_document, (proposal_path, tam_path, controls_path))
    before_policy, after_policy = validate_proposal(proposal, tam)
    ns = before_policy['metadata']['namespace']
    require(ns.startswith('npg-remediation-'), 'Only npg-remediation-* namespaces are permitted')
    require(context.strip() and kubeconfig.strip(), 'Explicit lab context and kubeconfig required')
    require({w['namespace'] for w in tam['workloads']} == {ns}, 'All TAM workloads must stay in sandbox')
    require(controls.get('sentinel', {}).get('namespace') == ns, 'Controls must stay in sandbox')
    out = Path(output).resolve()
    out.mkdir(parents=True, exist_ok=False)
    def save(name, value):
        (out / (name + '.json')).write_text(json.dumps(value, indent=2), encoding='utf-8')
    save('proposal', proposal)
    save('tam', tam)
    save('controls', controls)
    prefix = ['kubectl', '--context', context, '--kubeconfig', kubeconfig, '--request-timeout=30s']
    commands = []
    result = {'status': 'failed', 'accepted': False, 'humanReviewRequired': True,
              'startedAt': datetime.now(timezone.utc).isoformat(), 'context': context,
              'namespace': ns, 'targetRelationId': proposal['targetRelationId'],
              'candidateSha256': proposal['afterSha256'], 'apiAccepted': False,
              'proposalSha256': digest(proposal), 'tamSha256': proposal['tamSha256'],
              'probeTimeoutSeconds': probe_timeout, 'probeCpuLimit': probe_cpu_limit,
              'restored': False, 'restoredStateProbed': False, 'restoredStateMatches': False}
    touched, original = False, None

    def execute(args, name, document=None, timeout=90, allow_drift=False):
        started = time.monotonic()
        timed_out = False
        try:
            response = subprocess.run(args, input=json.dumps(document) if document else None,
                capture_output=True, text=True, encoding='utf-8', timeout=timeout)
            code, stdout, stderr = response.returncode, response.stdout, response.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            timed_out = isinstance(exc, subprocess.TimeoutExpired)
            code, stdout, stderr = 124, '', str(exc)
            if timed_out and allow_drift:
                result['probeCleanupUnconfirmed'] = True
        (out / (name + '.txt')).write_text(stdout + '\n' + stderr, encoding='utf-8')
        commands.append({'step': name, 'exitCode': code, 'timeoutSeconds': timeout,
                         'timedOut': timed_out, 'elapsedSeconds': round(time.monotonic() - started, 6)})
        require(code in ((0, 1) if allow_drift else (0,)), name + ' failed')
        return stdout

    def live(name):
        return json.loads(execute(prefix + ['get', 'networkpolicy', before_policy['metadata']['name'],
                                          '-n', ns, '-o', 'json'], name))

    runs = set()

    def probe(name):
        execute([sys.executable, '-m', 'netpolguard', 'probe', '--tam', str(out / 'tam.json'),
                 '--controls', str(out / 'controls.json'), '--context', context, '--kubeconfig', kubeconfig,
                 '--strategy', 'full-matrix', '--output', str(out / name), '--attempts', '3',
                 '--probe-cpu-limit', probe_cpu_limit],
                'probe-' + name, timeout=probe_timeout, allow_drift=True)
        report = load_document(out / name / 'report.json', max_bytes=64 * 1024 * 1024)
        oam = load_document(out / name / 'oam.json', max_bytes=64 * 1024 * 1024)
        replay_measurement(report, oam, tam, proposal, runs, commands[-1]['exitCode'], name)
        raw = replay_raw(tam, out / name)
        require(raw['runId'] == report['runId'] and raw['summary'] == report['summary']
                and raw['exitCode'] == commands[-1]['exitCode'], 'Raw replay mismatch: ' + name)
        result.setdefault('rawReplays', {})[name] = raw['runId']
        return report

    def other_policies(name):
        data = json.loads(execute(prefix + ['get', 'networkpolicy', '-n', ns, '-o', 'json'], name))
        return {p['metadata']['name']: digest(p['spec']) for p in data['items']
                if p['metadata']['name'] != before_policy['metadata']['name']}

    try:
        namespace = json.loads(execute(prefix + ['get', 'namespace', ns, '-o', 'json'], 'namespace'))
        require(namespace.get('metadata', {}).get('labels', {}).get('netpolguard.io/purpose') == 'remediation-sandbox',
                'Namespace is not explicitly marked for remediation')
        original = live('original-policy')
        require(live_digest(original, before_policy, after_policy) == proposal['beforeSha256'], 'Live policy differs from proposal input')
        save('original-policy', original)
        other_before = other_policies('other-policies-before')
        old_report = probe('before')
        target = proposal['targetRelationId']
        require(any(r['relationId'] == target and r['classification'] == proposal['targetClassification']
                    for r in old_report['relations']), 'Target drift was not reproduced')
        current = live('pre-apply-policy')
        require(current['metadata']['resourceVersion'] == original['metadata']['resourceVersion'],
                'Policy changed during initial measurement')
        replacement = deepcopy(original)
        replacement['spec'] = after_policy['spec']
        execute(prefix + ['replace', '--dry-run=server', '-f', '-', '-o', 'json'], 'api-validation', replacement)
        result['apiAccepted'] = True
        touched = True
        applied = json.loads(execute(prefix + ['replace', '-f', '-', '-o', 'json'], 'apply-candidate', replacement))
        require(applied['metadata']['uid'] == original['metadata']['uid']
                and applied['metadata']['resourceVersion'] and live_digest(applied, before_policy, after_policy) == proposal['afterSha256'],
                'Applied policy differs from candidate')
        new_report = probe('after')
        measured = live('post-probe-policy')
        require(measured['metadata']['uid'] == applied['metadata']['uid']
                and measured['metadata']['resourceVersion'] == applied['metadata']['resourceVersion']
                and live_digest(measured, before_policy, after_policy) == proposal['afterSha256'], 'Candidate changed during measurement')
        require(other_policies('other-policies-after') == other_before, 'Other policies changed during verification')
        result.update(verdict(old_report, new_report, target))
        result['accepted'] = (result['completeEvidence'] and result['targetFixed'] and
                              not result['newDrift'] and result['allIntentRestored'])
    except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
        result['error'] = str(exc)
    finally:
        if touched and original:
            try:
                current = live('pre-restore-policy')
                require(current['metadata']['uid'] == original['metadata']['uid'], 'Policy was recreated; refusing overwrite')
                current_digest = live_digest(current, before_policy, after_policy)
                require(current_digest in (proposal['afterSha256'], proposal['beforeSha256']),
                        'Concurrent policy edit; refusing overwrite')
                if current_digest != proposal['beforeSha256']:
                    # Keep metadata edits made by other writers while reverting our spec.
                    restore = deepcopy(current)
                    restore['spec'] = deepcopy(original['spec'])
                    execute(prefix + ['replace', '-f', '-', '-o', 'json'], 'restore-original', restore)
                restored = live('restored-policy')
                result['restored'] = (restored['metadata']['uid'] == original['metadata']['uid']
                                      and live_digest(restored, before_policy, after_policy) == proposal['beforeSha256'])
                require(result['restored'], 'Original policy not restored')
                restored_report = probe('restored')
                result['restoredStateProbed'] = True
                require(live('post-restore-policy')['metadata']['resourceVersion'] ==
                        restored['metadata']['resourceVersion'], 'Restored policy changed during measurement')
                require(other_policies('other-policies-restored') == other_before,
                        'Other policies changed during restoration')
                result['restoredStateMatches'] = classifications(restored_report) == classifications(old_report)
                require(result['restoredStateMatches'], 'Restored connectivity differs from initial state')
            except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError) as exc:
                result['restoreError'] = str(exc)
        result['accepted'] = result['accepted'] and result['restored'] and result['restoredStateMatches']
        result.update(status='verified-suggestion' if result['accepted'] else 'failed', commands=commands,
                      finishedAt=datetime.now(timezone.utc).isoformat(), exitCode=0 if result['accepted'] else 1)
        save('verification', result)
    return result
