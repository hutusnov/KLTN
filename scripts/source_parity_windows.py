"""Measure historical observation windows only. Direct client logs did not exist."""
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

from scripts.source_parity import SOURCES, check, compare_sources

PIN = "aa3198750516eabf64dbb0524bced70fb2f705ffd9b106c26c22261d60f986e9"


def timing(archive):
    payload = archive.read_bytes()
    check(sha256(payload).hexdigest() == PIN, "Unexpected E3 bundle")
    records = []
    with ZipFile(BytesIO(payload)) as outer:
        for job in range(1, 4):
            name = f"e3-pr-{job}-51481506270-1.zip"
            with ZipFile(BytesIO(outer.read(name))) as bundle:
                for stage in ("baseline", "blocked", "open", "restored"):
                    e = json.loads(bundle.read(f"evidence/runtime/{stage}/evidence.json"))
                    rows = compare_sources(e, dict.fromkeys(SOURCES, []))
                    check(len(rows) == 6 and all(r["status"] == "inconclusive" for r in rows), "Missing logs")
                    for row in rows:
                        start, end = (datetime.fromisoformat(row[k]) for k in ("windowStart", "windowEnd"))
                        records.append(dict(job=job, stage=stage, source=row["source"],
                                            destinationUid=row["destinationUid"], seconds=(end-start).total_seconds()))
    times = [r["seconds"] for r in records]
    return dict(archiveSha256=PIN, sourceComparisonExecuted=False, windows=records,
                minimumSeconds=min(times), medianSeconds=median(times), maximumSeconds=max(times))


if __name__ == "__main__":
    result = timing(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf8") as dest:
        json.dump(result, dest, indent=2)
        dest.write("\n")
