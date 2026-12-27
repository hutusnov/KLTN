import unittest

from scripts.compare_scaled_plans import compare, direct


class ScaledSelection(unittest.TestCase):
    def test_selection_only(self):
        for profile, full in [("small", 83), ("medium", 473)]:
            rows = compare(profile)
            self.assertEqual(len(rows), 18)
            self.assertEqual(
                sum(r["methods"]["namespace"]["attempts"] for r in rows), 9 * full
            )
            for row in rows:
                self.assertFalse(row["runtimeExecuted"])
                self.assertEqual(row["methods"]["full"]["attempts"], full)
                self.assertFalse(row["methods"]["direct"]["omittedPositive"])

    def test_before_and_after_including_deletion(self):
        tam = {
            "workloads": [{"name": n, "id": n, "namespace": "app"} for n in ["a", "b"]],
            "relations": [{"id": n, "destination": n} for n in ["a", "b"]],
        }
        deployments = {
            ("app", n): {"spec": {"template": {"metadata": {"labels": {"name": n}}}}}
            for n in ["a", "b"]
        }

        def policy(n):
            return {
                "kind": "NetworkPolicy",
                "metadata": {"namespace": "app"},
                "spec": {
                    "policyTypes": ["Ingress"],
                    "podSelector": {"matchLabels": {"name": n}},
                },
            }

        self.assertEqual(direct(tam, deployments, policy("a"), None), ({"a"}, False))
        self.assertEqual(
            direct(tam, deployments, policy("a"), policy("b")), ({"a", "b"}, False)
        )
        changed = policy("a")
        changed["spec"]["policyTypes"] = ["Egress"]
        self.assertEqual(direct(tam, deployments, changed, None), ({"a", "b"}, True))

    def test_archive_matches_namespace_and_destination_counts(self):
        import csv
        from pathlib import Path

        folder = Path(__file__).resolve().parents[1] / "docs" / "experiments"
        with (folder / "rq2-destination.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        plans = {(r["profile"], r["application"], r["case"]): r["methods"]
                 for size in ("small", "medium") for r in compare(size)}
        cells = set()
        for row in rows:
            key = row["profile"], row["application"], row["case"]
            methods = plans[key]
            cells.add((*key, int(row["round"])))
            for field, method in (("full","full"), ("namespace","namespace"), ("planned","direct")):
                self.assertEqual(int(row[field]), methods[method]["attempts"])
            chosen = {app+"/"+rid for app, detail in methods["direct"]["apps"].items()
                      for rid in detail["relations"]}
            self.assertEqual(chosen, set(row["selected"].split()))
            self.assertEqual(set(row["observedDrift"].split()) - chosen, set(row["omittedDrift"].split()))
        self.assertEqual(len(rows), 180)
        self.assertEqual(cells, {(*k, n) for k in plans for n in range(1,6)})
        self.assertEqual(sum(len(r["observedDrift"].split()) for r in rows), 160)
        self.assertFalse(any(r["omittedDrift"] for r in rows))

    def test_unknown_inputs_revert_to_all(self):
        tam = {"workloads": [{"namespace":"ns","name":"a","id":"a"}],
               "relations": [{"id":"r1","destination":"a"}]}
        p = {"kind":"NetworkPolicy","metadata":{"namespace":"ns"},
             "spec":{"policyTypes":["Ingress"],"podSelector":{}}}
        self.assertEqual(direct(tam, {}, p, None), ({"r1"}, True))
        p["spec"]["podSelector"] = {"matchExpressions": []}
        self.assertEqual(direct(tam, {}, None, p), ({"r1"}, True))
        self.assertEqual(direct(tam, {}, None, None), ({"r1"}, True))
