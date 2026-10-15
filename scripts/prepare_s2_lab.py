"""Generate the small, isolated S2 fixture. Does not contact Kubernetes."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'examples/runtime'
OUT.mkdir(exist_ok=True)
NS = 'kltn-s2'
IMAGE = 'python:3.12.9-alpine3.21@sha256:28b8a72c4e0704dd2048b79830e692e94ac2d43d30c914d54def6abf74448a4e'
app = [{'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': NS}}]
for name in ('frontend', 'outsider', 'control', 'api'):
    container = {'name': 'app', 'image': IMAGE, 'command': ['python3', '-m', 'http.server', '8080'] if name == 'api' else ['python3', '-c', 'import time; time.sleep(1000000)'],
                 'resources': {'requests': {'cpu': '5m', 'memory': '16Mi'}, 'limits': {'cpu': '100m', 'memory': '64Mi'}}}
    if name == 'api':
        container['readinessProbe'] = {'tcpSocket': {'port': 8080}, 'periodSeconds': 2}
    app.append({'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name, 'namespace': NS},
                'spec': {'replicas': 2 if name == 'api' else 1, 'selector': {'matchLabels': {'app': name}},
                         'template': {'metadata': {'labels': {'app': name}}, 'spec': {'automountServiceAccountToken': False, 'containers': [container]}}}})
(OUT / 'app.yaml').write_text(yaml.safe_dump_all(app, sort_keys=False), encoding='utf-8')
for case, allowed in [('baseline', ['frontend', 'control']), ('blocked', ['control']), ('open', ['frontend', 'control', 'outsider'])]:
    policy = {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': 'api-ingress', 'namespace': NS},
              'spec': {'podSelector': {'matchLabels': {'app': 'api'}}, 'policyTypes': ['Ingress'], 'ingress': [
                  {'from': [{'podSelector': {'matchLabels': {'app': source}}} for source in allowed], 'ports': [{'port': 8080, 'protocol': 'TCP'}]}]}}
    (OUT / (case + '.yaml')).write_text(yaml.safe_dump(policy, sort_keys=False), encoding='utf-8')
tam = {'apiVersion': 'netpolguard/v1alpha1', 'kind': 'TargetAccessMatrix', 'metadata': {'name': 's2-lab', 'revision': '1'},
       'workloads': [{'id': name, 'namespace': NS, 'kind': 'Deployment', 'name': name, 'matchLabels': {'app': name}} for name in ('frontend', 'outsider', 'control', 'api')],
       'relations': [{'id': name + '-to-api', 'source': name, 'destination': 'api', 'port': 8080, 'protocol': 'TCP', 'expected': 'deny' if name == 'outsider' else 'allow'} for name in ('frontend', 'outsider', 'control')]}
(OUT / 'tam.yaml').write_text(yaml.safe_dump(tam, sort_keys=False), encoding='utf-8')

# UDP is a separate fixture so the TCP acceptance run stays unchanged.
udp_script = "import socket\ns=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)\ns.bind(('0.0.0.0',9999))\nwhile True:\n data,addr=s.recvfrom(4096)\n s.sendto(data,addr)"
udp_app = {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': 'udp', 'namespace': NS},
           'spec': {'replicas': 1, 'selector': {'matchLabels': {'app': 'udp'}}, 'template': {
               'metadata': {'labels': {'app': 'udp'}}, 'spec': {'automountServiceAccountToken': False,
               'containers': [{'name': 'app', 'image': IMAGE, 'command': ['python3', '-c', udp_script],
                               'resources': {'requests': {'cpu': '5m', 'memory': '16Mi'}, 'limits': {'cpu': '100m', 'memory': '64Mi'}}}]}}}}
udp_policy = {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': 'udp-ingress', 'namespace': NS},
              'spec': {'podSelector': {'matchLabels': {'app': 'udp'}}, 'policyTypes': ['Ingress'], 'ingress': [{
                  'from': [{'podSelector': {'matchLabels': {'app': n}}} for n in ('frontend', 'control')],
                  'ports': [{'port': 9999, 'protocol': 'UDP'}]}]}}
(OUT / 'udp-app.yaml').write_text(yaml.safe_dump_all([udp_app, udp_policy], sort_keys=False), encoding='utf-8')
udp_tam = {**tam, 'metadata': {'name': 's2-udp', 'revision': '1'},
           'workloads': [w for w in tam['workloads'] if w['id'] != 'api'] + [
               {'id': 'udp', 'namespace': NS, 'kind': 'Deployment', 'name': 'udp', 'matchLabels': {'app': 'udp'}}],
           'relations': [{'id': n + '-to-udp', 'source': n, 'destination': 'udp', 'port': 9999, 'protocol': 'UDP',
                          'expected': 'deny' if n == 'outsider' else 'allow'} for n in ('frontend', 'outsider', 'control')]}
(OUT / 'udp-tam.yaml').write_text(yaml.safe_dump(udp_tam, sort_keys=False), encoding='utf-8')
