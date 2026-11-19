"""Compare rule/local proposal preparation; no Kubernetes or remote model calls."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time

from netpolguard.documents import load_document
from netpolguard.remediation.core import propose_rule, require
from netpolguard.remediation.local import generate, exchange, endpoint_url


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--endpoint', default='http://127.0.0.1:11439')
    p.add_argument('--context-tokens', type=int, choices=[4096, 8192], default=4096)
    args = p.parse_args()
    endpoint = endpoint_url(args.endpoint)
    inputs, out = Path(args.inputs).resolve(), Path(args.output).resolve()
    manifest = load_document(inputs / 'manifest.json')
    out.mkdir(parents=True, exist_ok=False)
    def save(name, data):
        (out / (name + '.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    save('input-manifest', manifest)
    save('source', {'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                    'trackedDiff': subprocess.check_output(['git', 'diff', '--', 'src', 'scripts'], text=True),
                    'model': args.model, 'runtimeExecuted': False})
    results, samples = [], []
    stop = threading.Event()
    def monitor():
        while not stop.is_set():
            sample = {'time': datetime.now(timezone.utc).isoformat()}
            try:
                sample['ollama'] = exchange(endpoint, '/api/ps', timeout=2)
                gpu = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total,utilization.gpu',
                                      '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5)
                sample['gpuWholeDeviceCsv'] = gpu.stdout.strip()
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                sample['samplingError'] = str(exc)
            samples.append(sample)
            stop.wait(2)
    watcher = threading.Thread(target=monitor, daemon=True)
    watcher.start()
    try:
        for case in manifest['cases']:
            folder = (inputs / case['id']).resolve()
            require(folder.is_relative_to(inputs), 'Case path escapes input folder')
            for name, expected in case['inputSha256'].items():
                path = (folder / name).resolve()
                require(path.is_relative_to(folder), 'Input path escapes case folder')
                require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'Input hash mismatch')
            tam, oam, policy = [load_document(folder / name) for name in ('tam.json', 'oam.json', 'policy.json')]
            start = time.monotonic()
            rule = propose_rule(tam, oam, policy, case['targetRelationId'])
            seconds = time.monotonic() - start
            save(case['id'] + '-rule', {'proposal': rule, 'wallSeconds': seconds, 'runtimeExecuted': False})
            result = generate(tam, oam, policy, case['targetRelationId'], args.model, endpoint,
                              out / (case['id'] + '-local'), context_tokens=args.context_tokens)
            results.append({'case': case['id'], 'ruleWallSeconds': seconds, 'local': result})
    finally:
        stop.set()
        watcher.join(timeout=10)
        save('resource-samples', samples)
        save('summary', {'cases': results, 'runtimeExecuted': False, 'independentEvaluation': False,
                         'costNote': 'No API fee; electricity, hardware and human review are not measured.'})
    return 0 if len(results) == len(manifest['cases']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
