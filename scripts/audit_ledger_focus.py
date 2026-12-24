from scripts.ledger_focus import *
from scripts.ledger_retrieve import retrieve
from scripts.ledger_rules import analyzer,replacement,ROOT
from netpolguard.remediation.core import digest

def audit(source, original, focus_dir, retrieval_dir, binary, dest):
    check(sha256(binary.read_bytes()).hexdigest()==read(ROOT/"docs/experiments/npguard-metadata.json")["binarySha256"],"Binary")
    dest.mkdir()
    rows=[]
    for case in CASES:
        trial=source/case/"trial"
        inputs,record=replay(trial,case,COMMIT)
        path=original/case/"inference-request.json"
        check(sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==HASHES[case],"Original")
        expected=read(path)
        context=focus(inputs["request"])
        for mode,folder in [("focus",focus_dir),("retrieval",retrieval_dir)]:
            if mode=="retrieval":
                context["referenceNotes"]=retrieve(inputs["policy"])
            expected["messages"][-1]["content"]=json.dumps(context,ensure_ascii=False)
            payload,raw,result=[read(folder/case/(k+".json")) for k in ("payload","raw","result")]
            check(payload==expected and result["model"]==MODEL and raw["model"]==payload["model"],"Inference")
            verdict=screen(raw,inputs,read(trial/"reference/synthetic/evidence.json"))
            check(all(result[k]==v for k,v in verdict.items()),"Screen")
            after=json.loads(raw["message"]["content"])["policy"]
            items=replacement(read(trial/"after.json")["items"],dict(before=inputs["policy"],after=after))
            drift=analyzer(binary.resolve(),dest,"ledger",[],{"tam":inputs["tam"]})(mode+"-"+case,items)["tam"]
            snapshot=verdict["snapshot"]
            check(set(drift)=={"ledger/"+r for r in snapshot["remainingAlerts"]+snapshot["newAlerts"]},"Disagreement")
            rows.append(dict(case=case,mode=mode,seconds=round(result["seconds"],3),prompt=raw["prompt_eval_count"],
                             generated=raw["eval_count"],response=digest(raw),notes=list(context.get("referenceNotes",{})),
                             staticDrift=drift,screenPassed=verdict["passed"],runtimeVerified=None))
    save(dest/"summary.json",dict(exploratory=True,model=MODEL,rows=rows))

if __name__=="__main__":
    audit(*map(Path,sys.argv[1:]))
