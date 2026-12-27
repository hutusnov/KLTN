import unittest

from scripts.s2_decisions import decision


def sample(*values):
    return dict(runtimeExecuted=any(v != "untested" for v in values), exitCode=3,
                status="inconclusive", relations=[dict(relationId=i, classification=v)
                                                  for i, v in enumerate(values)],
                summary=dict(totalRelations=len(values), **{v: values.count(v) for v in
                             ("match", "untested", "over-permission", "under-permission", "inconclusive")}))


class TestDecisions(unittest.TestCase):
    def test_no_evidence_and_partial(self):
        self.assertEqual(decision(sample("untested"))[0], "not-run")
        self.assertEqual(decision(sample("match", "untested"))[0], "inconclusive")

    def test_incomplete_pass_refused(self):
        with self.assertRaises(ValueError):
            decision(dict(sample("match", "untested"), status="pass", exitCode=0))

    def test_positive_partial_and_complete_pass(self):
        self.assertEqual(decision(dict(sample("under-permission", "untested"),
                                       status="drift", exitCode=1))[0], "drift")
        self.assertEqual(decision(dict(sample("match"), status="pass", exitCode=0))[0], "pass")
