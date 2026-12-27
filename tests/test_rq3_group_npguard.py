import unittest

from scripts.rq3_group_npguard import DOCS, read, replace, split


class GroupComparison(unittest.TestCase):
    def test_scope(self):
        row = dict(source="a", destination="a", id="self")
        self.assertEqual(split(dict(relations=[row, dict(row, destination="b", id="peer")])),
                         dict(comparable=1, excludedSelf=["self"]))
        with self.assertRaises(ValueError):
            split(dict(relations=[row, row]))

    def test_replacement(self):
        policy = dict(kind="NetworkPolicy", metadata=dict(name="api"), spec={})
        proposal = dict(before=policy, after=dict(policy, spec={"ingress": []}))
        self.assertEqual(replace([policy], proposal), [proposal["after"]])
        for items in ([], [policy, policy]):
            with self.assertRaises(ValueError):
                replace(items, proposal)
        with self.assertRaises(ValueError):
            replace([policy], dict(proposal, after=dict(policy, metadata=dict(name="other"))))

    def test_published_comparison(self):
        grouped = read(DOCS / "rq3-group-scope.json")["cases"]
        report = read(DOCS / "rq3-group-npguard.json")
        self.assertFalse(report["runtimeExecuted"])
        self.assertIsNone(report["kubernetesAcceptance"])
        self.assertEqual(set(report["cases"]), {"tea", "catalog"})
        for key, case in report["cases"].items():
            configs = case["configurations"]
            self.assertEqual(set(configs), {"baseline", "fault", "model", "rule"})
            for config in configs.values():
                for scope in ("tam", "extra"):
                    row = config["scopes"][scope]
                    excluded = case["coverage"][scope]["excludedSelf"]
                    self.assertEqual(row["npguard"], {key + "/" + k: v for k, v in
                                     row["local"].items() if k not in excluded})
            for method in ("model", "rule"):
                expected = grouped[key]["results"][method]
                self.assertEqual(sorted(configs["fault"]["scopes"]["tam"]["local"]), sorted(expected["resolved"]))
                actual = configs[method]["scopes"]
                self.assertEqual(actual["tam"]["local"], {})
                self.assertEqual(sorted(actual["extra"]["local"]), sorted(expected["stillBlockedOutside"]))
