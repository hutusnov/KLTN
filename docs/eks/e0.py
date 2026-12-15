"""EKS E0: offline validation and traceable evidence, no cloud calls."""
import csv
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from netpolguard.experiments.runner import validate_bundle
from netpolguard.runtime.dedicated import IMAGE


def inspect_cases(app, rows, data):
    cases = data['cases']
    index = {r['case']: r for r in rows}
    if len(index) != len(rows) or len(rows) != 3 or set(index) != {c['id'] for c in cases}:
        raise ValueError('Missing or duplicate case')
    for c in cases:
        r = index[c['id']]
        labels = c['expected']['labels']
        affected = [k for k, v in labels.items() if v != 'match']
        if (r['application'] != app or r['operator'] != c['operator']
                or int(r['relations']) != len(data['tam']['relations'])
                or affected != c['expected']['affectedRelationIds']
                or affected != ([r['affected']] if r['affected'] else [])
                or r['expected'] != (labels[affected[0]] if affected else 'match')
                or c['review']['decision'] != r['review'] or r['review'] != 'pending'
                or c['review']['evaluationEligible'] is not False or r['evaluationEligible'] != 'False'):
            raise ValueError('Case mismatch: ' + c['id'])
    probes = len({r['source'] for r in data['tam']['relations']} | {'npg-witness'})
    cpu, ram, pods, helpers = 5 * probes, 16 * probes, 0, 0
    images = {IMAGE}
    for obj in data['app']['items']:
        if obj['kind'] == 'Service' and obj['spec'].get('type','ClusterIP') != 'ClusterIP':
            raise ValueError('Unexpected service type')
        if obj['kind'] != 'Deployment':
            continue
        n = obj['spec'].get('replicas', 1)
        pods += n
        if obj['metadata']['name'].startswith('npg-'):
            helpers += n
        spec = obj['spec']['template']['spec']
        if spec.get('initContainers'):
            raise ValueError('Recalculate init resources')
        for container in spec['containers']:
            images.add(container['image'])
            req = container['resources']['requests']
            if not req['cpu'].endswith('m') or not req['memory'].endswith('Mi'):
                raise ValueError('Unexpected request unit')
            cpu += n * int(req['cpu'][:-1])
            ram += n * int(req['memory'][:-2])
    return dict(namespace=data['profile']['namespace'], appPods=pods-helpers, helpers=helpers,
                probes=probes, totalPods=pods+probes, cpuMilli=cpu, memoryMi=ram,
                images=sorted(images), expectedOnly=rows)


def main():
    os.chdir(ROOT)
    now = datetime.now(timezone.utc)
    out = ROOT / 'results/eks' / now.strftime('e0-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    print(out)
    rows = list(csv.DictReader((HERE/'cases.csv').read_text(encoding='utf-8-sig').splitlines()))
    if len(rows) != 6:
        raise ValueError('Expected six rows')
    result = dict(startedUTC=now.isoformat(), runtimeExecuted=False, apps={}, commands=[],
                  commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    for app in ['teastore','online-boutique']:
        folder = ROOT/'benchmarks/applications'/app/'generated'
        d = inspect_cases(app,[r for r in rows if r['application']==app],validate_bundle(folder))
        d['hashes'] = json.loads((folder/'bundle-hashes.json').read_bytes())
        result['apps'][app] = d
        print(app, list(d.values())[:7])
    for tag,args in [('version',['-V']),('deps',['-m','pip','freeze']),
                     ('tests',['-m','unittest','discover','-s','tests']),
                     ('preflight',['-m','netpolguard.runtime.preflight','--help']),
                     ('runner',['scripts/run_s4_experiment.py','--help'])]:
        r = subprocess.run([sys.executable,*args],capture_output=True,
                           env=dict(os.environ,PYTHONPATH='src',PYTHONUTF8='1'))
        log = r.stdout+r.stderr
        (out/(tag+'.txt')).write_bytes(log)
        result['commands'].append(dict(command=['python',*args],exitCode=r.returncode,
                                       sha256=hashlib.sha256(log).hexdigest()))
        print(tag,r.returncode,log[-160:] if tag=='tests' else '')
    result['finishedUTC']=datetime.now(timezone.utc).isoformat()
    (out/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return int(any(c['exitCode'] for c in result['commands']))


if __name__ == '__main__':
    sys.exit(main())
