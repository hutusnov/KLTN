"""Review a frozen narrow Train Ticket candidate against two wider intent sets."""
from pathlib import Path
import sys

from netpolguard.remediation.core import digest, validate_proposal
from netpolguard.remediation.screen import review_scope
from scripts.rq3_ticket_scope import DOCS, SOURCE, read, check, save
from scripts.run_ticket_slice import inputs


def replay(proposal):
    measured = inputs("price-peer")["tam"]
    _, candidate = validate_proposal(proposal, measured)
    reference = read(DOCS / "rq3-ticket-scope.json")["cases"]["price-peer"]
    check(digest(candidate) == reference["patch"], "Wrong frozen candidate")
    results = {}
    for tam in (inputs("price-wide")["tam"], read(SOURCE / "tam.json")):
        review = review_scope(measured, tam, candidate)
        results[str(len(tam["relations"]))] = review
    return dict(case="price-peer", candidateSha256=digest(candidate), runtimeExecuted=False,
                measuredRelations=len(measured["relations"]), reviews=results)


if __name__ == "__main__":
    save(Path(sys.argv[2]), replay(read(Path(sys.argv[1]))))
