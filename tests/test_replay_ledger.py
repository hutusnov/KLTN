"""Reject altered Ledger fixtures and provenance before processing runtime data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.run_ledger import CASES, CONFIG, prepare, save
from scripts.replay_ledger import replay


class LedgerReplayTest(unittest.TestCase):
    def test_reject_altered_fixture(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "trial"
            prepare(CASES[0], root)
            (root / "after.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "after"):
                replay(root, CASES[0], "abc")

    def test_reject_wrong_commit_and_case(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "trial"
            prepare(CASES[1], root)
            save(root / "run.json", dict(commit="abc", case=CASES[1], config=CONFIG))
            with self.assertRaisesRegex(ValueError, "Run mismatch"):
                replay(root, CASES[1], "xyz")
            with self.assertRaises(ValueError):
                replay(root, CASES[0], "abc")

class PolicySelectionTest(unittest.TestCase):
    def test_opaque_names_labels_ports_and_order(self):
        from scripts.ledger_holdout import generate
        from scripts.replay_ledger import changed_policy
        from scripts.s2_rename import alias, projection, rename_tam, shift_inputs
        from netpolguard.probe_planner.relation_pilot import plan_relations
        for case, data in generate():
            rid, = [k for k, v in data["static_labels"].items() if v != "match"]
            before, after = [data[k]["items"] for k in ("before", "after")]
            original = changed_policy(data["tam"], rid, before, after)
            tam, left, right = shift_inputs(rename_tam(data["tam"]), projection(before, True), projection(after, True))
            policy = changed_policy(tam, alias("edge", rid), left, right)
            self.assertEqual(policy["metadata"]["name"], alias("obj", original["metadata"]["name"]))
            plan = plan_relations(tam, left, right, tam)
            self.assertIsNone(plan["fallbackReason"])
            self.assertEqual(sorted(alias("edge", k) for k in data["plan"]["selected"]), sorted(plan["selected"]))
            self.assertIn(alias("edge", rid), plan["selected"])

    def test_ambiguous_missing_and_wrong_destination(self):
        from scripts.ledger_holdout import generate
        from scripts.replay_ledger import changed_policy
        from copy import deepcopy
        _, data = next(generate())
        before, after = [data[k]["items"] for k in ("before", "after")]
        rid, = [k for k, v in data["static_labels"].items() if v != "match"]
        second = deepcopy(after)
        second[-1]["spec"]["ingress"] = []
        for docs in (before, second, after[:-1], after + [after[-1]]):
            with self.assertRaises(ValueError):
                changed_policy(data["tam"], rid, before, docs)
        with self.assertRaisesRegex(ValueError, "destination"):
            changed_policy(data["tam"], "publisher-vault-8112", before, after)
