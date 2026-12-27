import csv
from unittest import TestCase

from scripts.e4_ticket_overlap import FROZEN, audit, classify


class TicketOverlapTests(TestCase):
    def test_frozen_results(self):
        with FROZEN.with_name("e4-ticket-overlap.csv").open(encoding="utf8") as f:
            self.assertEqual(audit(), list(csv.DictReader(f)))

    def test_partial_effect_and_wrong_destination_excluded(self):
        drift = {"a": "over-permission", "b": "over-permission"}
        case = dict(id="candidate", mutation={"resource": "one"}, preliminaryDrift=drift)
        result = classify(case, "digest", [
            ("partial", "one", "other", {"a"}, {"a": "over-permission"}),
            ("other", "two", "digest", set(drift), drift),
            ("equal", "one", "different", set(drift), drift),
            ("same", "one", "digest", set(drift), {"a": "under-permission"}),
        ])
        self.assertEqual(result["sameTarget"], "partial|equal|same")
        self.assertEqual(result["samePolicy"], "same")
        self.assertEqual(result["sameEffect"], "equal")
