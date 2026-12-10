"""Read-only local APT index selection check; does not run update/install."""
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
prefix = ['wsl.exe', '-d', 'Ubuntu-22.04', '--', 'apt-get']
options = ['-o', 'Acquire::Languages=none',
           '-o', 'Acquire::IndexTargets::deb::CNF::DefaultEnabled=false',
           '-o', 'Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false']

def inspect(name, flags):
    command = prefix + flags + ['indextargets']
    response = subprocess.run(command, capture_output=True, text=True, check=True, timeout=30)
    records = []
    for block in response.stdout.strip().split('\n\n'):
        values = dict(line.split(': ', 1) for line in block.splitlines() if ': ' in line)
        if values:
            records.append(values)
    (root / (name + '.json')).write_text(json.dumps({'command': command, 'records': records}, indent=2))
    return records

before, after = inspect('before', []), inspect('after', options)
packages = lambda rows: sorted(r['URI'] for r in rows if r.get('Identifier') == 'Packages')
assert packages(before) and packages(before) == packages(after), 'Package selection changed'
types = sorted({r.get('Identifier') for r in after})
assert 'CNF' not in types and 'Translations' not in types, types
result = {'platform': 'local Ubuntu 22.04, not the AWS Ubuntu 24.04 host',
          'packageUrisUnchanged': True, 'packageIndexCount': len(packages(after)),
          'beforeCount': len(before), 'afterCount': len(after), 'remainingTypes': types,
          'networkDownloadExecuted': False, 'runtimeSpeedupMeasured': False}
(root / 'result.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result))
