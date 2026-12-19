import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from netpolguard.documents import load_document
from scripts.rq3_contract_scope import assess, coverage


class ContractScopeTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "examples/runtime"
        self.base = load_document(root / "baseline.yaml")
        self.tam = load_document(root / "tam.yaml")
        self.pod = dict(namespace=self.base["metadata"]["namespace"],
                        labels=self.base["spec"]["podSelector"]["matchLabels"])

    def test_fixed_selector(self):
        current = deepcopy(self.base)
        current["spec"]["podSelector"]["matchLabels"] = {"app": "absent"}
        with patch("netpolguard.remediation.core.context", return_value=({}, current, {})):
            result = assess(self.tam, {}, current, "frontend-to-api", self.base, [self.pod])
        self.assertEqual(result["outcome"], "fixed-selector-misses-target")

    def test_missing_inventory_is_not_a_selector_mismatch(self):
        for pods in ([], [dict(self.pod, namespace="elsewhere")]):
            with self.assertRaises(ValueError):
                coverage(self.base, pods)
