"""Prepare a disposable fixture; does not access Kubernetes or create resources."""
import argparse
import json
from pathlib import Path
import re
import yaml


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--namespace', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'npg-remediation-[a-z0-9]([-a-z0-9]{0,43}[a-z0-9])?', args.namespace):
        parser.error('Use a DNS-compatible npg-remediation-* namespace')
    root = Path(__file__).resolve().parents[1] / 'examples/runtime'
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=False)
    def remap(value):
        if isinstance(value, dict): return {k: remap(v) for k, v in value.items()}
        if isinstance(value, list): return [remap(v) for v in value]
        return args.namespace if value == 'kltn-s2' else value
    for name in ['app.yaml', 'controls-app.yaml', 'baseline.yaml', 'blocked.yaml', 'open.yaml', 'tam.yaml', 'controls.json']:
        docs = [remap(d) for d in yaml.safe_load_all((root / name).read_text()) if d is not None]
        for d in docs:
            if d.get('kind') == 'Namespace':
                d['metadata'].setdefault('labels', {})['netpolguard.io/purpose'] = 'remediation-sandbox'
        if name.endswith('.json'):
            (out / name).write_text(json.dumps(docs[0], indent=2), encoding='utf-8')
        else:
            (out / name).write_text(yaml.safe_dump_all(docs, sort_keys=False), encoding='utf-8')


if __name__ == '__main__':
    main()
