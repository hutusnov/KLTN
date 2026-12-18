import csv
import json
import unittest

from scripts.ticket_coverage import audit, coverage

from scripts.compare_npguard_ticket import ROOT, load, review_tam


class TicketCoverageTests(unittest.TestCase):
    def test_archived_counts(self):
        report = audit()
        for name, total, zero, one in (("static", 216, 75, 105), ("review", 225, 70, 109)):
            result = report[name]
            self.assertEqual(result["distinct"], total)
            self.assertFalse(result["repeated"] or result["untouched"])
            self.assertEqual(result["directions"]["over-permission"], 68)
            self.assertEqual(result["affectedPerCase"][0], zero)
            self.assertEqual(result["affectedPerCase"][1], one)

    def test_repetition_and_direction(self):
        tam = {"relations": [dict(id="a", expected="deny"), dict(id="b", expected="allow")]}
        row = dict(drift='{"train-ticket/a":"over-permission"}')
        result = coverage(tam, [row, row])
        self.assertEqual(result["repeated"], {"train-ticket/a": 2})
        self.assertEqual(result["untouched"], ["train-ticket/b"])
        with self.assertRaises(ValueError):
            coverage(tam, [dict(drift='{"train-ticket/a":"under-permission"}')])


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
