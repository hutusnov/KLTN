"""Replay the published aggregate tables without consulting either review form."""
import csv
import json
import hashlib
from pathlib import Path
from statistics import median
from collections import defaultdict

SOURCE=Path(__file__).resolve().parents[1]/"experiments"
APPS={"teastore":21,"online-boutique":27}
FIELDS=("tp","fp","fn","tn","wrongDirection","over","under")


def check(ok,name):
    if not ok:
        raise ValueError(name)


def ratio(n,d):
    return n/d if d else None


def stats(rows):
    out={k:sum(x[k] for x in rows) for k in FIELDS}
    t,f,m,n=[out[k] for k in ("tp","fp","fn","tn")]
    missing=sum(x["untested"] for x in rows)
    observed=t+f+m+n
    check(observed+missing==48*len(rows),"accounting")
    return dict(out, pairs=len(rows),observed=observed,untested=missing,
                precision=ratio(t,t+f),recallObserved=ratio(t,t+m),
                f1Observed=ratio(2*t,2*t+f+m),fprObserved=ratio(f,f+n))


def timing(rows):
    check(all(x[0]>0 and x[1]>0 and x[2]>0 and x[3]>0 for x in rows),"timing")
    return dict(pairs=len(rows),fullAttempts=sum(x[0] for x in rows),
        selectedAttempts=sum(x[1] for x in rows),
        medianAttemptReduction=round(median(100*(1-b/a) for a,b,c,d in rows),2),
        medianTimeReduction=round(median(100*(1-d/c) for a,b,c,d in rows),2),
        nonFaster=sum(d>=c for a,b,c,d in rows))


def analyze():
    hashes={}
    def text(name):
        s=(SOURCE/name).read_text(encoding="utf-8-sig")
        hashes[name]=hashlib.sha256(s.encode()).hexdigest()
        return s
    def csvrows(name):
        return list(csv.DictReader(text(name).splitlines()))
    ref=json.loads(text("rq1-replay.json"))
    check(ref["labels"]=="preliminary","label status changed")
    rows=csvrows("ec2-180/pairs.csv")
    expected={(a,c) for a in APPS for c in ref["byMutation"]}
    check(len(expected)==18 and len(rows)==180 and
          {(r["application"],r["case"],int(r["round"]),r["profile"]) for r in rows} ==
          {(a,c,i,p) for a,c in expected for i in range(1,6) for p in ("small","medium")},"schedule")
    groups=defaultdict(list)
    cost=defaultdict(list)
    reference={}
    for r in rows:
        a,c=r["application"],r["case"]
        for method,tag in (("full","full"),("S1","change")):
            row={k:int(r[tag+"_"+k]) for k in FIELDS+("untested",)}
            check(min(row.values())>=0 and row["untested"]==(0 if tag=="full" else 48-APPS[a]),"scope")
            check(sum(row[k] for k in ("tp","fp","fn","tn","untested"))==48,"per pair accounting")
            check(row["over"]+row["under"]==row["tp"]+row["fp"],"drift count")
            if tag=="full":
                key=(r["profile"],a+"/"+c)
                attempts=int(r["full_attempts"])
                check(reference.setdefault(key,attempts)==attempts,"unstable full attempts")
            for g in ("all",a,c,a+"/"+c):
                groups[method+"/"+g].append(row)
        cost["S1/"+r["profile"]+"/"+a].append(tuple(float(r[k]) for k in
                         ("full_attempts","change_attempts","full_seconds","change_seconds")))
    scores={k:stats(v) for k,v in groups.items()}
    for g,base in [("all",ref["overall"]),*ref["byMutation"].items()]:
        check(all(scores["full/"+g][k]==base[k] for k in FIELDS),"disagreement "+g)
    decisions=json.loads(text("s2-decisions.json"))
    for i,f in enumerate(("r1/pairs","r23/pairs-r2","r23/pairs-r3","r45/pairs-r4","r45/pairs-r5"),1):
        batch=csvrows("s2-small-"+f+".csv")
        check(len(batch)==18 and {tuple(r["case"].split("/")) for r in batch}==expected,"S2 round")
        count=0
        for r in batch:
            count+=len(json.loads(r["referenceDrift"]))
            check(int(r["fullAttempts"])==reference["small",r["case"]],"small profile")
            check(json.loads(r["referenceDrift"])==json.loads(r["selectedDrift"])
                  and int(r["untestedCount"])==46,"S2 scope")
            cost["S2/small/"+r["case"].split("/")[0]].append(tuple(float(r[k]) for k in
                 ("fullAttempts","s2Attempts","fullSeconds","s2Seconds")))
        check(count==16,"small drift total")
    medium=csvrows("s2-medium-stages.csv")
    check(len(medium)==18 and {tuple(r["case"].split("/")) for r in medium}==expected,"medium")
    for r in medium:
        check(r["sameDrifts"]=="True","medium drift")
        cost["S2/medium/block-"+r["block"]].append((reference["medium",r["case"]],int(r["s2_targetSamples"]),
              float(r["full_branchSeconds"]),float(r["s2_branchSeconds"])))
    check(sum(int(r["referenceDrifts"]) for r in medium)==16,"medium drift total")
    check(sum(reference["medium",r["case"]] for r in medium)==8514,"medium profile")
    check(sum(int(r["s2_targetSamples"]) for r in medium)==432,"medium count")
    for p,ref_count in (("small",90),("medium",18)):
        rel=decisions[p]["relations"]
        check(decisions[p]["pairs"]==ref_count and rel["targetObserved"]==2*ref_count
              and rel["otherObserved"]==0 and rel["detected"]==rel["referenceDrift"]==ref_count*8//9,"S2 reference")
    return dict(labels="preliminary",runtimeExecuted=False,scores=scores,
                timing={k:timing(v) for k,v in cost.items()},S2=decisions,sha256LF=hashes)


if __name__=="__main__":
    import sys
    data=analyze()
    with Path(sys.argv[1]).open("x",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.write("\n")
    for name in ("full/all","S1/all","S1/teastore","S1/online-boutique"):
        print(name,data["scores"][name])
    for name,record in sorted(data["timing"].items()):
        print(name,list(record.values()))
