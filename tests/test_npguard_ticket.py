import csv
import json
import unittest

from scripts.compare_npguard_ticket import ROOT, load, review_tam


class TicketComparisonTests(unittest.TestCase):
    def test_saved_projection_against_both_tams(self):
        folder = ROOT.parent / "docs/experiments"
        _, original, _ = load("train-ticket", 1)
        with (folder / "npguard-ticket.csv").open(encoding="utf8") as stream:
            output = list(csv.DictReader(stream))
        self.assertEqual(len(output), 408)
        for key, tam in (("static", original), ("review", review_tam(original))):
            direction = {"train-ticket/" + r["id"]: "over-permission" if r["expected"] == "deny"
                         else "under-permission" for r in tam["relations"]}
            with (folder / f"train-ticket-{key}.csv").open(encoding="utf8") as stream:
                cases = {r["afterSha256"]: r for r in csv.DictReader(stream)}
            self.assertEqual(len(cases), 204)
            for row in output:
                if row["tam"] != key:
                    continue
                source = cases.pop(row["afterSha256"])
                for field in ("target", "mutation"):
                    self.assertEqual(source[field], row[field])
                prediction = json.loads(row["drift"])
                expected = {k: direction[k] for k in source["modeledDrift"].split()}
                self.assertEqual(row["agrees"], str(prediction == expected))
                self.assertEqual(prediction, {k: direction[k] for k in prediction})
                omitted = set(prediction) - set(source["selected"].split())
                self.assertEqual(set(row["missedByS2"].split()), omitted)
            self.assertFalse(cases)
