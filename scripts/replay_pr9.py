"""Recompute E3 outcomes from the three artifacts of PR 9."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
from datetime import datetime

from scripts.audit_kind_gate import audit
from scripts.e3_negative import audit as negative, read, check, save

HEAD = "22d9189faf975bd173ecac19d7ebd622d68d97d5"
BASE = "68196db72956833b11c9b5c58cc7d72566ee275d"
RUN = 51481506270


def replay(folder):
    jobs = read(folder / "jobs.json")
    rows = []
    ids = set()
    for i in range(1, 4):
        job, = [j for j in jobs if j["name"] == f"trial ({i})"]
        check(job["run_id"] == RUN and job["head_sha"] == HEAD and job["conclusion"] == "success", "Job")
        cleanup, = [s for s in job["steps"] if s["name"] == "Record status and remove cluster"]
        check(cleanup["conclusion"] == "success", "Cleanup step")
        path = folder / f"e3-pr-{i}-{RUN}-1.zip"
        with TemporaryDirectory() as tmp, ZipFile(path) as archive:
            archive.extractall(tmp)
            root = Path(tmp)
            check(read(root / "pr.json") == dict(number=9, head=HEAD, base=BASE), "PR revision")
            check((root / "revision.txt").read_text().strip() == HEAD, "Checkout")
            early = negative(root / "negative")
            check(early == read(root / "negative/checked.json"), "Negative cases")
            suite = audit(root)
            check(suite["commit"] == HEAD, "Tested revision")
            ids.update(x["runId"] for x in suite["cases"].values())
            start, end = [datetime.fromisoformat(job[k].replace("Z", "+00:00"))
                          for k in ("started_at", "completed_at")]
            rows.append(dict(job=job["id"], seconds=(end-start).total_seconds(),
                             sha256=sha256(path.read_bytes()).hexdigest(), negative=early, suite=suite))
    check(len(ids) == 12, "Repeated observations")
    return dict(pr=9, run=RUN, head=HEAD, base=BASE, trials=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
