"""Project commands. Delegate every measurement and verdict to the original CLI."""
import io
import json
from contextlib import redirect_stdout
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import yaml

from .documents import load_document


def register(commands):
    for name, help_text in {
        'init': 'Create a project, optionally draft TAM from Deployments',
        'doctor': 'Check project and optionally inspect Kubernetes access',
        'validate': 'Check configured inputs and scope',
        'plan': 'Preview logical scope without contacting Kubernetes',
        'test': 'Replay OAM or explicitly run a live probe',
        'report': 'Render a saved report.json as standalone HTML',
    }.items():
        cmd = commands.add_parser(name, help=help_text)
        cmd.set_defaults(workspace_command=True)
        if name == 'report':
            cmd.add_argument('file', type=Path)
            continue
        cmd.add_argument('-c', '--config', type=Path, default=Path('netpolguard.yaml'))
        if name == 'init':
            cmd.add_argument('--manifests', nargs='+')
            cmd.add_argument('--interactive', action='store_true')
            cmd.add_argument('--tam', default='tam.yaml')
            cmd.add_argument('--oam')
        if name in ('doctor', 'test'):
            cmd.add_argument('--live', action='store_true', help='Use configured Kubernetes context')


def save(path, obj):
    with path.open('x', encoding='utf8') as stream:
        yaml.safe_dump(obj, stream, sort_keys=False, allow_unicode=True)


def initialize(args):
    from .change_analyzer import load_snapshot
    cfg = args.config
    if cfg.exists():
        raise ValueError('Configuration exists')
    if args.interactive and (cfg.parent / args.tam).exists():
        raise ValueError('TAM exists')
    project = dict(tam=args.tam, strategy='full-matrix', output='reports')
    if args.oam:
        project['oam'] = args.oam
    if args.interactive and not args.manifests:
        raise ValueError('Specify --manifests for interactive mode')
    if args.manifests:
        manifests = [str(Path(p).resolve()) for p in args.manifests]
        workloads = []
        for doc in load_snapshot(manifests):
            if doc.get('kind') != 'Deployment':
                continue
            meta = doc['metadata']
            labels = doc['spec']['selector']['matchLabels']
            key = 'w' + str(len(workloads)+1)
            ns = meta.get('namespace', 'default')
            workloads.append(dict(id=key, kind='Deployment', name=meta['name'],
                                  namespace=ns, matchLabels=labels))
            ports = [p['containerPort'] for c in doc['spec']['template']['spec']['containers']
                     for p in c.get('ports', [])]
            print(key, ns, meta['name'], labels, ports)
        if not workloads:
            raise ValueError('No Deployment with matchLabels')
        relations = []
        if args.interactive:
            while True:
                line = input('source destination port protocol allow|deny (Enter: save)> ').strip()
                if not line:
                    break
                src, dst, port, protocol, expected = line.split()
                relations.append(dict(id='r'+str(len(relations)+1), source=src, destination=dst,
                                      port=int(port), protocol=protocol.upper(), expected=expected))
        draft = dict(apiVersion='netpolguard/v1alpha1', kind='TargetAccessMatrix',
                     metadata=dict(name='project', revision='1'), workloads=workloads, relations=relations)
        if relations:
            from .tam import validate_tam
            issues = validate_tam(draft)
            if issues:
                raise ValueError(str(issues))
        if (cfg.parent / args.tam).resolve() == cfg.resolve():
            raise ValueError('TAM and configuration paths must differ')
        save(cfg.parent / args.tam, draft)
        project.update(manifests=manifests, controls='controls.json', context='',
                       namespaces=sorted({w['namespace'] for w in workloads}))
        if not relations:
            print('Draft only. Declare expected relations before validation.')
    save(cfg, project)
    print(cfg, '-> netpolguard doctor -c', cfg)
    return 0


def cluster_check(context, namespaces, cni='cilium'):
    def kubectl(*args):
        return subprocess.run(['kubectl', '--context', context, '--request-timeout=8s', *args],
                              check=True, timeout=15, capture_output=True, text=True).stdout.strip()
    kubectl('get', '--raw=/version')
    if cni == 'aws-vpc':
        from .runtime.vpc import check_agents
        from .runtime.probe import Kubectl
        check_agents(Kubectl(context))
        print('Context:', context, 'Amazon VPC CNI and event readers ready')
    else:
        ready = kubectl('get', 'ds', 'cilium', '-n', 'kube-system',
                        '-o', 'jsonpath={.status.numberReady}')
        if int(ready) < 1:
            raise ValueError('Cilium is not ready')
        print('Context:', context, 'Cilium ready:', ready)
    for ns in namespaces:
        for verb in ('list', 'get', 'create', 'delete'):
            if kubectl('auth', 'can-i', verb, 'pods', '-n', ns) != 'yes':
                raise ValueError(f'Missing {verb} pods in {ns}')
    print('Basic checks only. Runtime readiness is checked again during probe.')


def inspect_command(main, argv):
    """Reuse a JSON-producing check, keeping its diagnostics on failure."""
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = main(argv)
    if code:
        print(buffer.getvalue(), end='')
        return code, None
    return code, json.loads(buffer.getvalue())


