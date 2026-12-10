"""Read-only lab observation; preserve each response in a separate file."""
import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('lab', ROOT / 'scripts/aws_ci_lab.py')
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
os.environ['AWS_PROFILE'] = 'netpolguard-team'
instance = 'i-0bfa82a14fdbee644'
run = '48559125805-1'
found = lab.instances(lab.filters(run))
if len(found) != 1 or found[0]['InstanceId'] != instance or not lab.owned(found[0], run):
    raise SystemExit('Lab identity mismatch')
if found[0]['State']['Name'] != 'running':
    raise SystemExit('Lab is not running; do not restart it')
command = """python3 - <<'PY'
import json, pathlib
root=pathlib.Path('/opt/netpolguard-lab')
data={}
for name in ['bootstrap-status','runtime-exit-code','runtime/teastore-remediation-under/progress.json','runtime/teastore-remediation-under/verification.json']:
 p=root/name
 if p.exists():
  value=p.read_text()
  if name.endswith('.json'):
   value=json.loads(value)
   if 'commands' in value:
    value['commands']=[{k:v for k,v in c.items() if k!='argv'} for c in value['commands']]
  data[name]=value
p=pathlib.Path('/var/log/netpolguard/bootstrap.log')
if p.exists(): data['bootstrapTail']=p.read_text(errors='replace').splitlines()[-15:]
print(json.dumps(data))
PY"""
command_id = lab.send(instance, command, 30)
result = lab.wait_command(instance, command_id, 90)
record = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'instanceId': instance,
          'run': run, 'commandId': command_id, 'command': command, 'response': result}
path = Path(__file__).parent / ('observation-' + command_id + '.json')
path.write_text(json.dumps(record, indent=2), encoding='utf-8')
print(result.get('StandardOutputContent', ''))
print(result.get('StandardErrorContent', ''))

