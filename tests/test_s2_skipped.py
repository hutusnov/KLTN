"""Run the unselected application's CLI for each distinct S2 plan, without Kubernetes."""
import json
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from netpolguard.cli import main
from scripts.audit_s2_pair import measure
from scripts.prepare_s2 import S2, RULE, build_plan, export, prepare, read, save
from scripts.run_s2_block import Block


def local_cli(cmd, stdout, **kwargs):
    with redirect_stdout(stdout):
        return main(cmd[3:])


class SkippedApplication(unittest.TestCase):
    def test_other_application_is_untested(self):
        for profile in ("small", "medium"):
            plan = prepare(profile)
            counts = Counter()
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder) / "data"
                export(plan, root)
                block = Block(plan, root, "kind-offline", root / "before.json")
                for i, case in enumerate(plan["cases"].values()):
                    app, = set(block.tams) - {case["app"]}
                    tam = block.tams[app]
                    branch = root / str(i) / S2
                    branch.mkdir(parents=True)
                    save(branch.parent / "after.json", case["after"])
                    with (patch("subprocess.call", local_cli),
                          patch("subprocess.Popen", side_effect=AssertionError("External call"))):
                        block.probe(branch, S2, app)
                    timing = read(branch / (app + ".time.json"))
                    save(branch / "elapsed.json", {"wallSeconds": timing["elapsed"]})
                    logical = build_plan(tam, S2, plan["before"], case["after"], tam, selection_rule=RULE)
                    args = branch / app, tam, logical, case["after"]
                    self.assertEqual(measure(*args), ({}, 0, None))
                    self.assertEqual(timing["exit"], 3)
                    path = branch / app / "report.json"
                    report = read(path)
                    self.assertEqual(report["summary"]["untested"], len(tam["relations"]))
                    counts[app] += report["summary"]["untested"]
                    if i == 0:
                        path.write_text(json.dumps(dict(report, runtimeExecuted=True)))
                        with self.assertRaisesRegex(ValueError, "Runtime report mismatch"):
                            measure(*args)
                        path.write_text(json.dumps(report))
                        evidence = branch / app / "evidence.json"
                        altered = read(evidence)
                        altered["planning"]["manifestDigests"] = {}
                        evidence.write_text(json.dumps(altered))
                        with self.assertRaisesRegex(ValueError, "Plan provenance mismatch"):
                            measure(*args)
                self.assertEqual(counts, {"online-boutique": 243, "teastore": 189})
