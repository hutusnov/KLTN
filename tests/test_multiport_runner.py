from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('multiport_runner', Path(__file__).resolve().parents[1] / 'scripts/run_multiport_lab.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def report(fault=False):
    return {
        'executionMode': 'runtime', 'runtimeExecuted': True, 'runtimeStatus': 'complete',
        'strategy': 'full-matrix', 'exitCode': int(fault), 'orchestration': {'exitCode': int(fault)},
        'summary': {'totalRelations': 6, 'fullyObservedRelations': 6, 'untested': 0, 'inconclusive': 0},
        'relations': [{'relationId': s + '-to-api' + suffix,
                       'classification': 'over-permission' if fault and s == 'outsider' and not suffix else 'match'}
                      for s in ('frontend', 'control', 'outsider') for suffix in ('', '-9090')],
    }


class MultiportRunnerTests(unittest.TestCase):
    def test_accepts_only_expected_baseline_and_fault(self):
        self.assertTrue(runner.assess(report()))
        self.assertTrue(runner.assess(report(True), True))
        self.assertFalse(runner.assess(report(), True))
        self.assertFalse(runner.assess(report(True)))

    def test_missing_duplicate_or_additional_drift_rejected(self):
        original = report(True)
        for mode in ('missing', 'duplicate', 'extra-drift'):
            item = deepcopy(original)
            if mode == 'missing':
                item['relations'].pop()
            elif mode == 'duplicate':
                item['relations'][-1] = item['relations'][0]
            else:
                item['relations'][-1]['classification'] = 'under-permission'
            with self.subTest(mode=mode):
                self.assertFalse(runner.assess(item, True))

    def test_incomplete_or_inconsistent_evidence_rejected(self):
        for field, value in [('runtimeExecuted', False), ('runtimeStatus', 'failed'), ('strategy', 'change-aware')]:
            item = report()
            item[field] = value
            self.assertFalse(runner.assess(item))
        for total in (5, 7):
            item = report()
            item['summary'].update(totalRelations=total, fullyObservedRelations=total)
            self.assertFalse(runner.assess(item))
        item = report()
        item['summary']['inconclusive'] = 1
        self.assertFalse(runner.assess(item))


if __name__ == '__main__':
    unittest.main()
