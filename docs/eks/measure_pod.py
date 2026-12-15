"""Scoped resources for a disposable EKS-only measurement Pod."""
import json, sys
from pathlib import Path
from target import verified_client
from netpolguard.runtime.dedicated import IMAGE

root=Path(sys.argv[1])
k=verified_client(root)
lab="measure-"+root.name
rb="rbac.authorization.k8s.io"
subject=[dict(kind="ServiceAccount",namespace=lab,name="runner")]
apps=["kltn-s4-teastore","kltn-s4-online-boutique"]
def obj(kind,name,ns=None,**kwargs):
    meta=dict(name=name,labels={"kltn-run":root.name})
    if ns:
        meta["namespace"]=ns
    return dict(apiVersion=rb+"/v1" if "Role" in kind else "v1",kind=kind,metadata=meta,**kwargs)
def rule(group,resources,verbs,names=None):
    data=dict(apiGroups=[group],resources=resources.split(),verbs=verbs.split())
    if names:
        data["resourceNames"]=names
    return data
def bind(name,ns=None):
    kind="RoleBinding" if ns else "ClusterRoleBinding"
    return obj(kind,name,ns,subjects=subject,roleRef=dict(apiGroup=rb,kind="ClusterRole",name=name))
if len(sys.argv)==2:
    agent=k.run(["get","pods","-n","kube-system","-l","k8s-app=cilium","-o","json"])["items"]
    if len(agent)!=1:
        raise ValueError("Expected single agent")
    read=[rule("","pods services nodes namespaces","get list"),
          rule("","namespaces","create"),rule("","namespaces","delete",apps),
          rule("apps","deployments replicasets","get list"),
          rule("discovery.k8s.io","endpointslices","get list"),
          rule("networking.k8s.io","networkpolicies","get list"),
          rule("cilium.io","ciliumendpoints ciliumnetworkpolicies ciliumclusterwidenetworkpolicies","get list")]
    write=[rule("","pods","create delete watch"),rule("","pods/exec","get create"),
           rule("","services","create patch"),rule("","serviceaccounts","get create patch"),rule("","events","list"),
           rule("apps","deployments","create patch watch"),
           rule("networking.k8s.io","networkpolicies","create patch delete")]
    items=[obj("Namespace",lab),obj("ServiceAccount","runner",lab),
           obj("ClusterRole",lab,rules=read),bind(lab),
           obj("ClusterRole",lab+"-app",rules=write),
           obj("ClusterRole",lab+"-observe",rules=[rule("","pods/exec","get create",[agent[0]["metadata"]["name"]])]),
           bind(lab+"-observe","kube-system"),
           obj("Pod","runner",lab,spec=dict(serviceAccountName="runner",restartPolicy="Never",
               activeDeadlineSeconds=10800,securityContext=dict(runAsNonRoot=True,runAsUser=10001,fsGroup=10001,seccompProfile=dict(type="RuntimeDefault")),
               containers=[dict(name="runner",image=IMAGE,command=["sleep","10800"],workingDir="/work",
                   env=[dict(name="HOME",value="/work")],resources=dict(requests=dict(cpu="100m",memory="256Mi"),limits=dict(cpu="1",memory="768Mi")),
                   securityContext=dict(allowPrivilegeEscalation=False,capabilities=dict(drop=["ALL"])),
                   volumeMounts=[dict(name="work",mountPath="/work")])],volumes=[dict(name="work",emptyDir={})]))]
    path=root/"runner-resources.json"
else:
    ns=sys.argv[2]
    if ns not in apps:
        raise ValueError(ns)
    meta=k.run(["get","ns",ns,"-o","json"])["metadata"]
    if meta["uid"]!=sys.argv[3] or meta["annotations"]["netpolguard.io/experiment-run"]!=sys.argv[4]:
        raise ValueError("Owner mismatch")
    items=[bind(lab+"-app",ns)]
    path=root/("binding-"+meta["uid"]+".json")
with path.open("x") as f:
    json.dump(dict(apiVersion="v1",kind="List",items=items),f,indent=2)
print(k.run(["create","-f",str(path)],raw=True,timeout=100))
