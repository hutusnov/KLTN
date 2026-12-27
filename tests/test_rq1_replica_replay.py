from copy import deepcopy
from pathlib import Path
import unittest

from netpolguard.documents import load_document
from scripts.rq1_replica_replay import read, variants

ROOT = Path(__file__).resolve().parents[1]


class ReplicaReplayTests(unittest.TestCase):
    def test_variant_does_not_modify_evidence(self):
        tam = load_document(ROOT / "examples/tam/minimal.yaml")
        oam = read(ROOT / "examples/oam/match.json")
        oam["config"]["attempts"] = 1
        oam["attempts"] = [a for a in oam["attempts"] if a["number"] == 1]
        probe = deepcopy(oam["plan"][0])
        trial = deepcopy(next(a for a in oam["attempts"] if a["probeId"] == probe["id"]))
        trial["probeId"] = probe["id"] = "replica"
        probe["destination"].update(uid="second", ip="10.0.2.130")
        oam["plan"].append(probe)
        oam["attempts"].append(trial)
        original = deepcopy(oam)
        result = list(variants(tam, oam))
        self.assertEqual(oam, original)
        self.assertEqual(len(result), 1)
        self.assertEqual([result[0][k]["code"] for k in ("oneMismatch", "oneUncertain", "both")], [1, 3, 1])

    def test_saved_results(self):
        study = read(ROOT / "docs/experiments/rq1-replicas.json")
        self.assertIs(study["runtimeExecuted"], False)
        for app, n in (("teastore", 19), ("online-boutique", 24)):
            data = study["applications"][app]
            rows = data["simulations"]
            self.assertEqual(len(rows), n)
            self.assertEqual(len({r["relation"] for r in rows}), n)
            for row in rows:
                self.assertGreater(row["pairs"], 1)
                self.assertNotEqual(row["first"], row["second"])
                label = "under-permission" if row["expected"] == "allow" else "over-permission"
                for mode in ("oneMismatch", "both", "oneUncertain"):
                    uncertain = mode == "oneUncertain"
                    self.assertEqual(row[mode], dict(code=3 if uncertain else 1,
                        classification="inconclusive" if uncertain else label,
                        complete=data["totalRelations"] - int(mode != "oneMismatch")))
