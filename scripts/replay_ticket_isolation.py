"""Verify the separate, explicitly declared service isolation experiment."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.ticket_archive_index import unpack
from scripts.ticket_isolation import CASES
from scripts.audit_ticket_slice import audit, check, read, save

HASHES = {
    "isolate-config": "e8d78077c051e28edafe69c60de4d0d03fde7f1202e8cc731be443c3a8faba49",
    "isolate-station": "37c0ae39092c8b04f670e4b4ac50c382b00770d1ee0f2ecc69624f20edaf8537",
}


def directions(case, stage, samples):
    actual = {}
    for key, (rid, src, dst, port) in CASES.items():
        rows = [s for s in samples if (s["source"], s["destination"], s["port"], s["protocol"])
                == (src, dst, port, "TCP")]
        if stage == "selected" and key != case:
            check(not rows, "Unexpected reverse sample")
            continue
        row, = rows
        allowed = stage == "open" or (stage in ("reference", "selected") and key == case)
        check(row["outcome"] == ("connected" if allowed else "policy-denied"), (stage, rid))
        actual[rid] = row["outcome"]
    return actual


def replay(archives):
    results, seen = {}, set()
    for case, digest in HASHES.items():
        with TemporaryDirectory() as tmp:
            path = archives / f"NetPolGuard-ticket-{case}-50816191309-1.zip"
            unpack(path, Path(tmp), digest)
            root = Path(tmp) / "trial"
            row = audit(root, case)
            check(row["commit"].startswith("84529347"), "Revision")
            outcomes = {}
            for stage in row["stages"]:
                ev = read(root / stage / "synthetic/evidence.json")
                check(ev["runId"] and ev["runId"] not in seen, "Repeated run")
                seen.add(ev["runId"])
                outcomes[stage] = directions(case, stage, ev["samples"])
            results[case] = dict(**row, artifact=path.name, sha256=digest, outcomes=outcomes)
    return results


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Use a fresh output")
    save(output, replay(archives))
