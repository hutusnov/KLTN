"""Recompute both isolated checks using the two GitHub Actions archives."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import sys

from scripts.audit_ticket_rule import audit, read, check, save
from scripts.pr_gate import replay_suite
from scripts.source_parity import replay

RUN = 51554546970
COMMIT = "ac87241053828d25389018218bb8c85bed5b24ab"
HASHES = {
    "source-parity": "0b54b0c71223ee4cda6461b5b97ba9592595eae95cee1319e0e931718ee4dc92",
    "rule-price-wide": "31b3712d2b841b2142c2bcbc03340ccc5a9786eeaed269eb92f2c2a22fafb9f7",
}


def verify(folder, tmp):
    for name, digest in HASHES.items():
        path = folder / f"NetPolGuard-{name}-{RUN}-1.zip"
        check(sha256(path.read_bytes()).hexdigest() == digest, name)
        with ZipFile(path) as z:
            z.extractall(tmp / name)
    src = tmp / "source-parity"
    check((src / "commit.txt").read_text().strip() == COMMIT and replay_suite(src), "Source suite")
    root = src / "evidence/runtime"
    rows = replay(root)
    check(rows == read(root / "source-parity.json") and read(root / "verification.json")["passed"], "Replay")
    stages = {}
    for stage, pairs in rows.items():
        e = read(root / stage / "evidence.json")
        check(len(pairs) == 6 and all(p["status"] == "agree" for p in pairs), stage)
        stages[stage] = dict(pairs=len(pairs), attempts=len(e["samples"]),
                            direct=sum(p["directCount"] for p in pairs),
                            connected=sum(p["probe"] == ["connected"] for p in pairs),
                            timeout=sum(p["probe"] == ["timeout"] for p in pairs),
                            config=e["effectiveConfig"])
    price = tmp / "rule-price-wide"
    result = audit(price / "trial", "price-wide")
    check(result["commit"] == COMMIT and read(price / "audit.json") == dict(modelExecuted=False, cases=[result]), "Price replay")
    prior = read(Path(__file__).resolve().parents[1] / "docs/experiments/rq3-price-extension.json")
    check({t["patch"] for t in prior["trials"]} == {result["patchSha256"]}, "Different patch")
    return dict(run=RUN, commit=COMMIT, sha256=HASHES, source=stages, price=result, modelExecuted=False)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        save(Path(sys.argv[2]), verify(Path(sys.argv[1]), Path(temp)))
