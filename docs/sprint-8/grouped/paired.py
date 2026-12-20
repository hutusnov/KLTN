"""Freeze paired development inputs. Generate once or recheck saved responses offline."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import hashlib
from netpolguard.remediation.core import digest, model_request, propose_group, validate_proposal
from netpolguard.remediation.snapshot import assess
from netpolguard.remediation.local import generate, exchange, endpoint_url

ROOT=Path(__file__).resolve().parents[3]
DOCS=ROOT/"docs/experiments"
MODEL="qwen3:4b"
HASH="359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7"
OPTIONS=dict(num_ctx=8192,num_predict=2048,temperature=0,seed=42)


def read(p):
    return json.loads(p.read_bytes())


def write(p,obj):
    with p.open("x",encoding="utf8",newline="\n") as f:
        json.dump(obj,f,indent=2,ensure_ascii=False)
        f.write("\n")


def check(ok,detail):
    if not ok:
        raise ValueError(detail)


def inputs(folder):
    ref=read(DOCS/"rq3-paired-v1.json")
    check(read(folder/"manifest.json")==ref,"manifest mismatch")
    cases={}
    for key,item in ref["inputs"].items():
        data={k:read(folder/key/(k+".json")) for k in item["digests"]}
        check(all(digest(v)==item["digests"][k] for k,v in data.items()),"input mismatch")
        args=(data["tam"],data["oam"],data["policy"],item["target"])
        check(model_request(*args, group_missing=True)==data["request"],"prompt mismatch")
        check([r["relationId"] for r in data["request"]["observedDrift"]]==item["alerts"],"alerts")
        rule=propose_group(*args)
        screen=assess(args[0],args[1],data["evidence"],rule)
        check(screen["status"]=="prepared-unverified" and
              screen["afterSha256"]==read(DOCS/(key+"-patch-runtime.json"))["afterSha256"],"rule")
        cases[key]=(args,data,rule,screen)
    return cases


def freeze(cases,folder):
    folder.mkdir()
    write(folder/"plan.json",dict(createdAt=datetime.now(timezone.utc).isoformat(),model=MODEL,
          modelDigest=HASH,options=OPTIONS,server="0.40.16",attemptsPerCase=1,
          timeoutSeconds=900,revision="ingress-group-v1",independentEvaluation=False,
          inputs=read(DOCS/"rq3-paired-v1.json")["inputs"]))
    for k,(_,_,rule,screen) in cases.items():
        write(folder/(k+"-rule.json"),rule)
        write(folder/(k+"-rule-screen.json"),screen)


def check_plan(folder):
    p=read(folder/"plan.json")
    check(p["modelDigest"]==HASH and p["model"]==MODEL and p["options"]==OPTIONS
          and p["inputs"]==read(DOCS/"rq3-paired-v1.json")["inputs"]
          and p["attemptsPerCase"]==1 and p["timeoutSeconds"]==900 and p["server"]=="0.40.16"
          and p["revision"]=="ingress-group-v1" and p["independentEvaluation"] is False,"plan")


def run(cases,folder,url):
    check_plan(folder)
    url=endpoint_url(url)
    check(exchange(url,"/api/version")["version"]=="0.40.16","server version")
    check([m["digest"] for m in exchange(url,"/api/tags")["models"] if m["name"]==MODEL]==[HASH],"model")
    check(not any((folder/k).exists() for k in cases),"preserve all first responses")
    for k,(args,data,_,_) in cases.items():
        res=generate(*args,MODEL,url,folder/k,timeout=900,max_tokens=2048,context_tokens=8192,group_missing=True)
        check(read(folder/k/"request.json")==data["request"],"changed input")
        print(k,res["status"],res.get("error",""),flush=True)


def expand(policy):
    # Only explicit, bounded peers and TCP ports. Never treat omitted fields as empty sets.
    spec=policy["spec"]
    if set(spec)!={"podSelector","policyTypes","ingress"} or spec["policyTypes"]!=["Ingress"]:
        return None
    pairs=set()
    for clause in spec["ingress"]:
        if set(clause)!={"from","ports"} or not clause["from"] or not clause["ports"]:
            return None
        for peer in clause["from"]:
            if set(peer)!={"podSelector"} or set(peer["podSelector"])!={"matchLabels"} or not peer["podSelector"]["matchLabels"]:
                return None
            for port in clause["ports"]:
                if set(port)!={"protocol","port"} or port["protocol"]!="TCP" or type(port["port"])!=int:
                    return None
                pairs.add((digest(peer),port["port"]))
    return (policy["metadata"],spec["podSelector"],sorted(pairs)) if pairs else None


def score(cases,folder):
    check_plan(folder)
    result={}
    for k,(args,data,rule,screen) in cases.items():
        sub=folder/k
        gen=read(sub/"generation.json")
        check(read(folder/(k+"-rule.json"))==rule and read(folder/(k+"-rule-screen.json"))==screen,"rule output")
        check(read(sub/"request.json")==data["request"] and gen["retryCount"]==0,"request")
        check(gen["modelDigest"]==HASH and read(sub/"server-version.json")["version"]=="0.40.16","model")
        payload=read(sub/"inference-request.json")
        check(payload["options"]==OPTIONS and json.loads(payload["messages"][-1]["content"])==data["request"],"payload")
        row=dict(rule=screen,modelStatus=gen["status"],wallSeconds=gen["wallSeconds"],
                 modelInvoked=gen["modelInvoked"],observedBefore=len(data["request"]["observedDrift"]),
                 relations=len(args[0]["relations"]),error=gen.get("error"),runtimeVerifiedModel=None)
        if (sub/"raw-response.json").exists():
            raw=read(sub/"raw-response.json")
            row.update(promptTokens=raw.get("prompt_eval_count"),outputTokens=raw.get("eval_count"))
        if gen["status"]=="prepared-unverified":
            proposal=read(sub/"proposal.json")
            before,after=validate_proposal(proposal,args[0])
            response=json.loads(raw["message"]["content"])
            check(raw.get("done") and raw.get("done_reason")=="stop" and raw["model"]==MODEL and
                  proposal["method"]=="model-import" and proposal["provenance"]["digest"]==HASH
                  and before==args[2] and response==read(sub/"response.json")
                  and response["policy"]==after and response["explanation"]==proposal["explanation"],"proposal provenance")
            row["model"]=assess(args[0],args[1],data["evidence"],proposal)
            row["samePolicy"]=after==rule["after"]
            m,r=expand(after),expand(rule["after"])
            row["sameExplicitIngressPairs"]=m==r if m and r else None
        result[k]=row
    files={f.relative_to(folder).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
           for f in sorted(folder.rglob("*")) if f.is_file()}
    return dict(independentEvaluation=False,runtimeExecuted=False,cases=result,sha256=files)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["freeze","run","score"])
    p.add_argument("group",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--endpoint",default="http://127.0.0.1:11589")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    cases=inputs(a.group)
    if a.action=="freeze":
        freeze(cases,a.folder)
    elif a.action=="run":
        run(cases,a.folder,a.endpoint)
    else:
        if not a.out or a.out.resolve().is_relative_to(a.folder.resolve()):
            p.error("store --out separately")
        write(a.out,score(cases,a.folder))
