import unittest

from scripts.replay_rq1_ec2 import ROOT, destination_scope, metrics, read, role_metrics, score


class ReplayTests(unittest.TestCase):
    def test_role_denominators_and_undefined_recall(self):
        data = {("a", "c", "a", "r"): {1: ("match", "over-permission"),
                                       2: ("match", "match")},
                ("b", "c", "a", "r"): {1: ("match", "match")},
                ("b", "c", "b", "r"): {1: ("under-permission", "match")}}
        result = role_metrics(data)
        self.assertEqual(result["changed"]["falsePositiveRate"], 0.5)
        self.assertEqual(result["changed"]["fn"], 1)
        self.assertEqual(result["other"]["tn"], 1)
        self.assertIsNone(result["other"]["recall"])


    def test_baseline_destination_uses_namespace_and_label_subset(self):
        spec = {"mutation": {"resource": "NetworkPolicy/a/access"}}
        selector = {"matchLabels": {"app": "api"}}
        policy = dict(kind="NetworkPolicy", metadata=dict(name="access", namespace="a"),
                      spec=dict(podSelector=selector))
        tam = dict(workloads=[dict(id=k, namespace=ns, matchLabels=dict(app=app, version="1"))
                             for k, ns, app in (("d", "a", "api"), ("e", "b", "api"), ("f", "a", "db"))],
                   relations=[dict(id=k, destination=k) for k in "def"])
        self.assertEqual(destination_scope(spec, dict(items=[policy]), tam), {"d"})
        selector["matchExpressions"] = []
        with self.assertRaises(ValueError):
            destination_scope(spec, dict(items=[policy]), tam)

    def test_destination_subtotals(self):
        split = read(ROOT.parent / "rq1-destination.json")["byDestination"]
        overall = read(ROOT.parent / "rq1-replay.json")["overall"]
        for key in ("tp", "fp", "tn", "fn", "wrongDirection", "under", "over"):
            self.assertEqual(sum(row[key] for row in split.values()), overall[key])
        self.assertEqual(split["sameDestination"]["tn"], 200)
        self.assertIsNone(split["otherApplication"]["recall"])

    def test_direction_and_binary_classification(self):
        expected = dict(a="match", b="over-permission", c="under-permission", d="match")
        actual = dict(a="over-permission", b="match", c="over-permission", d="match")
        result = metrics(score(expected, actual))
        for key in ("precision", "recall", "f1", "falsePositiveRate"):
            self.assertEqual(result[key], 0.5)
        self.assertEqual(result["wrongDirection"], 1)
        with self.assertRaises(ValueError):
            score(expected, dict(actual, a="inconclusive"))
        with self.assertRaises(ValueError):
            score(expected, {})

    def test_controls_and_denominators(self):
        data = read(ROOT.parent / "rq1-replay.json")
        self.assertEqual(data["labels"], "preliminary")
        self.assertEqual(data["fullMatrixOams"], 360)
        groups = data["byMutation"]
        self.assertEqual(len(groups), 9)
        for row in groups.values():
            self.assertEqual(row["pairs"], 20)
            self.assertEqual(sum(row[k] for k in ("tp", "fp", "tn", "fn")), 960)
        for key in ("tp", "tn", "fp", "fn", "over", "under", "wrongDirection"):
            self.assertEqual(sum(r[key] for r in groups.values()), data["overall"][key])
        control = groups["equivalent-peer"]
        self.assertEqual(control["falsePositiveRate"], 0)
        for key in ("precision", "recall", "f1"):
            self.assertIsNone(control[key])

    def test_repeats_must_be_complete_and_expose_disagreement(self):
        from scripts.replay_rq1_ec2 import stability
        slots = {(p, str(i)): ("match", "match") for p in ("small", "medium") for i in range(1, 6)}
        records = {("a", "case", "a", "r1"): slots}
        slots["medium", "5"] = ("match", "under-permission")
        group = stability(records)["byApplicationRole"]["changed"]
        self.assertEqual((group["units"], group["unstable"], group["alwaysCorrect"]), (1, 1, 0))
        slots["medium", "5"] = ("under-permission", "under-permission")
        with self.assertRaisesRegex(ValueError, "Reference changed"):
            stability(records)
        del slots["medium", "5"]
        with self.assertRaisesRegex(ValueError, "Missing scale"):
            stability(records)

    def test_rq1_demo_has_two_controls_and_a_single_round(self):
        from scripts.demo_rq1 import rows
        subset = rows()
        self.assertEqual({(r["profile"], r["round"]) for r in subset}, {("small", "1")})
        self.assertEqual(len(subset), 18)
        self.assertEqual(sum(int(r["full_tp"]) == 0 for r in subset), 2)
        for key, total in {"tp": 16, "fp": 0, "tn": 848, "fn": 0, "wrongDirection": 0}.items():
            self.assertEqual(sum(int(r["full_" + key]) for r in subset), total)

class CaseAuditTests(unittest.TestCase):
    def test_alert_does_not_prove_exact_match(self):
        from scripts.replay_rq1_ec2 import case_audit
        a, b = ("small", "1"), ("medium", "1")
        result = case_audit({
            ("a", "fault", "a", "r1"): {a: ("under-permission", "over-permission"),
                                         b: ("under-permission", "match")},
            ("a", "fault", "b", "r1"): {a: ("match", "match"), b: ("match", "over-permission")},
            ("a", "control", "b", "r1"): {a: ("match", "over-permission"), b: ("match", "match")},
        })
        self.assertEqual(result["byTrial"]["tp"], 2)
        self.assertEqual(result["byTrial"]["falsePositiveRate"], 0.5)
        self.assertEqual(result["byTrial"]["exact"], 1)
        self.assertEqual(result["cases"]["a/fault"]["exact"], 0)

    def test_missing_relation(self):
        from scripts.replay_rq1_ec2 import case_audit
        pair = ("match", "match")
        with self.assertRaisesRegex(ValueError, "missing relation"):
            case_audit({("a", "c", "a", "r1"): {1: pair, 2: pair},
                        ("a", "c", "a", "r2"): {1: pair}})
