import unittest

from scripts.tea_recommender_trial import NS, inputs, steps


class TeaTrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = inputs()

    def test_real_tea_only(self):
        objects = self.files["opened"]["items"]
        self.assertEqual({o["metadata"]["namespace"] for o in objects if o["kind"] != "Namespace"}, {NS})
        apps = [o for o in objects if o["kind"] == "Deployment"]
        self.assertEqual(sum(d["spec"]["replicas"] for d in apps), 15)
        self.assertEqual(len([o for o in objects if o["kind"] == "Service"]), 7)
        self.assertEqual([o["metadata"]["name"] for o in objects if o["kind"] == "NetworkPolicy"],
                         ["npg-sentinel-ingress"])
        self.assertEqual({r["expected"] for r in self.files["open_tam"]["relations"]}, {"allow"})

    def test_single_mutation(self):
        old, new = (self.files[k]["items"] for k in ("before", "after"))
        before, = [x for x in old if x not in new]
        after, = [x for x in new if x not in old]
        self.assertEqual(before["metadata"], after["metadata"])
        self.assertEqual(before["metadata"]["name"], "app-teastore-recommender")
        self.assertEqual(len(before["spec"]["ingress"]), len(after["spec"]["ingress"]) + 1)
        self.assertEqual(self.files["plan"]["selected"], ["r008", "r013", "r019"])
        self.assertEqual({k for k, v in self.files["static_labels"].items() if v == "under-permission"},
                         {"r008", "r013"})
        self.assertEqual(self.files["static_labels"]["r019"], "match")
        self.assertEqual(list(steps(self.files))[-1]["snapshot"], "before")


class CatalogTrialTests(unittest.TestCase):
    def test_catalog_scope_and_restore(self):
        files = inputs(catalog=True)
        objects = files["opened"]["items"]
        accounts = {a["metadata"]["name"] for a in files["accounts"]}
        self.assertEqual(len(accounts), 11)
        for obj in objects:
            if obj["kind"] == "Deployment":
                cpu = obj["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"]["cpu"]
                self.assertIn(cpu, ("5m", "50m"))
                name = obj["spec"]["template"]["spec"].get("serviceAccountName", "default")
                self.assertIn(name, accounts | {"default"})
            if obj["kind"] == "Service":
                self.assertEqual(obj["spec"]["type"], "ClusterIP")
        self.assertEqual(files["plan"]["selected"], ["r006", "r012", "r016", "r024"])
        self.assertEqual([k for k, v in files["static_labels"].items() if v == "under-permission"],
                         ["r006", "r012", "r016"])
        seq = list(steps(files))
        self.assertEqual([len(s["plan"]["selectedRelations"]) for s in seq], [27, 27, 27, 4, 27])
        self.assertEqual(seq[-1]["snapshot"], "before")
