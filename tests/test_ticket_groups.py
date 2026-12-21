from collections import Counter
import unittest

from scripts.ticket_groups import DOCS, SOURCE, build, plan, read, steps


class GroupTests(unittest.TestCase):
    def test_assigned_and_incidental_relations(self):
        full = read(SOURCE / "tam.json")
        rows = plan(full, read(DOCS / "ticket-coverage.json"))
        summary = read(DOCS / "ticket-groups.json")
        self.assertFalse(summary["runtime"])
        self.assertEqual([r["batch"] for r in summary["groups"]], list(range(1, 11)))
        counts, directions = Counter(), Counter()
        for group in summary["groups"]:
            number = group["batch"]
            files, mutation, drift = build(number)
            tam = files["tam"]
            ids = {r["id"] for r in tam["relations"]}
            self.assertTrue({r[1] for r in rows if r[0] == number} <= ids)
            self.assertEqual(len(ids), group["relations"])
            self.assertEqual(group["predicted"], drift)
            self.assertEqual(group["selected"], files["plan"]["selected"])
            self.assertEqual(group["omitted"], sorted(drift.keys() - set(group["selected"])))
            self.assertEqual(group["policy"], mutation["metadata"]["name"])
            changes = [b for a, b in zip(files["before"]["items"], files["after"]["items"], strict=True) if a != b]
            self.assertEqual(changes, [mutation])
            self.assertTrue(all(r["expected"] == "allow" for r in files["open_tam"]["relations"]))
            self.assertEqual([s["stage"] for s in steps(files)], ["open", "baseline", "reference", "selected", "restore"])
            counts.update(ids)
            directions.update(drift.values())
        self.assertEqual(sum(counts.values()), 337)
        self.assertEqual(directions, {"under-permission": 30, "over-permission": 5})
        self.assertEqual(set(counts) | {k for t in read(DOCS / "ticket-coverage.json")["trials"]
                                        for k in t["full"]}, {r["id"] for r in full["relations"]})

    def test_unknown_batch(self):
        with self.assertRaisesRegex(Exception, "Unknown batch"):
            build(11)

    def test_overlap_excluded_from_new_coverage(self):
        from scripts.replay_ticket_groups import coverage
        result = coverage({"a"}, [("one", {"a", "b"}), ("two", {"b", "c"})], set("abcd"))
        self.assertEqual(result["combined"], 3)
        self.assertEqual(result["added"], ["b", "c"])
        self.assertEqual(result["missing"], ["d"])

    def test_repeated_batch_rejected(self):
        from scripts.replay_ticket_groups import coverage
        with self.assertRaisesRegex(Exception, "Duplicate batch"):
            coverage(set(), [("one", {"a"}), ("one", {"a"})], {"a"})

    def test_database_support_preserves_matrix_and_policy(self):
        from scripts.run_ticket_slice import inputs
        for n in (1, 2, 3, 4, 5, 6, 7, 9):
            original = inputs(f"group-{n}")
            updated = inputs(f"dbgroup-{n}")
            for key in ("tam", "open_tam", "static_labels", "controls"):
                self.assertEqual(original[key], updated[key])
            self.assertEqual(original["plan"]["selected"], updated["plan"]["selected"])
            for stage in ("opened", "before", "after"):
                old = original[stage]["items"]
                new = updated[stage]["items"]
                for obj in old:
                    if obj["kind"] == "Deployment":
                        req = obj["spec"]["template"]["spec"]["containers"][0]["resources"]["requests"]
                        req["cpu"] = {"100m": "35m", "50m": "25m"}.get(req["cpu"], req["cpu"])
                self.assertEqual(old, new[:len(old)])
                self.assertTrue(len(new) > len(old))
                self.assertTrue(all(x["metadata"]["name"].endswith("-mongo") for x in new[len(old):]))
            self.assertEqual(len(list(steps(updated))), 5)
