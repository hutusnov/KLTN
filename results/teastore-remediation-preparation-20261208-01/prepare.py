"""Prepare a candidate from frozen TeaStore evidence; never contact Kubernetes."""
import hashlib
import json
import shutil
from pathlib import Path
from netpolguard.experiments.runner import compile_mutant
from netpolguard.mutations.corpus import resource_key

root = Path(__file__).resolve().parent
source = Path('results/teastore-locked-pair-4-47855627374/lab/evidence/runtime/teastore-pair/pair-04/full-matrix').resolve()
inputs = root / 'inputs'
inputs.mkdir(exist_ok=False)
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
tam = read(source / 'inputs/tam.json')
case = next(c for c in read(source / 'inputs/cases.json') if c['id'] == 'peer-mismatch')
policies = compile_mutant(read(source / 'inputs/baseline.json')['items'], tam, case, 'kltn-s4-teastore')
target = next(p for p in policies if resource_key(p) == case['mutation']['resource'])
for name in ['tam.json', 'oam.json', 'report.json']:
    shutil.copyfile(source / 'raw/peer-mismatch/mutant' / name, inputs / name)
for name, value in [('policy.json', target), ('all-mutant-policies.json', policies), ('case.json', case)]:
    (inputs / name).write_text(json.dumps(value, indent=2), encoding='utf-8')
receipt = {'sourceRun': '47855627374', 'sourceDirectory': str(source),
           'targetRelationId': 'r010', 'runtimeExecuted': False, 'independentEvaluation': False,
           'inputSha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs.iterdir()}}
(root / 'preparation.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print(json.dumps(receipt, indent=2))
