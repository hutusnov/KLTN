import argparse
import json
from pathlib import Path
import yaml

from ..documents import load_document
from .core import candidate, model_request, propose_group, propose_rule
from .verify import verify


def main(argv=None):
    parser = argparse.ArgumentParser(description='Propose or verify bounded NetworkPolicy remediation')
    parser.add_argument('action', choices=['rule', 'request', 'import', 'verify', 'screen', 'local', 'auto'])
    parser.add_argument('--model')
    parser.add_argument('--endpoint', default='http://127.0.0.1:11439')
    parser.add_argument('--model-timeout', type=int, default=300)
    parser.add_argument('--max-tokens', type=int, default=2048)
    parser.add_argument('--context-tokens', type=int, choices=[4096, 8192], default=4096)
    parser.add_argument('--tam', required=True)
    parser.add_argument('--oam')
    parser.add_argument('--policy')
    parser.add_argument('--review-tam', help='screen only: wider TAM for unmeasured ingress obligations')
    parser.add_argument('--baseline-policy', help='screen only: compare one reference ingress policy')
    parser.add_argument('--relation')
    parser.add_argument('--group-missing', action='store_true',
                        help='Use all missing permissions for one empty same-namespace ingress policy')
    parser.add_argument('--response', help='Model response JSON containing explanation and policy')
    parser.add_argument('--probe-cpu-limit', choices=('100m', '500m', '1000m'), default='100m')
    parser.add_argument('--probe-timeout', type=int, default=900,
                        help='Seconds per full-matrix verification command, including readiness and cleanup')
    parser.add_argument('--proposal')
    parser.add_argument('--evidence')
    parser.add_argument('--controls')
    parser.add_argument('--context')
    parser.add_argument('--kubeconfig')
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    if args.group_missing and args.action not in ('rule', 'request', 'local'):
        parser.error('--group-missing requires rule, request or local')
    if args.review_tam and args.action != 'screen':
        parser.error('--review-tam requires screen')
    if args.baseline_policy and args.action != 'screen':
        parser.error('--baseline-policy requires screen')
    try:
        if args.action == 'screen':
            from .snapshot import assess
            if not all((args.proposal, args.oam, args.evidence)):
                parser.error('screen requires proposal, oam and evidence')
            proposal = load_document(args.proposal)
            def observation(path):
                limit = 64 * 1024 * 1024 if Path(path).suffix.lower() == '.json' else 1024 * 1024
                return load_document(path, max_bytes=limit)

            measured = load_document(args.tam)
            result = assess(measured, observation(args.oam), observation(args.evidence), proposal)
            if args.review_tam:
                from .screen import review_scope
                result['scopeReview'] = review_scope(measured, load_document(args.review_tam), proposal['after'])
            if args.baseline_policy:
                from .screen import baseline_review
                result['baselineReview'] = baseline_review(
                    load_document(args.baseline_policy), proposal['before'], proposal['after'])
            out = Path(args.output)
            out.mkdir(parents=True, exist_ok=False)
            text = json.dumps(result, indent=2)
            (out / 'screen.json').write_text(text, encoding='utf-8')
            print(text)
            return 0 if result['status'] == 'prepared-unverified' else 2
        if args.action == 'verify':
            if not all((args.proposal, args.controls, args.context, args.kubeconfig)):
                parser.error('verify requires proposal, controls, context and kubeconfig')
            result = verify(args.proposal, args.tam, args.controls, args.context, args.kubeconfig, args.output,
                            probe_timeout=args.probe_timeout, probe_cpu_limit=args.probe_cpu_limit)
            print(json.dumps(result, indent=2))
            return result['exitCode']
        if not all((args.oam, args.policy, args.relation)):
            parser.error('proposal actions require oam, policy and relation')
        tam, oam, current = map(load_document, (args.tam, args.oam, args.policy))
        fallback_reason = None
        if args.action == 'auto':
            from .core import context
            context(tam, oam, current, args.relation)
            try:
                result = propose_rule(tam, oam, current, args.relation)
            except ValueError as exc:
                fallback_reason = str(exc)
                if not args.model:
                    raise ValueError('Manual review required; no supported rule and no local model configured: ' + fallback_reason)
        if args.action == 'local' or fallback_reason:
            from .local import generate
            result = generate(tam, oam, current, args.relation, args.model, args.endpoint,
                              args.output, args.model_timeout, args.max_tokens, args.context_tokens,
                              group_missing=args.group_missing)
            (Path(args.output) / 'selection.json').write_text(json.dumps({
                'selected': 'local-model', 'fallbackReason': fallback_reason}, indent=2), encoding='utf-8')
            print(json.dumps(result, indent=2))
            return 0 if result['status'] == 'prepared-unverified' else 2
        if args.action == 'rule':
            result = (propose_group if args.group_missing else propose_rule)(tam, oam, current, args.relation)
        elif args.action == 'auto':
            pass
        elif args.action == 'request':
            result = model_request(tam, oam, current, args.relation, group_missing=args.group_missing)
        else:
            if not args.response:
                parser.error('import requires response JSON')
            response = load_document(args.response)
            result = candidate(tam, oam, current, args.relation, response['policy'],
                               'model-import', response['explanation'])
        out = Path(args.output)
        out.mkdir(parents=True, exist_ok=False)
        name = 'request' if args.action == 'request' else 'proposal'
        (out / (name + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        if name == 'proposal':
            (out / 'candidate.yaml').write_text(yaml.safe_dump(result['after'], sort_keys=False), encoding='utf-8')
        print(json.dumps({'status': 'prepared', 'runtimeExecuted': False, 'output': str(out)}, indent=2))
        return 0
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps({'status': 'rejected', 'error': str(exc)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
