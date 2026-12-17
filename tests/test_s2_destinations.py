from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts.prepare_s2 import prepare, FULL, S2, ROOT, read
from scripts.run_s2_block import Block


class DestinationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = prepare("extended-small")

    def test_complement_and_balance(self):
        previous = read(ROOT.parent / "docs/experiments/s2-coverage.json")
        for plan, full, selected in [(self.plan, 3984, 225),
                                     (prepare("extended-medium"), 22704, 1275)]:
            rows = plan["schedule"]
            self.assertEqual([r["index"] for r in rows], list(range(48)))
            self.assertEqual(len({r["key"] for r in rows}), 48)
            counts = Counter()
            measured = set()
            for row in rows:
                app, target, mode = row["key"].split("/")
                counts[app, mode, row["order"][0]] += 1
                case = plan["cases"][row["key"]]
                self.assertEqual(case["resource"].split("/")[-1], target)
                measured.update(a + "/" + k for a, ids in case["selected"].items() for k in ids)
            universe = {a + "/" + r["id"] for a, data in plan["inputs"].items()
                        for r in data["tam"]["relations"]}
            self.assertEqual(measured, universe - previous["relations"].keys())
            self.assertEqual(len(measured), 44)
            for app, mode, _ in counts:
                self.assertEqual(counts[app, mode, FULL], counts[app, mode, S2])
            for strategy, expected in [(FULL, full), (S2, selected)]:
                self.assertEqual(sum(c["plannedAttempts"][strategy]
                                     for c in plan["cases"].values()), expected)

    def test_last_slot_restores_on_failure(self):
        with TemporaryDirectory() as tmp:
            block = Block(self.plan, Path(tmp), "kind-test", Path(__file__))
            with patch.object(block, "kube") as kube, patch.object(block, "baseline") as baseline, \
                 patch.object(block, "run_strategy", side_effect=RuntimeError("interrupted")):
                for invalid in [(2, 0, 1), (1, 47, 2)]:
                    with self.assertRaises(ValueError):
                        block.execute(*invalid)
                kube.assert_not_called()
                with self.assertRaisesRegex(RuntimeError, "interrupted"):
                    block.trial(self.plan["schedule"][-1])
                self.assertEqual(kube.call_count, 2)
                self.assertIn(kube.call_args.kwargs["body"], self.plan["before"])
                baseline.assert_called_once_with(Path(tmp) / "case47/restored")
                self.assertFalse((Path(tmp) / "case47/verified.json").exists())
