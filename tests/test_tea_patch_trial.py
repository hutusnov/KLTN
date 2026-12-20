import unittest

from scripts.tea_patch_trial import prepare


class TeaPatchTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.seq = prepare()

    def test_distinct_scope(self):
        tam = self.files["tam"]
        extra = self.files["extra"]
        self.assertEqual(len(tam["relations"]), 21)
        self.assertEqual(len(extra["relations"]), 5)
        self.assertEqual(extra["workloads"], tam["workloads"])
        self.assertEqual({r["source"] for r in extra["relations"]},
                         {"teastore-" + n for n in ("db", "registry", "auth", "persistence", "image")})
        for relation in extra["relations"]:
            self.assertEqual(relation["destination"], "teastore-recommender")
            self.assertEqual(relation["expected"], "allow")
            self.assertFalse(any(r["source"] == relation["source"] and
                                 r["destination"] == relation["destination"] for r in tam["relations"]))

    def test_rollback_and_restoration(self):
        self.assertEqual([s["snapshot"] for s in self.seq],
                         ["opened", "before", "before", "after", "after",
                          "patched", "patched", "after", "before", "before"])
        self.assertEqual([len(s["plan"]["selectedRelations"]) for s in self.seq],
                         [21, 21, 5, 21, 5, 21, 5, 21, 21, 5])
        self.assertTrue(all(s["strategy"] == "full-matrix" for s in self.seq))

    def test_recorded_scope_comparison(self):
        from scripts.tea_patch_trial import DOCS, read
        result = read(DOCS / "tea-patch-runtime.json")
        rows = result["stages"]
        self.assertEqual(result["afterSha256"], read(DOCS / "tea-patch-screens.json")["both"]["afterSha256"])
        self.assertEqual(len({r["runId"] for r in rows.values()}), 10)
        self.assertEqual(sum(r["attempts"] for r in rows.values()), 400)
        self.assertEqual(rows["reference"]["drift"], rows["rollback"]["drift"])
        self.assertEqual(set(rows["reference"]["drift"]), {"r008", "r013"})
        self.assertEqual(rows["fixed"]["drift"], {})
        self.assertEqual(rows["fixed-extra"]["drift"], rows["reference-extra"]["drift"])
        self.assertEqual(rows["fixed-extra"]["drift"], {
            r["id"]: "under-permission" for r in self.files["extra"]["relations"]})
        for stage in ("baseline", "baseline-extra", "restore", "restore-extra"):
            self.assertEqual(rows[stage]["exitCode"], 0)


class CatalogPatchTests(unittest.TestCase):
    def test_separate_diagnostic_scope(self):
        from scripts.tea_patch_trial import prepare
        files, steps = prepare(True)
        self.assertEqual([len(step["plan"]["selectedRelations"]) for step in steps],
                         [27, 27, 9, 27, 9, 27, 9, 27, 27, 9])
        original = {(r["source"], r["destination"]) for r in files["tam"]["relations"]}
        extra = {(r["source"], r["destination"]) for r in files["extra"]["relations"]}
        self.assertEqual(len(extra), 9)
        self.assertFalse(original & extra)

    def test_screen_rejects_partial_repair(self):
        from scripts.catalog_patch_screen import DOCS, IDS, read
        results = read(DOCS / "catalog-patch-screens.json")
        self.assertEqual(len(results), 7)
        for key, row in results.items():
            missing = sorted(set(IDS) - set(key.split("+")))
            self.assertEqual(row["remainingAlerts"], missing)
            self.assertEqual(row["status"], "rejected" if missing else "prepared-unverified")
            self.assertFalse(row["newAlerts"] or row["runtimeExecuted"])

    def test_catalog_evidence_and_rollback(self):
        from scripts.catalog_patch_screen import DOCS, IDS, read
        trial = read(DOCS / "catalog-patch-runtime.json")
        selected = read(DOCS / "catalog-patch-screens.json")["+".join(IDS)]
        self.assertEqual(trial["afterSha256"], selected["afterSha256"])
        stages = trial["stages"]
        self.assertEqual(len({s["runId"] for s in stages.values()}), 10)
        self.assertEqual(sum(s["attempts"] for s in stages.values()), 198)
        for name, row in stages.items():
            expected = []
            if name in ("reference", "rollback"):
                expected = IDS
            if name in ("reference-extra", "fixed-extra"):
                expected = [f"extra-{i}" for i in range(9)]
            self.assertEqual(row["drift"], dict.fromkeys(expected, "under-permission"))
            self.assertEqual(row["exitCode"], int(bool(expected)))

class FrozenTrialTests(unittest.TestCase):
    def test_both_history_ids_and_reused_oam_are_rejected(self):
        from scripts.tea_patch_trial import require_fresh, digest
        old = {"observed": "old"}
        proposal = {"oamSha256": digest(old)}
        record = {"original": "source", "separate": "transfer"}
        for run, matrix in (("source", {}), ("transfer", {}), ("new", old)):
            with self.assertRaisesRegex(ValueError, "Reused reference"):
                require_fresh(record, {"runId": run}, proposal, matrix)
        require_fresh(record, {"runId": "new"}, proposal, {"observed": "other"})

    def test_unreviewed_proposal_rejected_before_cluster_access(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from scripts.tea_patch_trial import execute
        with TemporaryDirectory() as tmp, patch("scripts.tea_patch_trial.TeaTrial") as trial, \
                patch("scripts.tea_patch_trial.prepare", return_value=({}, [])), \
                patch("scripts.rq3_group_scope.load_frozen", return_value={"method": "changed"}):
            root = Path(tmp) / "output"
            with self.assertRaisesRegex(ValueError, "Unexpected frozen"):
                execute(root, Path(tmp), method="model", archive=Path(tmp))
            trial.assert_not_called()
            self.assertFalse(root.exists())
