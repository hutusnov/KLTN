"""Replay the three E3 suites and retain the interrupted checker attempts separately."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.audit_kind_gate import audit as suite
from scripts.e3_negative import audit, check, read, save

RUN = "50699326478"
EARLY = "50699029805"


def replay(folder):
    jobs = read(folder / f"job-{RUN}.json")
    rows = {}
    seen = set()
    for i in range(1, 4):
        job, = [j for j in jobs if j["name"] == f"trial ({i})"]
        start, a, b, end = [datetime.fromisoformat(job[k].replace("Z", "+00:00"))
                            for k in ("started", "removeStart", "removeEnd", "ended")]
        check(start < a <= b <= end and job["cleanup"] == "success", job)
        row = dict(jobSeconds=(end-start).total_seconds(), cleanupStepSeconds=(b-a).total_seconds())
        for run in (EARLY, RUN):
            archive = folder / f"NetPolGuard-regression-{i}-{run}-1.zip"
            with TemporaryDirectory() as tmp, ZipFile(archive) as z:
                z.extractall(tmp)
                root = Path(tmp)
                negative = audit(root / "negative")
                negative["archiveSha256"] = sha256(archive.read_bytes()).hexdigest()
                if run == EARLY:
                    check(not (root / "evidence/runtime").exists(), "Unexpected early suite")
                    row["excluded"] = negative
                    continue
                check(audit(root / "negative") == read(root / "negative/checked.json"), "Negative cases")
                row["negative"] = negative
                row["suite"] = data = suite(root)
                check(data["commit"] == "4bb216055792eb4d622ea2d8010a4dde2a52445a", "Revision")
                seen.update(x["runId"] for x in data["cases"].values())
        rows[str(i)] = row
    check(len(seen) == 12, "Repeated observations")
    return dict(run=RUN, excludedRun=EARLY, trials=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
