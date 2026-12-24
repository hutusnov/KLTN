"""Verify Train Ticket placement from measured Pod IDs and Cilium snapshots."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from scripts.audit_ticket_slice import audit, check, read, save
from scripts.run_ticket_slice import WORKER, PLACEMENT
from scripts.ticket_archive_index import unpack

HASHES = {
    "config-same": "f519ff10ad05436238cb40b953233fa855cb2725bf0805f0e3317c8d778ca826",
    "config-cross": "28f2cbaa1201dc29017d1e3f02c7cbc532e185fd817a076bc6ead76787c03048",
}


def route(ev, case, stage, *, nodes=(WORKER, WORKER + "2"),
          src="ts-config-service", dst="ts-config-mongo", port=27017, expected_outcome=None):
    check(case in PLACEMENT, case)
    check(len(nodes) == 2 and nodes[0] != nodes[1], "Distinct worker names")
    source, = ev["originalInventory"][src]
    destination, = ev["originalInventory"][dst]
    probe, = ev["sourceInventory"][src]
    mapping, = [m for m in ev["sourceMapping"] if m["originalUID"] == source["uid"]]
    check(mapping["probeName"] == probe["name"] and source["node"] == probe["node"] == nodes[0]
          and destination["node"] == nodes[int(case == "config-cross")], "Placement")
    uids = [pod["uid"] for pod in (source, probe, destination)]
    check(all(isinstance(uid, str) and uid.strip() for uid in uids) and len(set(uids)) == 3,
          "Missing or reused Pod UID")
    check(ev["barrierBefore"] == ev["barrierAfter"], "Cilium changed")
    identities = []
    for pod in (source, probe, destination):
        ep, = [item for node in ev["barrierBefore"] if node["node"] == pod["node"]
               for item in node["endpoints"] if item["podUID"] == pod["uid"]]
        identity = ep.get("identity")
        check(type(identity) is int and identity > 0, "Invalid Cilium identity")
        identities.append(identity)
    check(identities[0] == identities[1], "Probe identity")
    sample, = [s for s in ev["samples"] if s["source"] == src and s["destination"] == dst]
    expected = "policy-denied" if stage in ("reference", "selected") else "connected"
    if expected_outcome is not None:
        check(expected_outcome in ("connected", "policy-denied"), "Outcome")
        expected = expected_outcome
    check(sample["sourcePod"] == probe["uid"] and sample["destinationPod"] == destination["uid"]
          and sample["port"] == port and sample["protocol"] == "TCP"
          and sample["outcome"] == expected, "Unexpected target sample")
    return dict(source=source["uid"], probe=probe["uid"], destination=destination["uid"],
                sourceNode=source["node"], destinationNode=destination["node"],
                sourceIdentity=identities[0], outcome=expected)


def verify(archives):
    rows = {}
    for case, digest in HASHES.items():
        archive = archives / f"NetPolGuard-ticket-{case}-50839649574-1.zip"
        with TemporaryDirectory() as tmp:
            unpack(archive, Path(tmp), digest)
            root = Path(tmp) / "trial"
            row = audit(root, case)
            routes = {stage: route(read(root / stage / "synthetic/evidence.json"), case, stage)
                      for stage in row["stages"]}
            for key in ("source", "destination", "probe"):
                check(len({r[key] for r in routes.values()}) == (5 if key == "probe" else 1), key)
            rows[case] = dict(**row, archive=archive.name, sha256=digest, routes=routes)
    for key in ("commit", "config", "first", "selected", "comparison"):
        check(rows["config-cross"][key] == rows["config-same"][key], key)
    return rows


if __name__ == "__main__":
    archives, output = map(Path, sys.argv[1:])
    check(not output.exists(), "Fresh output required")
    save(output, verify(archives))
