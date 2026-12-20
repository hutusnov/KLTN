import unittest
from scripts.audit_multinode import replica_outcomes


class SpreadTests(unittest.TestCase):
    def test_asymmetric_outcome_and_missing_pair(self):
        tam = dict(relations=[dict(id="r", expected="allow")])
        e = dict(originalInventory=dict(api=[dict(node=n, uid=n) for n in "ab"]))
        o = dict(plan=[dict(id=n, destination=dict(uid=n), relationId="r") for n in "ab"],
                 attempts=[dict(probeId="a", outcome="connected"), dict(probeId="b", outcome="timeout")])
        self.assertEqual(replica_outcomes(tam, e, o), {"a": {}, "b": {"r": "under-permission"}})
        o["plan"].pop()
        with self.assertRaises(ValueError):
            replica_outcomes(tam, e, o)
        e["originalInventory"]["api"][1]["node"] = "a"
        with self.assertRaisesRegex(ValueError, "distinct"):
            replica_outcomes(tam, e, o)

    def test_mutation_must_not_affect_stable_replica(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.prepare_multinode_fixture import prepare, validate_fixture
        with TemporaryDirectory() as folder:
            dest = Path(folder) / "plans"
            config = prepare(dest, "a", "b", one_api=True)["one-api"]
            fixture = dest / "one-api"
            policy = fixture / "blocked.yaml"
            policy.write_text(policy.read_text().replace("replica: a", "replica: b"))
            with self.assertRaisesRegex(ValueError, "Changed policy semantics"):
                validate_fixture(fixture, config["expectedNodes"], config["namespace"])

    def test_pod_only_label_expands_empty_plan(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.prepare_multinode_fixture import prepare, REPLICA_LABEL, documents
        from scripts.audit_multinode import snapshot
        from scripts.audit_s2_pair import plan_relations

        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "plans"
            prepare(dest, "a", "b", one_api=True)
            fixture = dest / "one-api"
            tam, = documents(fixture, "tam.yaml")
            inventory = {w["id"]: [dict(namespace=w["namespace"], labels=w["matchLabels"])]
                         for w in tam["workloads"]}
            for state in ("blocked", "open"):
                before = snapshot(fixture, "baseline")["items"]
                after = snapshot(fixture, state)["items"]
                self.assertEqual(plan_relations(tam, before, after, tam)["selected"], [])
                inventory["api"] = [dict(namespace="npg-remediation-one-api",
                                         labels={"app": "api", REPLICA_LABEL: role}) for role in "ab"]
                live = plan_relations(tam, before, after, tam, inventory=inventory)
                self.assertIsNone(live["fallbackReason"])
                self.assertEqual(live["selected"], sorted(r["id"] for r in tam["relations"]))

class SourceSpreadTests(unittest.TestCase):
    def test_frontend_on_distinct_workers(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.prepare_multinode_fixture import prepare, validate_fixture
        with TemporaryDirectory() as folder:
            out = Path(folder) / "inputs"
            config = prepare(out, "a", "b", spread_source=True)["spread-source"]
            self.assertEqual(config["expectedNodes"]["frontend"], ["a", "b"])
            self.assertEqual(config["expectedNodes"]["api"], "b")
            validate_fixture(out / "spread-source", config["expectedNodes"], config["namespace"])
            with self.assertRaises(ValueError):
                prepare(out / "other", "a", "b", spread_source=True, one_api=True)

    def test_individual_frontend_outcomes(self):
        from scripts.audit_multinode import source_outcomes
        oam = dict(plan=[dict(id=n, source=dict(node=n), relationId="frontend-to-api") for n in "ab"],
                   attempts=[dict(probeId="a", outcome="connected"), dict(probeId="b", outcome="timeout")])
        self.assertEqual(source_outcomes(oam, ["a", "b"]), {"a": "connected", "b": "timeout"})
        oam["plan"][1]["source"]["node"] = "a"
        with self.assertRaisesRegex(ValueError, "frontend"):
            source_outcomes(oam, ["a", "b"])

    def test_one_source_requires_asymmetric_ingress(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.prepare_multinode_fixture import prepare, validate_fixture
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "inputs"
            config = prepare(root, "a", "b", one_source=True)["one-source"]
            folder = root / "one-source"
            validate_fixture(folder, config["expectedNodes"], config["namespace"])
            (folder / "blocked.yaml").write_bytes((folder / "baseline.yaml").read_bytes())
            with self.assertRaisesRegex(ValueError, "semantics"):
                validate_fixture(folder, config["expectedNodes"], config["namespace"])

    def test_source_mutations_select_all_api_connections(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.prepare_multinode_fixture import prepare, validate_fixture
        from scripts.audit_multinode import snapshot
        from netpolguard.probe_planner import build_plan
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            cfg = prepare(root, "worker-a", "worker-b", one_source=True)["one-source"]
            folder = root / "one-source"
            tam, _ = validate_fixture(folder, cfg["expectedNodes"], cfg["namespace"])
            for name in ("blocked", "open"):
                before, after = [snapshot(folder, k)["items"] for k in ("baseline", name)]
                plan = build_plan(tam, "change-aware", before, after, tam, selection_rule="relation-endpoints-v1")
                self.assertFalse(plan["fallbackReason"])
                self.assertEqual(len(plan["selectedRelations"]), 3)
                self.assertFalse(plan["omittedRelationIds"])
