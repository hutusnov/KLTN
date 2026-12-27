import unittest
from copy import deepcopy

from scripts.synthetic_lab import generate, helper, model, verify


class SyntheticLab(unittest.TestCase):
    def test_layouts(self):
        for split in (False, True):
            cases = dict(generate(split))
            self.assertEqual(len(cases), 10)
            for files in cases.values():
                self.assertEqual(len(files["tam"]["relations"]), 9)
                self.assertEqual(set(model(files["opened"]["items"], files["open_tam"]).values()), {"allow"})
                for stage in ("opened", "before", "after"):
                    items = files[stage]["items"]
                    deps = [d for d in items if d["kind"] == "Deployment"]
                    self.assertEqual(len(deps), 6)
                    self.assertEqual(len({d["metadata"]["namespace"] for d in deps}), 1 + int(split))
                    for dep in deps:
                        spec = dep["spec"]
                        labels = spec["template"]["metadata"]["labels"]
                        self.assertLessEqual(spec["selector"]["matchLabels"].items(), labels.items())
                        c, = spec["template"]["spec"]["containers"]
                        self.assertIn("@sha256:", c["image"])
                        compile(c["command"][3], "listener", "exec")
                        self.assertEqual([int(p) for p in c["command"][4:]],
                                         [p["containerPort"] for p in c["ports"]])

    def test_missing_control_invalidates_unchanged_application_result(self):
        f = dict(generate(True))["egress"]
        docs = deepcopy(f["after"]["items"])
        tam = f["tam"]
        ref = model(docs, tam)
        policy, = [d for d in docs if d["metadata"]["name"] == "npg-split-out"]
        policy["spec"]["egress"] = []
        self.assertEqual(model(docs, tam), ref)
        with self.assertRaisesRegex(ValueError, "Control"):
            verify(docs, tam, helper("sentinel", "npg-split-front"), ref)
