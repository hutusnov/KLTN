import unittest
from scripts.audit_rq1_reference import compare_static


class ReferenceTests(unittest.TestCase):
    def test_runtime_cannot_override_prediction(self):
        row = dict(case="a", static={}, fullMatrix={"r": "over-permission"}, agrees=True)
        with self.assertRaises(ValueError):
            compare_static({"a": row["fullMatrix"]}, [row])
        compare_static({"a": {}}, [row])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            compare_static({"a": {}, "b": {}}, [dict(case="a", static={})] * 2)

    def test_manual_scope(self):
        from scripts.audit_rq1_reference import confirm, ROOT, load
        previous = load(ROOT.parent / "rq1-reference-audit.json")
        record = load(ROOT.parents[2] / "research-design/rq1-r008.json")
        self.assertTrue(confirm(previous, record)["evaluationEligible"])
        for key in ("scope", "inputSha256", "relation", "label", "referenceCommit"):
            with self.assertRaises(ValueError):
                confirm(previous, dict(record, **{key: "other"}))
        with self.assertRaises(ValueError):
            confirm(dict(previous, formFlags={"teastore": ["check-baseline"]}), record)
