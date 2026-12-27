"""Offline Git fixture for the four pinned trials, never posts a review."""
from scripts.gemini_review import PINS, prepare, verified, save, read
import sys
from contextlib import chdir
from tempfile import TemporaryDirectory
from pathlib import Path
import subprocess, yaml, os
data=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
if not __debug__:
 raise ValueError('Enable assertions')
dest.mkdir()
env=os.environ.copy()
for k in ('name','email'):
 val=subprocess.check_output(['git','config','user.'+k],text=True).strip()
 for who in ('AUTHOR','COMMITTER'):env['GIT_'+who+'_'+k.upper()]=val
def git(*args):return subprocess.check_output(['git',*args],env=env,text=True,stderr=subprocess.PIPE).strip()
for case,pin in PINS.items():
 ev=verified(data/(case+'-'+pin['patch']),case)
 with TemporaryDirectory() as temp,chdir(temp):
  git('init','-q')
  git('commit','--allow-empty','-q','-m','Start empty fixture')
  empty=git('rev-parse','HEAD')
  name='policy.yaml'
  original=read(data/(case+'-'+pin['patch'])/'before.json')
  baseline,=[x for x in original['items'] if x['kind']=='NetworkPolicy'
             and x['metadata']==ev[1]['before']['metadata']]
  Path(name).write_text(yaml.safe_dump(baseline,sort_keys=False))
  git('add',name)
  git('commit','-q','-m','Record baseline policy')
  base=git('rev-parse','HEAD')
  Path(name).write_text(yaml.safe_dump(ev[1]['before'],sort_keys=False))
  git('add',name)
  git('commit','-q','-m','Record synthetic policy before correction')
  sha=git('rev-parse','HEAD')
  d=dest/case
  prepare(sha,name,*ev,d)
  (d/'before.yaml').write_bytes(Path(name).read_bytes())
  save(d/'evidence.json',ev[2])
  assert read(d/'review.json')['posted'] is False
  suggestion=(d/'suggestion.md').read_text()
  assert yaml.safe_load('\n'.join(suggestion.splitlines()[1:-1]))==ev[1]['after']
  try:
   prepare(sha,name,*ev,d/'inline',base=base)
  except ValueError as exc:
   if 'outside one visible hunk' not in str(exc):raise
   print(case, 'manual review required')
  else:
   meta=read(d/'inline/review.json')
   lines=Path(name).read_text().splitlines()
   lines[meta['startLine']-1:meta['endLine']]=(d/'inline/suggestion.md').read_text().splitlines()[1:-1]
   assert yaml.safe_load('\n'.join(lines))==ev[1]['after']
   print(case, 'inline',meta['startLine'],meta['endLine'])
  prepare(sha,name,*ev,d/'added',base=empty)
  added=read(d/'added/review.json')
  lines=Path(name).read_text().splitlines()
  lines[added['startLine']-1:added['endLine']]=(d/'added/suggestion.md').read_text().splitlines()[1:-1]
  assert yaml.safe_load('\n'.join(lines))==ev[1]['after']
  assert added['base']==empty and added['posted'] is False
  print(case,'added file',added['startLine'],added['endLine'])
  git('commit','--allow-empty','-q','-m','Advance test branch')
  try:prepare(sha,name,*ev,d/'stale')
  except ValueError as exc:assert 'Checkout differs' in str(exc)
  else:raise ValueError('Wrong commit accepted')
  save(d/'checks.json',dict(matchesVerifiedPolicy=True,staleHeadRejected=True,posted=False))
  print(case, 'suggestion verified, stale commit rejected')
