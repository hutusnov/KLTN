import unittest
from scripts.rq3_runtime_predictions import predictions


class PredictionCoverage(unittest.TestCase):
    def test_self_is_not_external_match(self):
        tam = {
            "relations": [
                dict(id="a", source="x", destination="x"),
                dict(id="b", source="x", destination="y"),
            ]
        }
        case = {"coverage": {"tam": dict(comparable=1, excludedSelf=["a"])}}
        config = {"scopes": {"tam": dict(local={"a": "under-permission"}, npguard={})}}
        rows = list(predictions("tea", "tam", tam, case, config))
        self.assertEqual(rows[0][1:], ("under-permission", "excluded"))
        self.assertEqual(rows[1][1:], ("match", "match"))
        for invalid in ("tea/a", "catalog/b", "tea/c"):
            config["scopes"]["tam"]["npguard"] = {invalid: "under-permission"}
            with self.assertRaises(ValueError):
                list(predictions("tea", "tam", tam, case, config))
