"""Bounded EC2 lab lifecycle via AWS CLI; preserve evidence before termination."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = '121378765151'
REGION = 'ap-southeast-2'
TAGS = {'Project': 'NetPolGuard', 'Environment': 'github-ci'}
REMOTE = '/opt/netpolguard-lab'


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2), encoding='utf-8')


def aws(service, operation, payload=None, mutate=False):
    if mutate:
        identity = aws('sts', 'get-caller-identity')
        if identity['Account'] != PROJECT:
            raise RuntimeError('Wrong AWS project; refusing mutation')
    command = [os.environ.get('AWS_CLI', 'aws'), service, operation,
               '--region', REGION, '--output', 'json', '--no-cli-pager']
    if payload:
        command += ['--cli-input-json', json.dumps(payload)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout) if result.stdout.strip() else {}


def instances(filters):
    return [i for r in aws('ec2', 'describe-instances', {'Filters': filters})['Reservations']
            for i in r['Instances']]


def filters(run=None):
    items = [{'Name': 'tag:' + k, 'Values': [v]} for k, v in TAGS.items()]
    if run:
        items.append({'Name': 'tag:Run', 'Values': [run]})
    return items


def owned(instance, run):
    tags = {t['Key']: t['Value'] for t in instance.get('Tags', [])}
    return all(tags.get(k) == v for k, v in {**TAGS, 'Run': run}.items())


def launch_request(config, run, user_data):
    if not re.fullmatch(r'[0-9]+-[0-9]+', run):
        raise ValueError('Run must be GitHub run_id-run_attempt')
    tags = [{'Key': k, 'Value': v} for k, v in {**TAGS, 'Run': run}.items()]
    return {'ImageId': config['image'], 'InstanceType': 'm7i-flex.large',
            'MinCount': 1, 'MaxCount': 1, 'ClientToken': 'netpolguard-' + run,
            'IamInstanceProfile': {'Name': 'NetPolGuardCiInstanceProfile'},
            'NetworkInterfaces': [{'DeviceIndex': 0, 'SubnetId': config['subnet'],
                'Groups': [config['securityGroup']], 'AssociatePublicIpAddress': True,
                'DeleteOnTermination': True}],
            'BlockDeviceMappings': [{'DeviceName': '/dev/sda1', 'Ebs': {
                'VolumeSize': 30, 'VolumeType': 'gp3', 'Encrypted': True, 'DeleteOnTermination': True}}],
            'MetadataOptions': {'HttpTokens': 'required', 'HttpPutResponseHopLimit': 1},
            'InstanceInitiatedShutdownBehavior': 'stop',
            'UserData': base64.b64encode(user_data.encode()).decode(),
            'TagSpecifications': [{'ResourceType': resource, 'Tags': tags}
                                  for resource in ('instance', 'volume')]}


def provision(out, run, *, extended_remediation=False):
    # Refuse another lab, including stopped machines retaining unexported evidence.
    live = instances(filters() + [{'Name': 'instance-state-name',
                                  'Values': ['pending', 'running', 'stopping', 'stopped']}])
    if live:
        raise RuntimeError('Existing CI lab requires recovery before a new run')
    config = json.loads((ROOT / 'infra/aws/ci-config.json').read_text())
    bootstrap = (ROOT / 'infra/aws/bootstrap-lab.sh').read_text()
    if extended_remediation:
        if bootstrap.count("'+90 minutes'") != 1:
            raise ValueError('Expected bounded shutdown timer is missing')
        bootstrap = bootstrap.replace("'+90 minutes'", "'+120 minutes'").replace('after 90 minutes', 'after 120 minutes')
    request = launch_request(config, run, bootstrap)
    write(out / 'launch-request.json', request)
    instance = aws('ec2', 'run-instances', request, mutate=True)['Instances'][0]
    write(out / 'instance.json', instance)
    print('Created', instance['InstanceId'], flush=True)
    return instance['InstanceId']


def send(instance_id, command, timeout=120):
    response = aws('ssm', 'send-command', {'InstanceIds': [instance_id],
        'DocumentName': 'AWS-RunShellScript', 'TimeoutSeconds': 60,
        'Parameters': {'commands': [command], 'executionTimeout': [str(timeout)]}}, mutate=True)
    return response['Command']['CommandId']


def wait_command(instance_id, command_id, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            result = aws('ssm', 'get-command-invocation', {
                'InstanceId': instance_id, 'CommandId': command_id})
        except RuntimeError as exc:
            if 'InvocationDoesNotExist' not in str(exc):
                raise
        else:
            if result['Status'] in ('Success', 'Failed', 'Cancelled', 'TimedOut'):
                return result
        time.sleep(3)
    raise TimeoutError('SSM command exceeded local deadline')


def remote(instance_id, command, timeout=120):
    result = wait_command(instance_id, send(instance_id, command, timeout), timeout + 90)
    if result['Status'] != 'Success':
        raise RuntimeError('SSM failed: ' + result.get('StandardErrorContent', '')[-1500:])
    return result['StandardOutputContent'].strip()


def wait_ready(instance_id):
    deadline = time.monotonic() + 1200
    while time.monotonic() < deadline:
        nodes = aws('ssm', 'describe-instance-information', {
            'Filters': [{'Key': 'InstanceIds', 'Values': [instance_id]}]})['InstanceInformationList']
        if nodes and nodes[0]['PingStatus'] == 'Online':
            state = remote(instance_id, f'cat {REMOTE}/bootstrap-status 2>/dev/null || true')
            print('Bootstrap:', state, flush=True)
            if state == 'READY':
                return
            if state == 'FAILED':
                raise RuntimeError('Bootstrap failed; exporting diagnostics')
        time.sleep(20)
    raise TimeoutError('Bootstrap deadline exceeded')


def upload_source(instance_id, out, source_ref='HEAD', *, extended_batch=False):
    archive = out / 'source.tar.gz'
    commit = subprocess.check_output(['git', 'rev-parse', source_ref + '^{commit}'], cwd=ROOT, text=True).strip()
    extra_paths = ['benchmarks/extended-candidates-v2',
                   'benchmarks/applications/online-boutique/source-lock.json',
                   'benchmarks/applications/online-boutique/image-lock.json'] if extended_batch else []
    subprocess.run(['git', 'archive', '--format=tar.gz', '-o', str(archive), commit,
                    'src', 'scripts', 'examples/runtime',
                    'experiments/configs/remediation-multiport-development',
                    'benchmarks/applications/teastore/generated',
                    'benchmarks/applications/teastore/source-lock.json',
                    'benchmarks/applications/teastore/image-lock.json',
                    'pyproject.toml', 'requirements.lock'] + extra_paths,
                   cwd=ROOT, check=True, timeout=60)
    raw = archive.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    gate_runner = (ROOT / 'scripts/run_s2_lab.py').read_bytes()
    (out / 'gate-runner.py').write_bytes(gate_runner)
    write(out / 'source.json', {'sha256': digest, 'commit': commit,
                              'controllerCommit': os.environ.get('GITHUB_SHA'),
                              'gateRunnerSha256': hashlib.sha256(gate_runner).hexdigest(),
                              'run': os.environ.get('GITHUB_RUN_ID')})
    remote(instance_id, f'mkdir -p {REMOTE}/upload {REMOTE}/source')
    encoded = base64.b64encode(raw).decode()
    for i, offset in enumerate(range(0, len(encoded), 16000)):
        remote(instance_id, f"printf '%s' '{encoded[offset:offset+16000]}' > {REMOTE}/upload/{i:05d}")
    remote(instance_id, f"set -e; cat {REMOTE}/upload/* | base64 -d > {REMOTE}/source.tar.gz; "
           f"echo '{digest}  {REMOTE}/source.tar.gz' | sha256sum -c -; "
           f"tar -xzf {REMOTE}/source.tar.gz -C {REMOTE}/source")
    # Use reviewed orchestration from the controller, never a PR-supplied gate script.
    encoded_runner = base64.b64encode(gate_runner).decode()
    remote(instance_id, f"printf '%s' '{encoded_runner}' | base64 -d > {REMOTE}/source/scripts/run_s2_lab.py")


def pair_index():
    value = os.environ.get('NPG_PAIR_INDEX', '0')
    if not re.fullmatch('[0-6]', value):
        raise ValueError('Pair index must be 0..6')
    return value


def batch_parameters():
    values = (os.environ.get('NPG_BATCH_APP', ''), os.environ.get('NPG_BATCH_STRATEGY', ''), os.environ.get('NPG_BATCH_INDEX', ''))
    if values[0] not in ('teastore', 'online-boutique') or values[1] not in ('full-matrix', 'change-aware') or values[2] not in ('1', '2', '3'):
        raise ValueError('Invalid diagnostic batch parameters')
    return values


def execute_lab(instance_id, suite='regression'):
    if suite not in ('regression', 'remediation', 'remediation-model', 'remediation-multiport', 'teastore-calibration', 'teastore-pair', 'teastore-remediation-under', 'teastore-remediation-over', 'rq-batch'):
        raise ValueError('Unknown runtime suite')
    runner = 'run_remediation_lab.py' if suite.startswith('remediation') else 'run_s2_lab.py'
    destination = REMOTE + '/runtime/remediation' if suite.startswith('remediation') else REMOTE + '/runtime'
    if suite == 'remediation-multiport':
        runner = 'run_multiport_lab.py'
        destination = REMOTE + '/runtime/remediation-multiport'
    if suite == 'teastore-calibration':
        runner = 'run_teastore_calibration.py'
        destination = REMOTE + '/runtime/teastore-calibration'
    extra = ' --proposals examples/runtime/model-proposals' if suite == 'remediation-model' else ''
    if suite == 'rq-batch':
        app, strategy, batch = batch_parameters()
        runner = 'run_extended_batch.py'
        destination = REMOTE + '/runtime/rq-batch'
        extra = f' --execute --application {app} --strategy {strategy} --batch {batch}'
    if suite == 'teastore-pair':
        runner = 'run_teastore_pair.py'
        destination = REMOTE + '/runtime/teastore-pair'
        extra = ' --pair-index ' + pair_index()
    if suite in ('teastore-remediation-under', 'teastore-remediation-over'):
        runner = 'run_teastore_remediation.py'
        destination = REMOTE + '/runtime/' + suite
        case = 'peer-mismatch' if suite.endswith('-under') else 'extra-peer'
        extra = ' --bundle benchmarks/applications/teastore/generated --case ' + case
    command = f'''set -eu
cd {REMOTE}/source
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock > {REMOTE}/install.log 2>&1
.venv/bin/python -m pip install --no-deps . >> {REMOTE}/install.log 2>&1
set +e
.venv/bin/python scripts/{runner} --context kind-netpolguard-aws --kubeconfig /root/.kube/netpolguard-aws --output {destination}{extra} > {REMOTE}/runtime.log 2>&1
code=$?
printf '%s' "$code" > {REMOTE}/runtime-exit-code
exit "$code"
'''
    runtime_limit = 5100 if suite in ('teastore-remediation-under', 'teastore-remediation-over') else 2100
    command_id = send(instance_id, command, runtime_limit)
    return wait_command(instance_id, command_id, runtime_limit + 90)


def collect(instance_id, out):
    # Only result/log paths, never kubeconfig, credential files or the entire host.
    script = f'''import base64, hashlib, json, pathlib, tarfile
root=pathlib.Path('{REMOTE}')
archive=root/'evidence.tar.gz'
with tarfile.open(archive, 'w:gz') as tar:
 for name in ['runtime','runtime.log','runtime-exit-code','install.log','bootstrap-status']:
  path=root/name
  if path.exists(): tar.add(path, arcname=name)
 logs=pathlib.Path('/var/log/netpolguard')
 if logs.exists(): tar.add(logs, arcname='bootstrap')
raw=archive.read_bytes()
data=base64.b64encode(raw).decode()
chunks=root/'chunks'
chunks.mkdir(exist_ok=True)
for i, offset in enumerate(range(0,len(data),16000)):
 (chunks/str(i)).write_text(data[offset:offset+16000])
print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(),chunks=(len(data)+15999)//16000,bytes=len(raw))))
'''
    encoded = base64.b64encode(script.encode()).decode()
    meta = json.loads(remote(instance_id, f"printf '%s' '{encoded}' | base64 -d | python3"))
    if not 0 < meta['chunks'] <= 1000:
        raise RuntimeError('Unexpected export size')
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(lambda i: remote(instance_id, f'cat {REMOTE}/chunks/{i}'), range(meta['chunks'])))
    raw = base64.b64decode(''.join(parts), validate=True)
    if hashlib.sha256(raw).hexdigest() != meta['sha256'] or len(raw) != meta['bytes']:
        raise RuntimeError('Export checksum/size mismatch')
    (out / 'evidence.tar.gz').write_bytes(raw)
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tar:
        tar.extractall(out / 'evidence', filter='data')
    write(out / 'export-verified.json', meta)


def recover_lab(out, run):
    found = [i for i in instances(filters(run)) if i['State']['Name'] not in ('terminated', 'shutting-down')]
    if len(found) != 1 or not owned(found[0], run):
        raise RuntimeError('Recovery requires exactly one tagged lab')
    instance = found[0]
    if instance['State']['Name'] not in ('stopped', 'running'):
        raise RuntimeError('Lab is not ready for recovery')
    out.mkdir(parents=True, exist_ok=False)
    write(out / 'recovery-source.json', {'run': run, 'instanceId': instance['InstanceId'], 'purpose': 'export-only'})
    if instance['State']['Name'] == 'stopped':
        aws('ec2', 'start-instances', {'InstanceIds': [instance['InstanceId']]}, mutate=True)
    deadline = time.monotonic() + 600
    restarted_after_shutdown = False
    while time.monotonic() < deadline:
        current = instances([{'Name': 'instance-id', 'Values': [instance['InstanceId']]}])
        if len(current) != 1 or not owned(current[0], run):
            raise RuntimeError('Recovery instance ownership changed')
        state = current[0]['State']['Name']
        if state == 'stopped':
            reason = current[0].get('StateReason', {}).get('Code')
            if reason != 'Client.InstanceInitiatedShutdown' or restarted_after_shutdown:
                raise RuntimeError('Recovery lab stopped; refusing repeated or unexplained restart')
            aws('ec2', 'start-instances', {'InstanceIds': [instance['InstanceId']]}, mutate=True)
            restarted_after_shutdown = True
            write(out / 'recovery-restart.json', {'reason': reason, 'instanceId': instance['InstanceId']})
        elif state in ('terminated', 'shutting-down'):
            raise RuntimeError('Recovery lab was terminated')
        if state != 'running':
            time.sleep(10)
            continue
        nodes = aws('ssm', 'describe-instance-information', {
            'Filters': [{'Key': 'InstanceIds', 'Values': [instance['InstanceId']]}]})['InstanceInformationList']
        if nodes and nodes[0]['PingStatus'] == 'Online':
            # An expired persistent bootstrap timer may already have fired at boot.
            # Bound this export-only session without restarting the experiment.
            scheduled = remote(instance['InstanceId'],
                'shutdown -h +60 "NetPolGuard evidence recovery deadline" 2>&1')
            write(out / 'recovery-deadline.json', {'scheduledStop': scheduled})
            collect(instance['InstanceId'], out)
            return 0
        time.sleep(10)
    raise TimeoutError('Recovery SSM readiness deadline exceeded')


def run_lab(out, run, source_ref='HEAD', pr_metadata=None, suite='regression'):
    if suite == 'rq-batch':
        batch_parameters()
        if pr_metadata:
            raise ValueError('Diagnostic batch cannot publish PR acceptance')
    if suite == 'teastore-pair':
        pair_index()  # Validate before creating any resource.
    out.mkdir(parents=True, exist_ok=False)
    if pr_metadata:
        write(out / 'pr-source.json', json.loads(Path(pr_metadata).read_text(encoding='utf-8')))
    instance_id = None
    success = False
    try:
        instance_id = provision(out, run, extended_remediation=suite in ('teastore-remediation-under', 'teastore-remediation-over'))
        wait_ready(instance_id)
        upload_source(instance_id, out, source_ref, extended_batch=suite == 'rq-batch')
        result = execute_lab(instance_id, suite)
        write(out / 'ssm-runtime.json', result)
        success = result['Status'] == 'Success'
    except Exception as exc:
        write(out / 'failure.json', {'error': str(exc), 'time': datetime.now(timezone.utc).isoformat()})
        print(str(exc), flush=True)
    finally:
        if instance_id:
            try:
                collect(instance_id, out)
            except Exception as exc:
                write(out / 'export-failure.json', {'error': str(exc)})
                success = False
    return 0 if success and (out / 'export-verified.json').exists() else 1


def cleanup(out, run, artifact_id):
    # Search by run tag as well: launch may have succeeded before local state was saved.
    found = instances(filters(run))
    exported = bool(artifact_id and re.fullmatch(r'[0-9]+', artifact_id)
                    and (out / 'export-verified.json').exists())
    records = []
    for instance in found:
        if not owned(instance, run):
            raise RuntimeError('Refusing cleanup of unrelated instance')
        instance_id = instance['InstanceId']
        volumes = [m['Ebs']['VolumeId'] for m in instance.get('BlockDeviceMappings', []) if 'Ebs' in m]
        operation = 'terminate-instances' if exported else 'stop-instances'
        state = instance['State']['Name']
        if state not in ('terminated', 'shutting-down') and not (state == 'stopped' and not exported):
            aws('ec2', operation, {'InstanceIds': [instance_id]}, mutate=True)
        target = 'terminated' if exported else 'stopped'
        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            current = instances([{'Name': 'instance-id', 'Values': [instance_id]}])[0]
            if current['State']['Name'] == target:
                break
            time.sleep(5)
        else:
            raise RuntimeError('Cleanup state was not confirmed')
        if exported and volumes:
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                remaining = aws('ec2', 'describe-volumes', {'Filters': [{'Name': 'volume-id', 'Values': volumes}]})['Volumes']
                if not remaining:
                    break
                time.sleep(5)
            else:
                raise RuntimeError('Volumes still present after termination')
        records.append({'instanceId': instance_id, 'state': target, 'volumeIds': volumes})
    out.mkdir(parents=True, exist_ok=True)
    write(out / 'cleanup.json', {'artifactId': artifact_id, 'exported': exported, 'instances': records})
    if found and not exported:
        print('Lab stopped; retained EBS requires evidence recovery before deletion')
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['run', 'cleanup', 'recover'])
    parser.add_argument('--run', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--artifact-id', default='')
    parser.add_argument('--source-ref', default='HEAD')
    parser.add_argument('--pr-metadata')
    parser.add_argument('--suite', choices=['regression', 'remediation', 'remediation-model', 'remediation-multiport', 'teastore-calibration', 'teastore-pair', 'teastore-remediation-under', 'teastore-remediation-over', 'rq-batch'], default='regression')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9]+-[0-9]+', args.run):
        parser.error('Invalid run identifier')
    if args.source_ref != 'HEAD' and not re.fullmatch(r'[0-9a-f]{40}', args.source_ref):
        parser.error('Source must be HEAD or a complete commit SHA')
    out = Path(args.output).resolve()
    identity = aws('sts', 'get-caller-identity')
    if identity['Account'] != PROJECT:
        raise RuntimeError('Wrong AWS project')
    if args.action == 'run':
        return run_lab(out, args.run, args.source_ref, args.pr_metadata, args.suite)
    if args.action == 'recover':
        return recover_lab(out, args.run)
    return cleanup(out, args.run, args.artifact_id)


if __name__ == '__main__':
    raise SystemExit(main())
