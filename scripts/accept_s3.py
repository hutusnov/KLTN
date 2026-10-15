"""Audit completed pilot, frozen corpus, verification hashes and document links."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--pilot',required=True)
parser.add_argument('--verification',required=True)
parser.add_argument('--output',required=True)
args=parser.parse_args()
pilot=Path(args.pilot); verification=Path(args.verification); out=Path(args.output)
out.mkdir(parents=True,exist_ok=False)

def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name,value): (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

checks=[]
def check(name,condition): checks.append({'name':name,'passed':bool(condition)})

corpus_path=ROOT/'benchmarks/mutations/v2/corpus.json'
corpus=read(corpus_path); frozen=read(pilot/'corpus-frozen.json'); summary=read(pilot/'summary.json')
check('pilot completed',summary['passed'])
check('same frozen corpus',corpus==frozen and summary['corpusFileSha256']==sha(corpus_path))
check('executed script preserved',summary['scriptSha256']==sha(pilot/'runner-source.py'))
check('all 25 API decisions',len(summary['apiChecks'])==25 and all(r['passed'] for r in summary['apiChecks']))
check('three independently reset initial baselines',len(summary['baselines'])==3 and all(r['passed'] for r in summary['baselines']))
check('all 23 valid cases measured',len(summary['cases'])==23 and all(r['passed'] for r in summary['cases']))
check('final baseline restored',summary['finalBaselinePassed'])
check('owned namespaces cleaned',len(summary['cleanup'])==2 and all(r['exitCode']==0 for r in summary['cleanup']))
check('review status is honest',all(c['review']['decision']=='pending' and c['review']['evaluationEligible'] is False for c in corpus['cases']))
development=read(ROOT/'benchmarks/mutations/v1/corpus.json')
check('no post-observation relabeling between development v1 and v2',
      development['baseline']==corpus['baseline'] and development['tam']==corpus['tam']
      and len(development['cases'])==len(corpus['cases'])
      and all(a['id']==b['id'] and a['expected']==b['expected'] and a['mutation']==b['mutation'] and a['after']==b['after']
              for a,b in zip(development['cases'],corpus['cases'])))

measurements=[]; samples=Counter(); controls=0; notices=0
intent={r['id']:r['expected'] for r in corpus['tam']['relations']}
by_id={c['id']:c for c in corpus['cases']}
for path in sorted(pilot.rglob('measurement.json')):
    data=read(path); relative=path.relative_to(pilot).as_posix()
    mutant='/mutant/' in relative
    if mutant:
        cid=relative.split('/')[0]
        expected={rid:want if by_id[cid]['expected']['labels'][rid]=='match' else 'deny' if want=='allow' else 'allow'
                  for rid,want in intent.items()}
    else: expected=intent
    check(relative+' observations',data['observations']==expected)
    check(relative+' stable identity and policy',data['identityAndPolicyStable'])
    check(relative+' complete sample count',len(data['samples'])==9*data['attemptsPerRelation'])
    for sample in data['samples']:
        qualified=(sample['observed']=='allow' and sample['outcome']=='connected' and sample.get('payload')=='fixture-ok'
                   or sample['observed']=='deny' and sample['outcome']=='timeout' and bool(sample['policyDropEventIndices']))
        check(relative+' '+sample['relationId']+' attempt '+str(sample['attempt'])+' qualified',qualified)
        samples['mutant' if mutant else 'baseline']+=1
        samples[sample['observed']]+=1
    control_rows=data['listenerControlsBefore']+data['listenerControlsAfter']
    check(relative+' listener controls',len(control_rows)==12 and all(r['outcome']=='connected' and r.get('payload')=='fixture-ok' for r in control_rows))
    controls+=len(control_rows); notices+=len(data['telemetryNotices'])
    measurements.append({'path':relative,'samples':len(data['samples']),'mutant':mutant})
check('50 complete measurement windows',len(measurements)==50)
for relative,expected_hash in read(verification/'file-hashes.json').items():
    check('verified file '+relative,sha(ROOT/relative)==expected_hash)
v=read(verification/'verification.json')
check('unit tests and planner contract passed',v['unitTestExitCode']==0 and v['plannerContractPassed'])

documents=[ROOT/'README.md',ROOT/'docs/mutation-operators.md',ROOT/'docs/ground-truth-cases.md',
           ROOT/'docs/sprint-3/README.md',ROOT/'docs/sprint-3/review-protocol.md',
           ROOT/'benchmarks/mutations/README.md',ROOT/'docs/change-analyzer.md',ROOT/'docs/probe-planner.md']
links=[]
for document in documents:
    text=document.read_text(encoding='utf-8')
    for target in re.findall(r'\]\(([^)]+)\)',text):
        if '://' in target or target.startswith('#'): continue
        destination=(document.parent/target.split('#')[0]).resolve()
        links.append({'document':document.relative_to(ROOT).as_posix(),'target':target,'exists':destination.exists()})
check('local document links exist',all(link['exists'] for link in links))
case_doc=(ROOT/'docs/ground-truth-cases.md').read_text(encoding='utf-8')
for case in corpus['cases']:
    rows=[line.split('|')[1:-1] for line in case_doc.splitlines() if line.startswith('| '+case['id']+' |')]
    check(case['id']+' documented once',len(rows)==1)
    if len(rows)!=1: continue
    if case['expected']['apiValid']:
        over=set(re.findall(r'\br\d+\b',rows[0][2])); under=set(re.findall(r'\br\d+\b',rows[0][3]))
        check(case['id']+' documented labels match frozen corpus',
              over=={k for k,v in case['expected']['labels'].items() if v=='over-permission'}
              and under=={k for k,v in case['expected']['labels'].items() if v=='under-permission'})
    else: check(case['id']+' documented API-invalid','API-invalid' in rows[0][2])
for document in documents:
    if document.name in ('mutation-operators.md','ground-truth-cases.md'):
        check(document.name+' impersonal writing',not re.search(r'Hữu Tú|Quốc Việt|Việt Nguyễn|Phụ trách',document.read_text(encoding='utf-8')))
save('document-links.json',links)
artifacts=list(pilot.rglob('*'))+list(verification.rglob('*'))+documents+[Path(__file__)]
save('artifact-hashes.json',{p.resolve().relative_to(ROOT).as_posix():sha(p) for p in artifacts if p.is_file()})
save('acceptance.json',{'timeUTC':datetime.now(timezone.utc).isoformat(),'passed':all(c['passed'] for c in checks),
                        'checks':checks,'measurements':measurements,'samples':dict(samples),'listenerControlSockets':controls,
                        'telemetryNoticeCount':notices,'detectorExecuted':False,'mainEvaluationEligible':False,
                        'runtimeRunnerSource':(pilot/'runner-source.py').as_posix(),
                        'runtimeRunnerMatchesCurrentSource':summary['scriptSha256']==sha(ROOT/'scripts/run_s3_pilot.py')})
failed=[c for c in checks if not c['passed']]
print(json.dumps({'checks':len(checks),'failed':failed,'samples':dict(samples),'listenerControlSockets':controls},indent=2))
raise SystemExit(1 if failed else 0)
