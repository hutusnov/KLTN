"""Offline reproduction of five distinct Train Ticket series. No cross-series scoring."""
import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts import ticket_archive_index, ticket_pod_inventory, ticket_scale_times
from scripts import replay_ticket_confirmation, replay_ticket_isolation, replay_ticket_placement
from scripts.ticket_archive_index import DOCS, unpack, read, check
from scripts.prepare_s2 import save

SHA = "37ec3bf9443ed5d4219617e553ae93b12639d91fe07059af0e955fcf190005ce"
BUNDLE = "NetPolGuard-TrainTicket-34pairs-43354940.zip"
INNER = "cf4134afa2a2fe02df7d432569fc9be78833701a9c31a3aa11907f1343953cf0"


def table(name, rows):
    with (DOCS / name).open(encoding="utf8") as f:
        expected = list(csv.DictReader(f))
    actual = [{k: "|".join(v) if isinstance(v, list) else str(v) for k, v in r.items()} for r in rows]
    check(actual == expected, name)


def run(archive):
    with TemporaryDirectory() as folder:
        root = Path(folder)
        unpack(archive, root, SHA)
        unpack(root / BUNDLE, root / "initial", INNER)
        checked = {}
        for name, fn in (("ticket-confirmation-orders", replay_ticket_confirmation.paired),
                         ("ticket-isolation", replay_ticket_isolation.replay),
                         ("ticket-placement", replay_ticket_placement.verify),
                         ("ticket-scale-times", ticket_scale_times.analyze)):
            checked[name] = fn(root)
            check(checked[name] == read(DOCS / (name + ".json")), name)
        table("ticket-pod-inventory.csv", ticket_pod_inventory.inventory(root / "initial"))
        replay = root / "replay"
        replay.mkdir()
        rows = ticket_archive_index.verify(root / "initial", replay)
        table("ticket-archive-index.csv", rows)
        confirmations = checked["ticket-confirmation-orders"]
        counts = dict(slicesAndGroups=len({p for r in rows for p in r["fullPairs"]}),
                      confirmation=sum(len(confirmations[k]["cases"]) for k in ("selectedFirst", "referenceFirst")),
                      isolation=len(checked["ticket-isolation"]), placement=len(checked["ticket-placement"]),
                      scale=len(checked["ticket-scale-times"]))
        check(sum(counts.values()) == 47, "Missing pairs")
        return dict(archiveSha256=SHA, runtimeExecuted=False, matchedPublishedResults=True,
                    pairsBySeries=counts,
                    originalCoverage={key: sum(bool(r[key]) for r in rows)
                                      for key in ("fullPairs", "selectedPairs", "driftPairs")})


if __name__ == "__main__":
    archive, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, run(archive))