def preview(plan, scope, attempts, controls):
    selected = plan['selectedRelations']
    print('Strategy:', plan['strategy'], '/', plan['selectionRule'])
    print('Relations:', len(selected), '/', plan['summary']['totalRelations'])
    if scope and selected:
        sources = {item['source']['id'] for item in selected} | {controls['listenerSource']}
        count = sum(scope['resolved'][s]['replicas'] for s in sources)
        pairs = sum(scope['relationPairs'][r['relationId']] for r in selected)
        print('Estimated probe Pods:', count, '| primary attempts:', pairs * attempts,
              '(manifest replicas, excludes control traffic)')
    for item in selected:
        print(item['relationId'], item['source']['id'], '->', item['destination']['id'],
              item['protocol'], item['port'], item['expected'])


def execute(args, main):
    from .presentation import render
    try:
        if args.command == 'init':
            return initialize(args)
        if args.command == 'report':
            render(args.file)
            return 0
        config = load_document(args.config)
        if not isinstance(config, dict):
            raise ValueError('Expected YAML mapping')
        options = {'tam', 'strategy', 'output', 'cni', 'manifests', 'namespaces', 'oam', 'controls',
                   'before', 'after', 'baseline-tam', 'selectionRule', 'context',
                   'attempts', 'timeout', 'max-probe-pods', 'max-total-attempts',
                   'max-measurement-attempts'}
        cni = config.get('cni', 'cilium')
        if cni not in ('aws-vpc', 'cilium'):
            raise ValueError('Expected cilium or aws-vpc')
        unknown = set(config) - options
        if unknown:
            raise ValueError(f'Unknown options: {sorted(unknown)}')
        base = args.config.resolve().parent

        def path(key):
            return str(base / config[key])

        live = getattr(args, 'live', False)
        flags = ['--tam', path('tam'), '--strategy', config.get('strategy', 'full-matrix'),
                 '--selection-rule', config.get('selectionRule', 'namespace-endpoints-v1')]
        for key in ('before', 'after', 'baseline-tam'):
            if key in config:
                flags.extend(['--'+key, path(key)])
        if config.get('strategy', 'full-matrix') not in ('full-matrix', 'change-aware'):
            raise ValueError('Unknown strategy')
        if config.get('selectionRule', 'namespace-endpoints-v1') not in (
                'namespace-endpoints-v1', 'relation-endpoints-v1'):
            raise ValueError('Unknown selectionRule')
        scope = controls = None
        attempts = config.get('attempts', 3)
        if type(attempts) is not int or not 1 <= attempts <= 5:
            raise ValueError('attempts must be an integer in 1..5')
        code, _ = inspect_command(main, ['validate-tam', path('tam')])
        if code:
            return code
        if live or 'manifests' in config:
            files = config['manifests']
            if not isinstance(files, list) or not files:
                raise ValueError('Expected list of manifests')
            controls = load_document(path('controls'))
            code, scope = inspect_command(main, ['check-scope', '--tam', path('tam'), '--controls', path('controls'),
                         '--manifests', *(str(base / p) for p in files)])
            if code:
                return code
        plan_flags = flags.copy()
        if live:
            context, namespaces = config['context'], config['namespaces']
            if not isinstance(context, str) or not context.strip() or context.startswith('-'):
                raise ValueError('Set an explicit context')
            if not isinstance(namespaces, list) or not namespaces or not all(
                    isinstance(n, str) and n and not n.startswith('-') for n in namespaces):
                raise ValueError('Set explicit namespaces')
            from .runtime.safety import validate_scope
            validate_scope(load_document(path('tam')), namespaces, controls)
            flags.extend(['--controls', path('controls'), '--context', context,
                          '--allowed-namespaces', *namespaces])
            for key in ('attempts', 'timeout', 'max-probe-pods', 'max-total-attempts',
                        'max-measurement-attempts'):
                if key in config:
                    flags.extend(['--'+key, str(config[key])])
            if cni == 'aws-vpc':
                flags.extend(['--cni', cni])
                cluster_check(context, namespaces, cni)
            else:
                cluster_check(context, namespaces)
        elif 'oam' in config and args.command != 'plan':
            code, _ = inspect_command(main, ['validate-oam', '--tam', path('tam'), '--oam', path('oam')])
            if code:
                return code
        elif args.command in ('doctor', 'test'):
            raise ValueError('Set oam for replay or specify --live for Kubernetes')
        if args.command != 'test':
            code, plan = inspect_command(main, ['plan-probes', *plan_flags])
            if not code:
                preview(plan, scope, attempts, controls)
            return code
        target = base / config.get('output', 'reports') / uuid4().hex
        if live:
            code = main(['probe', *flags, '--output', str(target)])
        else:
            code = main(['run-offline', *flags, '--oam', path('oam'), '--output-dir', str(target)])
        try:
            for report in target.rglob('report.json'):
                render(report)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            print('HTML unavailable:', exc, file=sys.stderr)
        return code
    except (ValueError, TypeError, OSError, EOFError, KeyError, subprocess.SubprocessError) as exc:
        print('Project error:', exc, file=sys.stderr)
        return 2
