"""Offline validation and comparison, not the experiment orchestrator."""

import argparse
import json

from .tam import Issue, TamInputError, load_tam, validate_tam
from .oam import load_oam, tam_digest, validate_oam
from .diff import compare, render_markdown
from .change_analyzer import analyze_changes, load_snapshot
from .probe_planner import build_plan
from .orchestration import run_offline


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="netpolguard")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate-tam", help="Validate a TAM file offline")
    validate.add_argument("path")
    digest = subparsers.add_parser("tam-digest", help="Hash a valid TAM for OAM binding")
    digest.add_argument("path")
    runtime = subparsers.add_parser('probe', help='Dedicated Cilium or Amazon VPC CNI probes for explicit TAM relations')
    runtime.add_argument('--tam', required=True)
    runtime.add_argument('--controls', required=True, help='Independent listener and network sentinel configuration')
    runtime.add_argument('--context', required=True)
    runtime.add_argument('--cni', choices=['cilium', 'aws-vpc'], default='cilium')
    runtime.add_argument('--kubeconfig')
    runtime.add_argument('--strategy', choices=('full-matrix', 'change-aware'), default='full-matrix')
    runtime.add_argument('--confirm-partial', action='store_true',
                         help='Confirm a clean partial S2 result once using the remaining probe budget')
    runtime.add_argument('--check-empty-scope', action='store_true',
                         help='Read Pod labels for empty S2 plans without starting probes')
    runtime.add_argument('--before', nargs='+')
    runtime.add_argument('--after', nargs='+')
    runtime.add_argument('--baseline-tam')
    runtime.add_argument('--default-namespace', default='default')
    runtime.add_argument('--output', required=True, help='New directory for OAM, report and raw evidence')
    runtime.add_argument('--attempts', type=int, default=3, choices=range(1, 6))
    runtime.add_argument('--timeout', type=float, default=2)
    runtime.add_argument('--probe-cpu-limit', choices=('100m', '500m', '1000m'), default='100m')
    runtime.add_argument('--allowed-namespaces', nargs='+', help='Explicit namespace allowlist for TAM workloads')
    runtime.add_argument('--max-probe-pods', type=int, default=100)
    runtime.add_argument('--max-total-attempts', type=int, default=60000,
                         help='Limit TAM plus control socket attempts; excludes management traffic')
    runtime.add_argument('--max-measurement-attempts', type=int, default=10000,
                         help='Limit resolved TAM connection attempts, excluding control traffic')
    runtime.add_argument('--wait-timeout', type=float, default=180)
    runtime.add_argument('--interval', type=float, default=2)
    runtime.add_argument('--trial-interval', type=float, default=1)
    change = subparsers.add_parser("analyze-changes", help="Compare rendered manifest snapshots offline")
    change.add_argument("--before", nargs="+", required=True)
    change.add_argument("--after", nargs="+", required=True)
    change.add_argument("--default-namespace", default="default")
    plan = subparsers.add_parser("plan-probes", help="Build an offline logical relation plan and dependency graph")
    plan.add_argument("--tam", required=True)
    plan.add_argument("--strategy", choices=("full-matrix", "change-aware"), default="full-matrix")
    plan.add_argument("--before", nargs="+")
    plan.add_argument("--after", nargs="+")
    plan.add_argument("--baseline-tam")
    plan.add_argument("--default-namespace", default="default")
    replay = subparsers.add_parser('run-offline', help='Replay supplied OAM; no runtime probing')
    replay.add_argument('--tam', required=True)
    replay.add_argument('--oam', required=True)
    replay.add_argument('--output-dir', required=True)
    replay.add_argument('--strategy', choices=('full-matrix', 'change-aware'), default='full-matrix')
    replay.add_argument('--before', nargs='+')
    replay.add_argument('--after', nargs='+')
    replay.add_argument('--baseline-tam')
    replay.add_argument('--default-namespace', default='default')
    for command in (runtime, plan, replay):
        command.add_argument("--selection-rule", default="namespace-endpoints-v1",
                             choices=("namespace-endpoints-v1", "relation-endpoints-v1"),
                             help="Experimental relation selection requires change-aware and fixed Deployments")
    for command in ("validate-oam", "diff"):
        sub = subparsers.add_parser(command)
        sub.add_argument("--tam", required=True)
        sub.add_argument("--oam", required=True)
        if command == "diff":
            sub.add_argument("--format", choices=("json", "markdown"), default="json")
    audit = subparsers.add_parser("audit-runtime", help="Replay full-matrix raw evidence offline")
    audit.add_argument("--tam", required=True)
    audit.add_argument("--evidence-dir", required=True)
    scope = subparsers.add_parser("check-scope", help="Resolve TAM and control selectors against Deployment templates offline")
    scope.add_argument("--tam", required=True)
    scope.add_argument("--controls", required=True)
    scope.add_argument("--manifests", required=True, nargs="+")
    scope.add_argument("--default-namespace", default="default")
    from . import workspace
    workspace.register(subparsers)
    ui = subparsers.add_parser('ui', help='Local NetPolGuard workbench')
    ui.add_argument('--port', type=int, default=8080)
    ui.add_argument('--no-browser', action='store_true')
    ui.add_argument('--data-dir', help='Dedicated directory for UI projects and runs')
    ui.add_argument('--live-config', help='Opt in to one trusted, fixed Kubernetes project')
    ui.add_argument('--local-model',help='Enable suggestions from an installed Ollama model by exact tag')
    ui.add_argument('--local-endpoint',default='http://127.0.0.1:11434',help='Operator-controlled loopback Ollama URL')
    ui.add_argument('--probe-profile',help='Trusted scope and controls for measurements after discovery')
    ui.add_argument('--discover-context', help='Allow read-only discovery in one context')
    ui.add_argument('--namespace', action='append', help='Namespace for read-only discovery (repeatable)')
    args = parser.parse_args(argv)
    if args.command == 'ui':
        from .ui import serve
        return serve(args)
    if getattr(args, "workspace_command", False):
        return workspace.execute(args, main)
    if args.command == "check-scope":
        from .scope import resolve
        try:
            result = resolve(load_tam(args.tam), load_tam(args.controls),
                             load_snapshot(args.manifests), args.default_namespace)
        except (ValueError, OSError, TamInputError) as exc:
            print(json.dumps(dict(error=str(exc), runtimeExecuted=False, ciVerdict="not-evaluated")))
            return 2
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "audit-runtime":
        from .runtime.audit import audit_runtime
        result = audit_runtime(args.tam, args.evidence_dir)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return result["exitCode"]
    if args.command == 'run-offline':
        try:
            result = run_offline(load_tam(args.tam), load_oam(args.oam), args.output_dir, args.strategy,
                                 load_snapshot(args.before) if args.before else None,
                                 load_snapshot(args.after) if args.after else None,
                                 load_tam(args.baseline_tam) if args.baseline_tam else None,
                                 args.default_namespace, selection_rule=args.selection_rule)
        except TamInputError:
            result = {'status': 'invalid', 'exitCode': 2, 'executionMode': 'offline-replay',
                      'runtimeExecuted': False, 'message': 'Invalid input or artifact write failure; partial artifacts retained.'}
        print(json.dumps(result, sort_keys=True, indent=2))
        return result['exitCode']
    if args.command == 'probe':
        from pathlib import Path
        from .runtime.runner import RuntimeClient, run
        from .runtime.core import ValidationError
        evidence = {}
        try:
            tam = load_tam(args.tam)
            if validate_tam(tam):
                raise ValidationError('Invalid TAM')
            if not (0 < args.timeout <= 30 and 0 < args.wait_timeout <= 1800
                    and 0 < args.interval <= 30 and 0 <= args.trial_interval <= 30):
                raise ValidationError('Runtime timeout/retry settings outside supported bounds')
            before = load_snapshot(args.before) if args.before else None
            after = load_snapshot(args.after) if args.after else None
            baseline = load_tam(args.baseline_tam) if args.baseline_tam else None
            logical_plan = build_plan(tam, args.strategy, before, after, baseline,
                                      args.default_namespace, selection_rule=args.selection_rule)
            if args.check_empty_scope and (args.strategy != "change-aware" or
                                           args.selection_rule != "relation-endpoints-v1"):
                raise ValidationError("--check-empty-scope requires change-aware relation-endpoints-v1")
            scope_check = None
            if (args.selection_rule == "relation-endpoints-v1" and logical_plan["omittedRelationIds"]
                    and (logical_plan["selectedRelations"] or args.check_empty_scope)):
                from .probe_planner.relation_pilot import plan_relations

                def scope_check(inventory):
                    live = plan_relations(tam, before, after, baseline, default_namespace=args.default_namespace,
                                          inventory=inventory)
                    missing = sorted(set(live["selected"]).intersection(logical_plan["omittedRelationIds"]))
                    evidence["liveScope"] = {"missing": missing, "fallbackReason": live["fallbackReason"]}
                    if missing:
                        raise ValidationError("Live Pod scope exceeds S2 selection. Rerun full-matrix.")
            if args.confirm_partial and (args.strategy != "change-aware" or
                                         args.selection_rule != "relation-endpoints-v1"
                                         or not args.allowed_namespaces):
                raise ValidationError("--confirm-partial requires S2 and explicit --allowed-namespaces")
            controls = load_tam(args.controls)
            output = Path(args.output)
            output.mkdir(parents=True, exist_ok=False)

            import time
            started = time.monotonic()

            def execute(folder, plan, strategy, budget, data, guard):
                pods, measurements, total = budget
                tick = time.monotonic()
                if folder != output:
                    folder.mkdir()
                (folder / 'logical-plan.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
                data['planning'] = {k: plan[k] for k in ('tamSha256', 'manifestDigests', 'selectionRule')}
                if args.cni == 'aws-vpc':
                    from .runtime.vpc import VpcClient
                    client = VpcClient(tam, args.context, args.kubeconfig, controls=controls)
                else:
                    client = RuntimeClient(tam, args.context, args.kubeconfig, controls=controls)
                matrix, result, data = run(
                    tam, client, args.context, attempts=args.attempts,
                    timeout=args.timeout, wait_timeout=args.wait_timeout,
                    interval=args.interval, trial_interval=args.trial_interval, evidence=data,
                    relation_ids=[r['relationId'] for r in plan['selectedRelations']], strategy=strategy,
                    allowed_namespaces=args.allowed_namespaces, max_probe_pods=pods,
                    max_measurement_attempts=measurements, max_total_attempts=total,
                    probe_cpu_limit=args.probe_cpu_limit, scope_check=guard)
                if (strategy == 'change-aware' and plan['omittedRelationIds']
                        and after is not None and 'policySnapshot' in data):
                    from .runtime.policy_scope import policy_gap
                    data['policyScope'] = policy_gap(tam, after, data['policySnapshot'], args.default_namespace)
                    if any(data['policyScope'].values()):
                        result['policyScopeWarning'] = data['policyScope']
                for name, value in [('tam', tam), ('oam', matrix), ('report', result), ('evidence', data)]:
                    (folder / (name + '.json')).write_text(
                        json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
                (folder / 'report.md').write_text(render_markdown(result, evidence=data), encoding='utf-8')
                if args.confirm_partial:
                    timing = dict(elapsed=time.monotonic() - tick, exit=result['orchestration']['exitCode'])
                    (output / (folder.name + '.time.json')).write_text(json.dumps(timing), encoding='utf-8')
                return result, data

            limits = (args.max_probe_pods, args.max_measurement_attempts, args.max_total_attempts)
            first = output / 'selected' if args.confirm_partial else output
            report, evidence = execute(first, logical_plan, args.strategy, limits, evidence, scope_check)
            if args.confirm_partial:
                from .runtime.confirmation import remaining, same_context
                budget = remaining(report, evidence)
                decision = dict(selectedExitCode=report['orchestration']['exitCode'], confirmed=False,
                                finalReport='selected/report.json')
                if 'policyScopeWarning' in report:
                    decision['selectedPolicyScopeWarning'] = report['policyScopeWarning']
                if budget:
                    report, second = execute(output / 'full', build_plan(tam), 'full-matrix', budget, {}, None)
                    decision.update(finalReport='full/report.json', sameContext=same_context(evidence, second))
                    decision['confirmed'] = (decision['sameContext'] and second['status'] == 'complete'
                                             and report['orchestration']['exitCode'] in (0, 1))
                code = report['orchestration']['exitCode']
                if budget and code == 0 and not decision['confirmed']:
                    code = 3
                elapsed = dict(wallSeconds=time.monotonic() - started)
                (output / 'elapsed.json').write_text(json.dumps(elapsed), encoding='utf-8')
                decision['exitCode'] = code
                text = json.dumps(decision, indent=2)
                (output / 'decision.json').write_text(text, encoding='utf-8')
                print(text)
                return code
        except (TamInputError, ValidationError, OSError) as exc:
            print(json.dumps({'status': 'invalid', 'exitCode': 2, 'message': str(exc)}))
            return 2
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return report['orchestration']['exitCode']
    if args.command == "plan-probes":
        try:
            report = build_plan(load_tam(args.tam), args.strategy,
                                load_snapshot(args.before) if args.before else None,
                                load_snapshot(args.after) if args.after else None,
                                load_tam(args.baseline_tam) if args.baseline_tam else None,
                                args.default_namespace, selection_rule=args.selection_rule)
        except TamInputError:
            print(json.dumps({"status": "invalid", "exitCode": 2,
                              "message": "Invalid planning input; verify TAM and paired manifest snapshots."}))
            return 2
        print(json.dumps(report, sort_keys=True, indent=2))
        return 0
    if args.command == "analyze-changes":
        try:
            report = analyze_changes(load_snapshot(args.before), load_snapshot(args.after), args.default_namespace)
        except TamInputError:
            print(json.dumps({"status": "invalid", "exitCode": 2,
                              "message": "Invalid manifest input; check paths, syntax, unique resource identities and object structure."}))
            return 2
        print(json.dumps(report, sort_keys=True, indent=2))
        return 0
    try:
        if args.command in ("diff", "validate-oam"):
            tam, oam = load_tam(args.tam), load_oam(args.oam)
            if args.command == "diff":
                report = compare(tam, oam)
                print(render_markdown(report) if args.format == "markdown" else json.dumps(report, sort_keys=True, indent=2))
                return report["exitCode"]
            issues = validate_oam(oam, tam)
        else:
            tam = load_tam(args.path)
            issues = validate_tam(tam)
            if args.command == "tam-digest" and not issues:
                print(tam_digest(tam))
                return 0
    except TamInputError as exc:
        issues = [Issue("", "input.read", str(exc))]
    if args.command == "diff":
        report = {"status": "invalid", "exitCode": 2, "issues": [i.to_dict() for i in issues]}
        print(render_markdown(report) if args.format == "markdown" else json.dumps(report, sort_keys=True, indent=2))
        return 2
    report = {
        "valid": not issues,
        "validationScope": "offline-structure-and-references",
        "issues": [issue.to_dict() for issue in issues],
    }
    print(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2))
    return 2 if issues else 0
