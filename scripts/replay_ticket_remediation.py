"""Replay Train Ticket remediation evidence without any cluster or network access."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.rq3_ticket_scope import CASES, DOCS, KIND, SHA, audit, check, read, save, unpack
from scripts.ticket_wide_replay import HASHES, inputs, replay
from scripts.run_ticket_rule import prepare_patch
from scripts.replay_price_extension import SOURCE, review_scope


def verify(archives):
    with TemporaryDirectory() as temp:
        root = Path(temp)
        unpack(archives / KIND, root, SHA)
        historical = [audit(root / case / "trial", case) for case in CASES]
        check(historical == read(DOCS / "ticket-rule-runtime.json")["cases"], "Runtime evidence changed")
        folders = []
        for order, sha in HASHES.items():
            name = f"ticket-price-wide-{order}-50645625007-1"
            unpack(archives / f"NetPolGuard-TrainTicket-verified-{name}.zip", root / name, sha)
            folders.append(root / name / "trial")
        check(replay(root, archives) == read(DOCS / "ticket-wide.json"), "Changed price observations")
        proposals = [prepare_patch(inputs("price-wide"), folder, "price-wide") for folder in folders]
        pin = read(DOCS / "rq3-price-extension.json")
        check([p["oamSha256"] for p in proposals] == [r["oam"] for r in pin["trials"]],
              "Different full observations")
        scope = review_scope(inputs("price-wide")["tam"], read(SOURCE / "tam.json"), proposals[0]["after"])
        check(not scope["additionalReviewRequired"], "Missing destination coverage")
        return dict(runtimeExecuted=False, modelExecuted=False, historicalCases=historical,
                    priceWide=dict(runtimePatchVerified=False, fullObservations=len(proposals),
                                   patch=proposals[0]["after"], scope=scope,
                                   staticAnalyzerExecuted=False, measuredRelations=pin["measured"]))


if __name__ == "__main__":
    archives, dest = map(Path, sys.argv[1:])
    check(not dest.exists(), "Choose a new result file")
    save(dest, verify(archives))
