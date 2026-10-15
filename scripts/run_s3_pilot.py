"""Independent TCP micro-fixture pilot. Does not import the detector/probe engine.

The corpus must exist before execution. This script never changes its labels.
All commands, errors, timing, manifests and telemetry are retained in a new run.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
NAMESPACES = ('kltn-s3-a', 'kltn-s3-b')
SOCKET_SCRIPT = r'''
import json,socket,sys,time
from datetime import datetime,timezone
requests=json.loads(sys.argv[1]); results=[]
for request in requests:
 for attempt in range(int(sys.argv[2])):
  s=socket.socket();s.settimeout(1.0);s.bind(('0.0.0.0',0))
  row=dict(request,attempt=attempt+1,sourcePort=s.getsockname()[1],startedAt=datetime.now(timezone.utc).isoformat())
  try:
   s.connect((request['ip'],request['port']));row['outcome']='connected';row['payload']=s.recv(32).decode()
  except socket.timeout: row['outcome']='timeout'
  except OSError as exc: row['outcome']='error';row['error']=str(exc)
  finally: row['endedAt']=datetime.now(timezone.utc).isoformat();s.close()
  results.append(row)
print(json.dumps(results))
'''


def utc():
    return datetime.now(timezone.utc).isoformat()


def normalized_repository(repository):
    """Policy order is not semantic; revision and individual rule content are."""
    return repository['revision'], sorted(json.dumps(rule,sort_keys=True) for rule in json.loads(repository['policy']))


def decode_hubble(text):
    envelopes = [json.loads(line) for line in text.splitlines() if line.strip()]
    return ([event['flow'] for event in envelopes if 'flow' in event],
            [event for event in envelopes if 'flow' not in event])


def api_result_matches(case_id, expected_valid, record):
    if expected_valid:
        return record['exitCode'] == 0
    field = {'S3-022':'port', 'S3-023':'protocol'}.get(case_id)
    return (field is not None and record['exitCode'] != 0 and 'invalid' in record['stderr'].lower()
            and field in record['stderr'] and 'api-ingress' in record['stderr'])


class Pilot:
    def __init__(self, args):
        self.args = args
        self.out = Path(args.output).resolve()
        self.out.mkdir(parents=True, exist_ok=False)
        self.raw = self.out/'raw'; self.raw.mkdir()
        self.kube = ['kubectl','--kubeconfig',args.kubeconfig,'--context',args.context]
        self.seq = 0
        self.lock = threading.Lock()
        self.owned = []
        self.report = {'startedAt':utc(), 'context':args.context, 'kind':'IndependentMutationPilot',
                       'detectorExecuted':False, 'humanReview':'pending', 'mainEvaluationEligible':False,
                       'apiChecks':[], 'baselines':[], 'cases':[], 'cleanup':[], 'errors':[]}
        self.corpus = json.loads(Path(args.corpus).read_text(encoding='utf-8'))
        self.save('corpus-frozen.json',self.corpus)
        self.report['corpusFileSha256'] = hashlib.sha256(Path(args.corpus).read_bytes()).hexdigest()
        self.report['scriptSha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        (self.out/'runner-source.py').write_bytes(Path(__file__).read_bytes())
        self.tam = self.corpus['tam']

    def save(self, name, value):
        path = self.out/name
        if path.exists():
            raise RuntimeError('Refusing to overwrite evidence: ' + str(path))
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    def call(self, argv, *, stdin=None, allow_error=False, timeout=90):
        with self.lock:
            self.seq += 1; number = self.seq
        record = {'command':self.kube+argv,'startedAt':utc()}
        try:
            p = subprocess.run(self.kube+argv, input=stdin, capture_output=True, text=True,
                               encoding='utf-8', timeout=timeout, cwd=ROOT)
            record.update(exitCode=p.returncode, stdout=p.stdout, stderr=p.stderr)
        except Exception as exc:
            record.update(exitCode=-1,stdout='',stderr=str(exc))
        record['endedAt'] = utc()
        if stdin is not None: record['stdin'] = stdin
        self.save(f'raw/{number:05}.json',record)
        if record['exitCode'] and not allow_error:
            raise RuntimeError(f"Command failed; raw/{number:05}.json: {record['stderr'][:250]}")
        return record

    def get(self, argv):
        return json.loads(self.call(argv)['stdout'])

    def agent(self, argv):
        return self.get(['exec','-n','kube-system',self.agent_name,'-c','cilium-agent','--']+argv)

    def snapshot(self, docs, label):
        # Every policy is recreated so imported UIDs prove the exact new API snapshot.
        for ns in NAMESPACES:
            self.call(['delete','networkpolicy','--all','-n',ns,'--wait=true'])
        payload = {'apiVersion':'v1','kind':'List','items':docs}
        self.save(label+'/desired.json',payload)
        self.call(['apply','-f','-'],stdin=json.dumps(payload))
        for ns in NAMESPACES:
            self.call(['wait','pod','--all','-n',ns,'--for=condition=Ready','--timeout=180s'],timeout=195)
        return self.barrier(docs, label)

    def inventory(self):
        items = []
        for ns in NAMESPACES:
            items += self.get(['get','pods','-n',ns,'-o','json'])['items']
        return {p['metadata']['name']:p for p in items}

    def barrier(self, docs, label):
        expected_pods = {o['metadata']['name']:o for o in docs if o['kind']=='Pod'}
        namespace_labels = {o['metadata']['name']:o['metadata']['labels'] for o in docs if o['kind']=='Namespace'}
        policies = []
        for ns in NAMESPACES:
            policies += self.get(['get','networkpolicy','-n',ns,'-o','json'])['items']
        expected_uids = {p['metadata']['uid'] for p in policies}
        deadline = time.monotonic()+90
        last_error = ''
        while time.monotonic() < deadline:
            repo = self.agent(['cilium-dbg','policy','get','-o','json'])
            rules = json.loads(repo['policy'])
            imported_uids = set()
            for rule in rules:
                labels = {x['key']:x['value'] for x in rule.get('labels',[])}
                if labels.get('io.cilium.k8s.policy.namespace') in NAMESPACES:
                    imported_uids.add(labels.get('io.cilium.k8s.policy.uid'))
            endpoints = self.agent(['cilium-dbg','endpoint','list','-o','json'])
            pods = self.inventory()
            checked = []
            try:
                assert imported_uids == expected_uids, 'Imported policy UID set differs'
                assert set(pods) == set(expected_pods), 'Unexpected/missing fixture pods'
                for name, pod in pods.items():
                    status = pod['status']; meta = pod['metadata']; desired = expected_pods[name]['metadata']
                    assert status['phase']=='Running' and all(c['ready'] for c in status['containerStatuses'])
                    assert all(meta['labels'].get(k)==v for k,v in desired['labels'].items())
                    found = [e for e in endpoints if e['status'].get('external-identifiers',{}).get('pod-name') == meta['namespace']+'/'+name]
                    assert len(found)==1, 'Ambiguous/missing Cilium endpoint'
                    ep = found[0]['status']; identity_labels = set(ep['identity']['labels'])
                    assert ep['state']=='ready', 'Endpoint not ready'
                    assert ep['policy']['realized']['policy-revision'] >= repo['revision'], 'Policy not realized'
                    assert all('k8s:'+k+'='+v in identity_labels for k,v in desired['labels'].items()), 'Pod identity labels stale'
                    assert all('k8s:io.cilium.k8s.namespace.labels.'+k+'='+v in identity_labels
                               for k,v in namespace_labels[meta['namespace']].items()), 'Namespace identity labels stale'
                    assert any(a.get('ipv4')==status['podIP'] for a in ep['networking']['addressing'])
                    checked.append({'name':name,'uid':meta['uid'],'ip':status['podIP'], 'labels':meta['labels'],
                                    'namespace':meta['namespace'],'node':pod['spec']['nodeName'],
                                    'restarts':[c['restartCount'] for c in status['containerStatuses']],
                                    'imageIDs':[c['imageID'] for c in status['containerStatuses']],
                                    'endpointId':found[0]['id'],'identity':ep['identity']['id']})
                latest = self.agent(['cilium-dbg','policy','get','-o','json'])
                # Cilium may return the same unordered policy set in a new order.
                assert normalized_repository(repo) == normalized_repository(latest), 'Repository changed during barrier'
                result = {'timeUTC':utc(),'repositoryRevision':repo['revision'],'policyUIDs':sorted(expected_uids),
                          'pods':sorted(checked,key=lambda p:p['name'])}
                self.save(label+'/barrier.json',result)
                return result
            except (AssertionError,KeyError) as exc:
                last_error = str(exc)
                time.sleep(1)
        raise RuntimeError('Cilium barrier timeout: '+last_error)

    def sockets(self, pod, requests, attempts):
        rows = self.get(['exec','-n',pod['namespace'],pod['name'],'-c','fixture','--','python','-c',
                         SOCKET_SCRIPT,json.dumps(requests),str(attempts)])
        for row in rows: row['source'] = pod['name']; row['sourceIP'] = pod['ip']
        return rows

    def listeners(self, pods):
        destinations = sorted({r['destination'] for r in self.tam['relations']})
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures = [pool.submit(self.sockets,pods[name],[{'relationId':'listener-'+name+'-'+str(port),'ip':'127.0.0.1','port':port}
                         for port in (8080,8081)],1) for name in destinations]
            rows = [row for f in futures for row in f.result()]
        if not all(r['outcome']=='connected' and r.get('payload')=='fixture-ok' for r in rows):
            raise RuntimeError('Local listener control failed')
        return rows

    def measure(self, docs, barrier, label, attempts):
        pods = {p['name']:p for p in barrier['pods']}
        controls_before = self.listeners(pods)
        requests = {}
        for r in self.tam['relations']:
            requests.setdefault(r['source'],[]).append({'relationId':r['id'],'ip':pods[r['destination']]['ip'],
                                                       'destination':r['destination'],'port':r['port']})
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = [pool.submit(self.sockets,pods[src],reqs,attempts) for src,reqs in requests.items()]
            samples = [row for f in futures for row in f.result()]
        controls_after = self.listeners(pods)
        # All timestamps below originate in the same Docker VM as Hubble.
        start, end = min(r['startedAt'] for r in samples), max(r['endedAt'] for r in samples)
        raw = self.call(['exec','-n','kube-system',self.agent_name,'-c','cilium-agent','--','hubble','observe',
                         '--server','unix:///var/run/cilium/hubble.sock','--since',start,'--until',end,
                         '--verdict','DROPPED','--drop-reason-desc','POLICY_DENIED','--protocol','tcp',
                         '--last','10000','--output','json'])
        events, notices = decode_hubble(raw['stdout'])
        self.save(label+'/hubble.json',events)

        def matched(row, flow):
            tcp = flow.get('l4',{}).get('TCP',{}); ip = flow.get('IP',{})
            stamp = re.sub(r'\.(\d+)',lambda m:'.'+m[1][:6].ljust(6,'0'),flow.get('time',''))
            try: within = datetime.fromisoformat(row['startedAt']) <= datetime.fromisoformat(stamp.replace('Z','+00:00')) <= datetime.fromisoformat(row['endedAt'])
            except ValueError: return False
            src, dst = pods[row['source']], pods[row['destination']]
            return (within and flow.get('verdict')=='DROPPED' and flow.get('drop_reason_desc')=='POLICY_DENIED'
                    and ip.get('source')==row['sourceIP'] and ip.get('destination')==row['ip']
                    and tcp.get('source_port')==row['sourcePort'] and tcp.get('destination_port')==row['port']
                    and tcp.get('flags',{}).get('SYN') is True and not tcp.get('flags',{}).get('ACK',False)
                    and flow.get('source',{}).get('pod_name')==src['name'] and flow.get('source',{}).get('namespace')==src['namespace']
                    and flow.get('destination',{}).get('pod_name')==dst['name'] and flow.get('destination',{}).get('namespace')==dst['namespace'])

        for row in samples:
            matches = [i for i,flow in enumerate(events) if matched(row,flow)]
            row['policyDropEventIndices'] = matches
            row['observed'] = ('allow' if row['outcome']=='connected' and row.get('payload')=='fixture-ok'
                               else 'deny' if row['outcome']=='timeout' and matches else 'inconclusive')
        after = self.barrier(docs,label+'/after')
        stable = all(after[k]==barrier[k] for k in ('repositoryRevision','policyUIDs','pods'))
        observations = {}
        for relation in self.tam['relations']:
            values = {r['observed'] for r in samples if r['relationId']==relation['id']}
            observations[relation['id']] = values.pop() if len(values)==1 and stable else 'inconclusive'
        result = {'startedAt':start,'endedAt':end,'attemptsPerRelation':attempts,'independentRuns':1,
                  'identityAndPolicyStable':stable,'listenerControlsBefore':controls_before,'listenerControlsAfter':controls_after,
                  'samples':samples,'observations':observations,'telemetryNotices':notices,
                  'limitations':['Local listener controls are not independent network witnesses.',
                                 'This is a direct-source TCP pilot, not a detector execution or accepted evaluation.']}
        self.save(label+'/measurement.json',result)
        return result

    def execute(self):
        try:
            from netpolguard.mutations import verify_corpus
            self.report['corpusCheck'] = verify_corpus(self.corpus)
            self.save('versions.json',self.get(['version','-o','json']))
            agents = self.get(['get','pods','-n','kube-system','-l','k8s-app=cilium','-o','json'])['items']
            nodes = self.get(['get','nodes','-o','json'])['items']
            cluster_policies = self.get(['get','ciliumclusterwidenetworkpolicies','-o','json'])
            self.save('clusterwide-policies.json',cluster_policies)
            if cluster_policies['items']:
                raise RuntimeError('Clusterwide Cilium policies could confound this fixture')
            if len(agents)!=1 or len(nodes)!=1:
                raise RuntimeError('This pilot supports exactly one node/Cilium agent')
            self.agent_name = agents[0]['metadata']['name']; self.save('cilium-agent.json',agents[0])
            for ns in NAMESPACES:
                record = self.call(['get','namespace',ns,'--ignore-not-found','-o','json'])
                if record['stdout'].strip():
                    raise RuntimeError('Refusing to modify preexisting namespace '+ns)
            for obj in self.corpus['baseline']:
                if obj['kind']=='Namespace':
                    self.call(['create','-f','-'],stdin=json.dumps(obj)); self.owned.append(obj['metadata']['name'])
            self.call(['apply','-f','-'],stdin=json.dumps({'apiVersion':'v1','kind':'List','items':self.corpus['baseline']}))
            for case in self.corpus['cases']:
                # API rejection is only accepted for the expected field validation error.
                record = self.call(['apply','--dry-run=server','-f','-'],stdin=json.dumps(
                    {'apiVersion':'v1','kind':'List','items':case['after']}),allow_error=True)
                valid = case['expected']['apiValid']
                passed = api_result_matches(case['id'],valid,record)
                self.report['apiChecks'].append({'id':case['id'],'expectedValid':valid,'exitCode':record['exitCode'],'passed':passed})
            if not all(r['passed'] for r in self.report['apiChecks']):
                raise RuntimeError('API acceptance differs from authored labels')
            baseline = self.corpus['baseline']
            intent = {r['id']:r['expected'] for r in self.tam['relations']}
            for repeat in range(1,4):
                label = 'baseline-'+str(repeat)
                barrier = self.snapshot(baseline,label)
                result = self.measure(baseline,barrier,label,3)
                ok = result['observations']==intent
                self.report['baselines'].append({'id':label,'passed':ok})
                if not ok: raise RuntimeError('Baseline verification failed: '+label)
                print(label+' verified',flush=True)
            for case in self.corpus['cases']:
                if not case['expected']['apiValid']: continue
                cid = case['id']
                label = cid+'/restored-baseline'
                barrier = self.snapshot(baseline,label)
                base = self.measure(baseline,barrier,label,1)
                if base['observations']!=intent:
                    raise RuntimeError('Baseline restoration failed: '+cid)
                barrier = self.snapshot(case['after'],cid+'/mutant')
                result = self.measure(case['after'],barrier,cid+'/mutant',3)
                labels = {rid:'inconclusive' if value=='inconclusive' else 'match' if value==intent[rid]
                          else 'under-permission' if intent[rid]=='allow' else 'over-permission'
                          for rid,value in result['observations'].items()}
                row = {'id':cid,'observedLabels':labels,'expectedLabels':case['expected']['labels'],
                       'passed':labels==case['expected']['labels'],'measurement':cid+'/mutant/measurement.json'}
                self.report['cases'].append(row)
                print(cid+': '+('confirmed' if row['passed'] else 'DISAGREEMENT'),flush=True)
            barrier = self.snapshot(baseline,'final-baseline')
            final = self.measure(baseline,barrier,'final-baseline',3)
            self.report['finalBaselinePassed'] = final['observations']==intent
        except Exception as exc:
            self.report['errors'].append(str(exc))
            print(str(exc),file=sys.stderr,flush=True)
        finally:
            for ns in self.owned:
                record = self.call(['delete','namespace',ns,'--wait=true','--timeout=120s'],allow_error=True,timeout=135)
                self.report['cleanup'].append({'namespace':ns,'exitCode':record['exitCode']})
            self.report['endedAt']=utc()
            self.report['passed'] = (not self.report['errors'] and len(self.report['cases'])==23
                                     and all(c['passed'] for c in self.report['cases'])
                                     and self.report.get('finalBaselinePassed') is True
                                     and all(c['exitCode']==0 for c in self.report['cleanup']))
            self.save('summary.json',self.report)
        return 0 if self.report['passed'] else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--corpus',default='benchmarks/mutations/v2/corpus.json')
    parser.add_argument('--context',required=True)
    parser.add_argument('--kubeconfig',required=True)
    parser.add_argument('--output',required=True)
    sys.exit(Pilot(parser.parse_args()).execute())
