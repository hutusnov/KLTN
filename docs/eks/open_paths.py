"""Check declared TCP allow paths without policy in a fresh EKS namespace."""
import json, sys, time
from pathlib import Path
from netpolguard.runtime.probe import Kubectl
from netpolguard.runtime.dedicated import pod_manifest, probe_record
from netpolguard.experiments.runner import validate_bundle
from target import verified_client

def main():
    root=Path(sys.argv[1])
    app=sys.argv[2]
    if app not in ("teastore","online-boutique"):
        raise ValueError(app)
    data=validate_bundle(Path("benchmarks/applications")/app/"generated")
    tam=data["tam"]
    k = verified_client(root)
    out=root/("open-"+app+"-"+str(time.time_ns()))
    out.mkdir()
    def save(key,obj):
        p=out/(key+".json")
        p.write_text(json.dumps(obj,indent=2),encoding="utf8")
        return str(p)
    ns="kltn-s4-"+app
    if any(r["metadata"]["namespace"]!=ns or r["kind"] not in ("Deployment","Service","ServiceAccount") for r in data["app"]["items"]):
        raise ValueError("Invalid scope")
    uid=k.run(["create","namespace",ns,"-o","json"])["metadata"]["uid"]
    save("namespace",dict(name=ns,uid=uid))
    try:
        k.run(["create","-f",save("app",data["app"])],raw=True)
        k.run(["wait","-n",ns,"--for=condition=Available","deployment","--all","--timeout=270s"],raw=True,timeout=290)
        if k.run(["get","networkpolicies","-n",ns,"-o","json"])["items"]:
            raise ValueError("Unexpected policies")
        pods={}
        for w in tam["workloads"]:
            rows=k.pods(dict(w,podSelector=w["matchLabels"]))
            if len(rows)!=1:
                raise ValueError("Expected one replica")
            pods[w["id"]]=rows[0]
        save("pods",pods)
        allow=[r for r in tam["relations"] if r["expected"]=="allow"]
        sources={}
        for i,key in enumerate(sorted({r["source"] for r in allow})):
            src=pods[key]
            raw=k.run(["get","pod",src["name"],"-n",ns,"-o","json"])
            name="npg-open-"+str(i)
            manifest=pod_manifest(src,raw,root.name,name)
            k.run(["create","-f",save(name,manifest)],raw=True)
            sources[key]=name
        save("sources",sources)
        for key,name in sources.items():
            k.run(["wait","-n",ns,"--for=condition=ContainersReady","pod/"+name,"--timeout=90s"],raw=True,timeout=105)
            sources[key]=probe_record(k.run(["get","pod",name,"-n",ns,"-o","json"]))
        save("probes",sources)
        for r in allow:
            if r["protocol"]!="TCP":
                raise ValueError("Unsupported transport")
            result=k.tcp(sources[r["source"]],pods[r["destination"]],r["port"],3,"probe")
            save(r["id"],dict(relation=r,result=result))
            if result["outcome"]!="connected":
                raise ValueError(r["id"])
        print(app,len(allow),"allow paths connected before policy")
    finally:
        save("inventory",k.run(["get","pods,services,endpointslices","-n",ns,"-o","json"]))
        if k.run(["get","namespace",ns,"-o","json"])["metadata"]["uid"]!=uid:
            raise ValueError("Namespace changed")
        save("cleanup",k.run(["delete","namespace",ns,"--timeout=150s"],raw=True,timeout=170))

if __name__=="__main__":
    main()
