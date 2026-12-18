import unittest

from scripts.compare_npguard_ticket import ROOT, digest, read
from scripts.synthetic_lab import generate, helper, model, verify


class IndependentComparison(unittest.TestCase):
    def test_published_snapshots(self):
        data = read(ROOT.parent / "docs/experiments/npguard-synthetic.json")
        rows = {(r["layout"], r["case"]): r for r in data["rows"]}
        self.assertEqual(len(rows), len(data["rows"]))
        hashes = set()
        for layout in ("single", "split"):
            for case, files in generate(layout == "split"):
                row = rows.pop((layout, case))
                sentinel = helper("sentinel", files["controls"]["sentinel"]["namespace"])
                for stage in ("opened", "before", "after"):
                    docs = files[stage]["items"]
                    tam = files["open_tam" if stage == "opened" else "tam"]
                    actual = model(docs, tam)
                    extended = verify(docs, tam, sentinel, actual)
                    sha = digest([docs, extended])
                    hashes.add(sha)
                    self.assertEqual(sha, row["snapshots"][stage])
                expected = {r["id"]: "over-permission" if actual[r["id"]] == "allow" else "under-permission"
                            for r in tam["relations"] if actual[r["id"]] != r["expected"]}
                self.assertEqual(row["drift"], expected)
                self.assertEqual(row["fallback"], files["plan"]["fallbackReason"])
                self.assertEqual(row["missed"], [])
                self.assertTrue(expected.keys() <= set(files["plan"]["selected"]))
        self.assertFalse(rows)
        self.assertEqual(len(hashes), data["uniqueInputs"])
