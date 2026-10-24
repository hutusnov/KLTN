"""Freeze official upstream manifests/source excerpts and OCI digests (no deployment)."""
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'benchmarks/applications'
SOURCES = {
    'teastore': ('DescartesResearch/TeaStore', 'v1.4.2', '14648b79406db9be0cbbbc1620dd6a688b74109c', ['examples/kubernetes/teastore-clusterip.yaml']),
    'online-boutique': ('GoogleCloudPlatform/microservices-demo', 'v0.10.7', '5b608cb1dfe317d05e4f1bb8c99b7618452fde87', ['release/kubernetes-manifests.yaml']),
    'train-ticket': ('FudanSELab/train-ticket', 'v0.2.1', '350f62000e6658e0e543730580c599d8558253e7', ['deployment/kubernetes-manifests/quickstart-k8s/quickstart-ts-deployment-part%d.yml' % n for n in (1, 2, 3)]),
}


def get(url, headers=None):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'KLTN-research', **(headers or {})}), timeout=60)


def resolve(image):
    repo, tag = image.rsplit(':', 1) if ':' in image else (image, 'latest')
    if '/' not in repo:
        repo = 'library/' + repo
    token = json.load(get('https://auth.docker.io/token?service=registry.docker.io&scope=repository:' + repo + ':pull'))['token']
    headers = {'Authorization': 'Bearer ' + token, 'Accept': ','.join(['application/vnd.oci.image.index.v1+json', 'application/vnd.docker.distribution.manifest.list.v2+json', 'application/vnd.docker.distribution.manifest.v2+json'])}
    with get('https://registry-1.docker.io/v2/' + repo + '/manifests/' + tag, headers) as response:
        data = response.read()
        digest = 'sha256:' + hashlib.sha256(data).hexdigest()
        if response.headers.get('Docker-Content-Digest') != digest:
            raise ValueError('Registry digest mismatch: ' + image)
    return image, image + '@' + digest


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='New directory; never overwrite a frozen source bundle')
    args = parser.parse_args()
    destination = Path(args.output).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    old = DEST / 'online-boutique'
    for key, (repo, tag, sha, manifests) in SOURCES.items():
        dest = destination / key
        dest.mkdir(parents=True, exist_ok=False)
        source = dest / 'upstream'
        files = {}
        paths = manifests + ['LICENSE', 'README.md']
        existing_lock = DEST / key / 'source-lock.json'
        if existing_lock.is_file():
            paths = list(json.loads(existing_lock.read_text())['files'])
        # Preserve exact source evidence used to author connectivity, not test code.
        checkout = ROOT / 'tmp/s4-upstream' / key
        if key == 'train-ticket' and not existing_lock.is_file():
            paths += [str(p.relative_to(checkout)).replace('\\', '/') for p in checkout.rglob('*') if p.is_file() and (
                ('/src/main/' in p.as_posix() and p.suffix in ('.java', '.yml', '.yaml') and
                 ('http://ts-' in p.read_text(encoding='utf-8') or 'mongodb:' in p.read_text(encoding='utf-8'))) or p.name == 'nginx.conf')]
        if key == 'teastore' and not existing_lock.is_file():
            paths += [str(p.relative_to(checkout)).replace('\\', '/') for p in (checkout / 'services').rglob('*.java')
                      if '/src/main/' in p.as_posix() and re.search(r'Service\.(PERSISTENCE|AUTH|IMAGE|RECOMMENDER)', p.read_text(encoding='utf-8'))]
        for path in sorted(set(paths)):
            local = checkout / path
            data = local.read_bytes() if local.is_file() else get(f'https://raw.githubusercontent.com/{repo}/{sha}/{path}').read()
            if existing_lock.is_file():
                expected = json.loads(existing_lock.read_text())['files'][path]['sha256']
                if hashlib.sha256(data).hexdigest() != expected:
                    raise ValueError('Pinned source digest mismatch: ' + path)
            target = source / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            files[path] = {'sha256': hashlib.sha256(data).hexdigest(), 'url': f'https://github.com/{repo}/blob/{sha}/{path}'}
        docs = [d for p in manifests for d in yaml.safe_load_all((source / p).read_text(encoding='utf-8')) if d]
        images = sorted({c['image'] for d in docs if d['kind'] == 'Deployment' for c in d['spec']['template']['spec']['containers']})
        overrides = {i: i + ':1.4.2' for i in images} if key == 'teastore' else ({'mongo': 'mongo:4.0.28', 'rabbitmq:3': 'rabbitmq:3.8.34'} if key == 'train-ticket' else {})
        if key == 'online-boutique':
            historical = json.loads((old / 'image-lock.json').read_text())
            locked = {i: historical['images'][i] for i in images}
            lock_note = 'Reused historical digest lock resolved 2026-09-22; upstream source hash verified anew. Availability checked during deployment.'
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                resolved = dict(pool.map(resolve, sorted(set(overrides.get(i, i) for i in images))))
            locked = {i: resolved[overrides.get(i, i)] for i in images}
            lock_note = 'Registry manifest bytes verified against Docker-Content-Digest. Manifest digest is not proof of source-to-image reproducible build.'
        (dest / 'source-lock.json').write_text(json.dumps({'repository': 'https://github.com/' + repo, 'tag': tag, 'commit': sha, 'retrievedAt': datetime.now(timezone.utc).isoformat(), 'manifests': manifests, 'files': files}, indent=2), encoding='utf-8')
        (dest / 'image-lock.json').write_text(json.dumps({'recordedAt': datetime.now(timezone.utc).isoformat(), 'images': locked, 'overrides': overrides, 'note': lock_note}, indent=2), encoding='utf-8')
        print(key, len(docs), 'objects,', len(images), 'locked images', flush=True)


if __name__ == '__main__':
    main()
