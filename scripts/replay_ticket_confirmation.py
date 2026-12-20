"""Verify the three raw ZIP files from the automatic confirmation experiment."""
import hashlib
from pathlib import Path
import sys
import tempfile
import zipfile

from scripts.ticket_confirmation import audit, read, save, check, CONFIG

HASHES = {
    "equivalent-peer": "3223b49c3d6608115f0453e99646029aa98b366dc571f72ccdd2998402ebd545",
    "price-equivalent": "ce85526024b4e68a5f17d99ac6e28c633cb29d80dd036c0bd75d6ebb79c95c9d",
    "price-wide": "a925bab5fae0d0fb85d57a2f21d5767dedd9280274ffbd84c11819e87677d09d",
}


def replay(folder):
    rows = {}
    for case, expected in HASHES.items():
        path = folder / f"ticket-{case}-50651637186-1.zip"
        check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, case)
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
            z.extractall(tmp)
            root = Path(tmp) / "trial"
            row = audit(root, case)
            check(row == read(root / "verified.json") and
                  row["run"]["commit"] == "0dcdaba21168995ef14485f86841fffa14b5aa69", "Replay mismatch")
            for phase in ("selected", "full") if row["decision"]["confirmed"] else ("selected",):
                ev = read(root / "confirmation" / phase / "evidence.json")
                check(ev["effectiveConfig"] == CONFIG and ev["inventoryStable"], case)
            check(read(root / "reference/synthetic.time.json")["exit"] == row["decision"]["exitCode"],
                  "Different final codes")
            row["gateAttempts"] = row["attempts"]["selected"] + row["attempts"].get("full", 0)
            row["reductionPct"] = 100 * (1 - row["gateSeconds"] / row["referenceSeconds"])
            rows[case] = row
    return dict(run=50651637186, sha256=HASHES, cases=rows)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(Path(sys.argv[1])))
