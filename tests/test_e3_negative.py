from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.e3_negative import audit, invalid, save
from netpolguard.tam import validate_tam


class NegativeChecks(unittest.TestCase):
    def test_dangling_destination(self):
        self.assertEqual([x.code for x in validate_tam(invalid())], ["reference.dangling"])

    def test_readiness_requires_three_untested(self):
        for untested in (3, 0):
            with TemporaryDirectory() as folder:
                root = Path(folder)
                out = root / "absent"
                out.mkdir()
                save(root / "bad.json", invalid())
                save(root / "invalid.json", dict(code=2, seconds=.2,
                     result=dict(status="invalid", message="Invalid TAM")))
                report = dict(status="inconclusive", runtimeExecuted=False, orchestration=dict(exitCode=3),
                              summary=dict(untested=untested, inconclusive=3-untested,
                                           totalRelations=3, attemptCount=0))
                save(root / "absent.json", dict(code=3, result=report, seconds=5))
                save(out / "report.json", report)
                save(out / "evidence.json", dict(status="failed",
                     error="workload-readiness timed out: No pods found for frontend",
                     waits=[dict(stage="workload-readiness", ready=False)]))
                if untested == 3:
                    self.assertEqual(audit(root)["absentSeconds"], 5)
                else:
                    with self.assertRaisesRegex(ValueError, "Readiness"):
                        audit(root)
