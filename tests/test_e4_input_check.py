import csv
import unittest
from collections import Counter

from scripts.e4_input_check import ROOT, inspect_target, read, rows


class InputChecks(unittest.TestCase):
    def test_frozen_inputs(self):
        with (ROOT.parent / "research-design/e4-inputs.csv").open(encoding="utf8") as f:
            saved = list(csv.DictReader(f))
        self.assertEqual(saved, [{k: str(v) for k, v in r.items()} for r in rows()])
        self.assertEqual(len({r["case"] for r in saved}), 30)
        self.assertEqual(Counter(r["case"].split("/")[0] for r in saved),
                         {"teastore": 10, "online-boutique": 10, "train-ticket": 10})

    def test_wrong_target_namespace_or_selector(self):
        folder = ROOT / "extended-candidates-v2/teastore"
        tam = read(folder / "tam.json")
        doc = next(p for p in read(folder / "baseline.json")["items"]
                   if p["metadata"]["name"] == "app-teastore-db")
        inspect_target(tam, doc, "r005", "teastore-db")
        with self.assertRaisesRegex(ValueError, "Wrong target"):
            inspect_target(tam, doc, "r005", "other")
        ns = doc["metadata"]["namespace"]
        doc["metadata"]["namespace"] = "other"
        with self.assertRaisesRegex(ValueError, "Namespace"):
            inspect_target(tam, doc, "r005", "teastore-db")
        doc["metadata"]["namespace"] = ns
        doc["spec"]["podSelector"] = {"matchLabels": {"app": "other"}}
        with self.assertRaisesRegex(ValueError, "Selector"):
            inspect_target(tam, doc, "r005", "teastore-db")
