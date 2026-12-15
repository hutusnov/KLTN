"""Read-only EKS target check. Reject the wrong account before any EKS call."""
import argparse
import json
import re
import subprocess
from pathlib import Path
import yaml

ACCOUNT = "121378765151"
REGION = "ap-southeast-2"


def check(profile, name):
    def aws(*args):
        return json.loads(subprocess.check_output(
            ['aws', *args, '--profile', profile, '--region', REGION,
             '--no-cli-pager', '--output', 'json'], timeout=35))
    if aws('sts','get-caller-identity')['Account'] != ACCOUNT:
        raise ValueError('Wrong account. No EKS request made.')
    if not re.fullmatch(r'kltn-eks-viet-[a-z0-9-]+',name):
        raise ValueError('Wrong cluster name')
    c = aws('eks','describe-cluster','--name',name)['cluster']
    arn = f'arn:aws:eks:{REGION}:{ACCOUNT}:cluster/{name}'
    if (c['arn'] != arn or c['status'] != 'ACTIVE' or
        any(c['tags'].get(k) != v for k,v in
            {'Owner':'quoc-viet','Environment':'eks-viet','Project':'NetPolGuard'}.items())):
        raise ValueError('Cluster ownership or status mismatch')
    return c


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--profile', required=True)
    p.add_argument('--name', required=True)
    p.add_argument('--kubeconfig',required=True,type=Path)
    a = p.parse_args()
    cluster = check(a.profile,a.name)
    cfg = yaml.safe_load(a.kubeconfig.read_text(encoding='utf-8'))
    arn = cluster['arn']
    if len(cfg['contexts']) != 1 or len(cfg['clusters']) != 1:
        raise ValueError('Use a dedicated kubeconfig')
    ctx, entry = cfg['contexts'][0],cfg['clusters'][0]
    if (ctx['name'] != arn or ctx['context']['cluster'] != arn or entry['name'] != arn
        or entry['cluster']['server'] != cluster['endpoint']
        or entry['cluster']['certificate-authority-data'] != cluster['certificateAuthority']['data']
        or entry['cluster'].get('insecure-skip-tls-verify')):
        raise ValueError('Wrong context, endpoint or certificate')
    print('Target matches. Check RBAC and controls before E2.')

def verified_client(root):
    """Require the original cluster CA and DNS identity, even via SSM."""
    import os
    from urllib.parse import urlparse
    from netpolguard.runtime.probe import Kubectl
    profile = os.environ["AWS_PROFILE"]
    cluster = check(profile, "kltn-eks-viet-" + root.name)
    path = Path(os.environ["KUBECONFIG"])
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if cluster["tags"].get("Run") != root.name or config["current-context"] != cluster["arn"]:
        raise ValueError("Wrong run or context")
    if any(len(config[k]) != 1 for k in ("clusters", "contexts", "users")):
        raise ValueError("Use a dedicated config")
    entry = config["clusters"][0]["cluster"]
    api = cluster["endpoint"]
    if entry.get("insecure-skip-tls-verify") or entry.get("certificate-authority-data") != cluster["certificateAuthority"]["data"]:
        raise ValueError("Unverified API certificate")
    if entry["server"] != api and not (
        entry["server"] == "https://127.0.0.1:18443" and
        entry.get("tls-server-name") == urlparse(api).hostname
    ):
        raise ValueError("Unexpected server")
    auth = config["users"][0]["user"]["exec"]
    if auth["command"] != "aws" or {"name":"AWS_PROFILE","value":profile} not in auth.get("env", []):
        raise ValueError("Wrong AWS profile")
    return Kubectl(cluster["arn"],path)
