"""Check the local eksctl schema and EKS-specific constraints without AWS."""
import hashlib
import json
from pathlib import Path
import sys
import jsonschema
import yaml

folder = Path(__file__).parent
raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != '96d99736023c3140799d5992a0591232ec0a38b257bc8f808b18ab317dfd0f88':
    raise ValueError('Expected upstream eksctl v0.234.0 schema')
cfg, c = [yaml.safe_load((folder/name).read_text()) for name in ['cluster.yaml','cilium.yaml']]
jsonschema.Draft7Validator(json.loads(raw)).validate(cfg)
node, = cfg['managedNodeGroups']
if not (node['minSize']==node['maxSize']==node['desiredCapacity']==1
        and cfg['metadata']['region']=='ap-southeast-2'
        and cfg['vpc']['nat']['gateway']=='Disable'
        and json.loads(next(a for a in cfg['addons'] if a['name']=='vpc-cni')['configurationValues'])['enableNetworkPolicy']=='false'
        and c['cni']=={'chainingMode':'aws-cni','exclusive':False}
        and c['hubble']['enabled'] is True and c['routingMode']=='native'
        and c['enableIPv4Masquerade'] is False):
    raise ValueError('Unexpected EKS/Cilium configuration')
print('Offline schema and configuration checks passed. No deployment.')
