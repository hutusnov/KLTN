"""Static/unit/replay verification, explicitly separate from fresh runtime acceptance."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from netpolguard.experiments.runner import validate_bundle
from netpolguard.mutations.corpus import apply_mutation
from netpolguard.mutations.model import evaluate
from netpolguard.probe_planner import build_plan

ROOT = Path(__file__).resolve().parents[1]


def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    checks = []
    def check(name, passed, **details):
        checks.append({'name': name, 'passed': bool(passed), **details})
    tests = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-q'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    (output / 'tests.txt').write_text(tests.stdout + tests.stderr, encoding='utf-8')
    check('unit-and-regression-tests', tests.returncode == 0)
    regen = subprocess.run([sys.executable, str(ROOT / 'scripts/build_s4_profiles.py'), '--output', str(output / 'regenerated')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    (output / 'regeneration.txt').write_text(regen.stdout + regen.stderr, encoding='utf-8')
    check('profile-regeneration', regen.returncode == 0)
    for app in sorted((ROOT / 'benchmarks/applications').iterdir()):
        if not app.is_dir():
            continue
        bundle = app / 'generated'
        data = validate_bundle(bundle)
        for p in bundle.iterdir():
            check(app.name + '/deterministic/' + p.name, p.read_bytes() == (output / 'regenerated' / app.name / p.name).read_bytes())
        # Materialize controller templates as logical Pods solely for static reference-model checking.
        pods = [{'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': d['metadata']['name'], 'namespace': d['metadata']['namespace'], 'labels': d['spec']['template']['metadata']['labels']}, 'spec': d['spec']['template']['spec']}
                for d in data['app']['items'] if d['kind'] == 'Deployment']
        tam = deepcopy(data['tam'])
        for w in tam['workloads']:
            w['kind'] = 'Pod'
        namespace = {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': data['profile']['namespace'], 'labels': {}}}
        base = data['baseline']['items']
        controls = data['control-policies']['items']
        expected = {r['id']: r['expected'] for r in tam['relations']}
        check(app.name + '/reference-baseline', evaluate([namespace] + pods + base + controls, tam) == expected)
        plans = []
        for case in data['cases']:
            mutant = apply_mutation(base, case['mutation'])
            observed = evaluate([namespace] + pods + mutant + controls, tam)
            labels = {rid: 'match' if observed[rid] == value else 'over-permission' if observed[rid] == 'allow' else 'under-permission' for rid, value in expected.items()}
            check(app.name + '/reference-labels/' + case['id'], labels == case['expected']['labels'])
            before = data['app']['items'] + base + controls
            after = data['app']['items'] + mutant + controls
            plan = build_plan(data['tam'], 'change-aware', before, after, data['tam'])
            plans.append({'case': case['id'], 'plan': plan})
            selected = [r['relationId'] for r in plan.get('selectedRelations', [])]
            check(app.name + '/planner-valid/' + case['id'], plan.get('kind') == 'LogicalProbePlan'
                  and plan.get('executionStatus') == 'not-run' and len(selected) == len(set(selected))
                  and set(selected) <= set(expected))
            check(app.name + '/affected-within-selection/' + case['id'], set(case['expected']['affectedRelationIds']) <= set(selected))
        (output / (app.name + '-plans.json')).write_text(json.dumps(plans, indent=2), encoding='utf-8')
    report = {'timeUTC': datetime.now(timezone.utc).isoformat(), 'scope': 'unit/static/reference-model only; does not accept a runtime application baseline', 'passed': all(c['passed'] for c in checks), 'checks': checks}
    (output / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for root in ('src/netpolguard/experiments', 'scripts', 'tests') for p in (ROOT / root).glob('*.py')}
    (output / 'code-hashes.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    print(json.dumps({'passed': report['passed'], 'checks': len(checks)}))
    return report['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    raise SystemExit(0 if verify(Path(args.output).resolve()) else 1)
