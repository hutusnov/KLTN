import unittest
from copy import deepcopy
from pathlib import Path

from netpolguard.documents import load_document
from scripts.rq1_sensitivity import experiment, read

ROOT = Path(__file__).resolve().parents[1]


class SensitivityTest(unittest.TestCase):
    def test_counterfactuals_preserve_original(self):
        oam = read(ROOT / "examples/oam/match.json")
        original = deepcopy(oam)
        result = experiment(load_document(ROOT / "examples/tam/minimal.yaml"), oam)
        self.assertEqual(oam, original)
        self.assertEqual(result["outcomes"], {
            "qualifiedTimeout": "under-permission", "listenerFailed": "inconclusive",
            "networkControlFailed": "inconclusive", "connectionRefused": "inconclusive"})

    def test_saved_scope(self):
        study = read(ROOT / "docs/experiments/rq1-sensitivity.json")
        self.assertFalse(study["runtimeExecuted"])
        rows = study["inputs"]
        self.assertEqual(len(rows), 36)
        self.assertEqual(len({r["runId"] for r in rows}), 36)
        self.assertEqual(len({(r["app"], r["relation"]) for r in rows}), 2)
        for variant in study["simulations"]:
            expected = "under-permission" if variant["variant"] == "qualifiedTimeout" else "inconclusive"
            self.assertEqual(variant["counts"], {expected: 36})
            self.assertTrue(all(r["outcomes"][variant["variant"]] == expected for r in rows))
