"""Verify the original or counterbalanced ZIP files from the automatic confirmation experiment."""
import hashlib
from pathlib import Path
import tempfile
import zipfile

from scripts.ticket_confirmation import audit, read, save, check, CONFIG

HASHES = {
    "equivalent-peer": "3223b49c3d6608115f0453e99646029aa98b366dc571f72ccdd2998402ebd545",
    "price-equivalent": "ce85526024b4e68a5f17d99ac6e28c633cb29d80dd036c0bd75d6ebb79c95c9d",
    "price-wide": "a925bab5fae0d0fb85d57a2f21d5767dedd9280274ffbd84c11819e87677d09d",
}


def replay(folder, reverse=False):
    run = 50652978078 if reverse else 50651637186
    commit = "057d3ef156ad9c095418cda4751a4f9b913b11fb" if reverse else "0dcdaba21168995ef14485f86841fffa14b5aa69"
    hashes = SECOND if reverse else HASHES
    rows = {}
    for case, expected in hashes.items():
        attempt = 2 if reverse and case == "price-equivalent" else 1
        path = folder / f"ticket-{case}-{run}-{attempt}.zip"
        check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, case)
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
            z.extractall(tmp)
            root = Path(tmp) / "trial"
            row = audit(root, case)
            check(row == read(root / "verified.json") and
                  row["run"]["commit"] == commit and
                  row["run"].get("first", "selected") == ("reference" if reverse else "selected"), "Replay mismatch")
            for phase in ("selected", "full") if row["decision"]["confirmed"] else ("selected",):
                ev = read(root / "confirmation" / phase / "evidence.json")
                check(ev["effectiveConfig"] == CONFIG and ev["inventoryStable"], case)
            check(read(root / "reference/synthetic.time.json")["exit"] == row["decision"]["exitCode"],
                  "Different final codes")
            row["gateAttempts"] = row["attempts"]["selected"] + row["attempts"].get("full", 0)
            row["reductionPct"] = 100 * (1 - row["gateSeconds"] / row["referenceSeconds"])
            rows[case] = row
    return dict(run=run, sha256=hashes, cases=rows)


SECOND = {
    "equivalent-peer": "fd9878fb9a6720a40f310d6c62fec9b5e5639c74d89c87bec948848832e2e596",
    "price-equivalent": "fabcae6e6bd00d6dd40a16036f6bc6a3ae49055ec4596287a1e9d820aafc988d",
    "price-wide": "d77c12c9f36c4d5a8ce35832cc330be0e1a0d9f7e8010d04eaa0abe869a9cef0",
}
FAILED = "7a16e4f13ba8f9f83cb9082819a75117378b4d71355e1b1aa62678b7b719911a"


def paired(folder):
    bad = folder / "ticket-price-equivalent-50652978078-1.zip"
    check(hashlib.sha256(bad.read_bytes()).hexdigest() == FAILED, "Missing failed attempt")
    with zipfile.ZipFile(bad) as z:
        check(b"429 Too Many Requests" in z.read("events.txt") and
              b"workload-readiness timed out" in z.read("trial/open/synthetic/evidence.json")
              and not any(k.startswith("trial/confirmation/") for k in z.namelist()), "Failure evidence")
    first, second = replay(folder), replay(folder, reverse=True)
    for case, left in first["cases"].items():
        right = second["cases"][case]
        check(left["decision"] == right["decision"] and left["attempts"] == right["attempts"],
              "Order changed outcome")
    rows = list(first["cases"].values()) + list(second["cases"].values())
    totals = {key: sum(row[key] for row in rows) for key in ("gateSeconds", "referenceSeconds", "gateAttempts")}
    totals["referenceAttempts"] = sum(row["attempts"]["reference"] for row in rows)
    totals["reductionPct"] = 100 * (1 - totals["gateSeconds"] / totals["referenceSeconds"])
    return dict(selectedFirst=first, referenceFirst=second, totals=totals,
                excluded=dict(sha256=FAILED, run=50652978078, case="price-equivalent", attempt=1,
                              reason="image pull 429 before measurement"))

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--paired", action="store_true")
    args = parser.parse_args()
    save(args.output, (paired if args.paired else replay)(args.folder))
