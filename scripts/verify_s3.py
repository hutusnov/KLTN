"""Persist fresh unit and planner-contract evidence, without claiming runtime recall."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from netpolguard.mutations import build_corpus,verify_corpus
from netpolguard.probe_planner import build_plan

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(); parser.add_argument('--output',required=True); args=parser.parse_args()
out=Path(args.output); out.mkdir(parents=True,exist_ok=False)

def save(name,value):
    (out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

started=datetime.now(timezone.utc).isoformat()
corpus=json.loads((ROOT/'benchmarks/mutations/v2/corpus.json').read_text(encoding='utf-8'))
if corpus != build_corpus(): raise RuntimeError('Stored corpus differs from generator')
check=verify_corpus(corpus)
test=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,
                    capture_output=True,text=True,encoding='utf-8')
(out/'tests.txt').write_text(test.stdout+test.stderr,encoding='utf-8')
plans=[]
for case in corpus['cases']:
    if not case['expected']['apiValid']: continue
    plan=build_plan(corpus['tam'],'change-aware',corpus['baseline'],case['after'],baseline_tam=corpus['tam'])
    save(case['id']+'-plan.json',plan)
    selected={r['relationId'] for r in plan['selectedRelations']}
    plans.append({'caseId':case['id'],'selectedRelations':len(selected),'totalRelations':len(corpus['tam']['relations']),
                  'expectedAffectedRelations':case['expected']['affectedRelationIds'],
                  'missedExpectedAffectedRelations':sorted(set(case['expected']['affectedRelationIds'])-selected),
                  'executionStatus':plan['executionStatus']})
save('planner-compatibility.json',{'groundTruthSuppliedToPlanner':False,'cases':plans,
                                  'interpretation':'Static contract check; not measured detector recall or runtime reduction.'})
paths=list((ROOT/'src').rglob('*.py'))+list((ROOT/'tests').glob('*.py'))+list((ROOT/'benchmarks/mutations/v2').rglob('*.json'))
paths+=list((ROOT/'scripts').glob('*s3*.py'))
save('file-hashes.json',{str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)})
save('verification.json',{'startedAt':started,'endedAt':datetime.now(timezone.utc).isoformat(),
                         'corpus':check,'unitTestExitCode':test.returncode,
                         'plannerContractPassed':all(not p['missedExpectedAffectedRelations'] for p in plans),
                         'runtimeExecuted':False})
print(json.dumps({'testsExitCode':test.returncode,'corpus':check,'plans':len(plans)},indent=2))
sys.exit(test.returncode or int(any(p['missedExpectedAffectedRelations'] for p in plans)))
