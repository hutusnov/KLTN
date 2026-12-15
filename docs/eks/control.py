"""Run a disposable TCP control on a verified EKS lab."""
import json, sys, time
from pathlib import Path
from netpolguard.runtime.probe import Kubectl
from target import verified_client

def main():
    out = Path(sys.argv[1])
    k = verified_client(out)
    ns = "control-" + out.name
    path = out / ("control-" + str(time.time_ns()))
    path.mkdir()
    def save(name, value):
        p = path / (name + ".json")
        p.write_text(json.dumps(value, indent=2), encoding="utf-8")
        return str(p)
    image = next(c["image"] for obj in json.loads(Path("benchmarks/applications/teastore/generated/app.json").read_text())["items"] if obj["kind"]=="Deployment" for c in obj["spec"]["template"]["spec"]["containers"] if c["image"].startswith("python:"))
    uid = k.run(["create","ns",ns,"-o","json"])["metadata"]["uid"]
    save("namespace",dict(uid=uid,name=ns))
    try:
        for role in ("client","server"):
            obj = dict(apiVersion="v1",kind="Pod",metadata=dict(name=role,namespace=ns,labels=dict(role=role)),spec=dict(automountServiceAccountToken=False,containers=[dict(name="test",image=image,command=["python3","-m","http.server","8080"] if role=="server" else ["sleep","1800"])]))
            k.run(["create","-f",save(role,obj),"-o","json"])
        k.run(["wait","-n",ns,"--for=condition=Ready","pod","--all","--timeout=150s"],timeout=165,raw=True)
        def pod(role):
            return k.pods(dict(id=role,namespace=ns,podSelector=dict(role=role)))[0]
        src,dst=pod("client"),pod("server")
        save("endpoints",[src,dst])
        save("cep",k.run(["get","cep","-n",ns,"-o","json"]))
        allow=k.tcp(src,dst,8080,3,"test")
        save("allow",allow)
        if allow["outcome"]!="connected":
            raise ValueError("Allow failed")
        deny=dict(apiVersion="networking.k8s.io/v1",kind="NetworkPolicy",metadata=dict(name="deny",namespace=ns),spec=dict(podSelector=dict(matchLabels=dict(role="server")),policyTypes=["Ingress"],ingress=[]))
        k.run(["create","-f",save("policy",deny),"-o","json"])
        time.sleep(8)
        result=k.tcp(src,dst,8080,3,"test")
        save("deny",result)
        event=k.policy_drop(src,dst,8080,result)
        save("event",event)
        if result["outcome"]=="connected" or not event or src!=pod("client") or dst!=pod("server"):
            raise ValueError("No stable policy proof")
        print("Verified TCP and POLICY_DENIED")
    finally:
        if k.run(["get","ns",ns,"-o","json"])["metadata"]["uid"]!=uid:
            raise ValueError("Namespace changed")
        save("cleanup",k.run(["delete","ns",ns,"--timeout=120s"],timeout=135,raw=True))

if __name__=="__main__":
    main()
