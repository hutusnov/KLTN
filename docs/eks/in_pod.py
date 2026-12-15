"""Measure from the temporary Pod. The operator grants write access per owned namespace."""
import hashlib, json, os, sys, time
from pathlib import Path
from run_120 import barrier, imported_matches
from netpolguard.runtime import dedicated
from netpolguard.experiments.runner import Experiment

def main():
    app, folder, context, digest = sys.argv[1:]
    sa = Path("/var/run/secrets/kubernetes.io/serviceaccount")
    ns = (sa/"namespace").read_text().strip()
    if not ns.startswith("measure-e1-") or not context.endswith("/kltn-eks-viet-"+ns[8:]):
        raise ValueError("Wrong lab")
    if hashlib.sha256((sa/"ca.crt").read_bytes()).hexdigest()!=digest:
        raise ValueError("Wrong CA")
    if app not in ("teastore","online-boutique") or not folder.startswith(app+"-") or "/" in folder:
        raise ValueError("Scope mismatch")
    config=Path("config-"+folder)
    with config.open("x") as f:
        json.dump({"apiVersion":"v1","kind":"Config","current-context":context,
            "clusters":[{"name":context,"cluster":{"server":"https://kubernetes.default.svc","certificate-authority":str(sa/"ca.crt")}}],
            "contexts":[{"name":context,"context":{"cluster":context,"user":"runner"}}],
            "users":[{"name":"runner","user":{"tokenFile":str(sa/"token")}}]}, f)
    dedicated.barrier=barrier
    dedicated.imported_matches=imported_matches

    class LabExperiment(Experiment):
        def apply(self, items, dry_run=False):
            if not getattr(self,"bound",False):
                for _ in range(180):
                    if Path("bound-"+folder).is_file():
                        self.owned()
                        self.bound=True
                        break
                    time.sleep(1)
                else:
                    raise TimeoutError("No scoped role binding")
            return super().apply(items,dry_run)

    test=LabExperiment(Path("benchmarks/applications")/app/"generated",folder,context,str(config.resolve()),
                       repeats=3,attempts=1,seed=20261020,wait_timeout=240,probe_cpu_limit="1000m")
    result=test.execute()
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="passed" else 3

if __name__=="__main__":
    sys.exit(main())
