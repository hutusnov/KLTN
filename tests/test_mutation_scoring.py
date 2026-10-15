from copy import deepcopy
import unittest
from netpolguard.mutations import build_corpus
from netpolguard.mutations.scoring import score_case


class MutationScoringTests(unittest.TestCase):
    def setUp(self):
        corpus = build_corpus(); self.tam = corpus['tam']; self.case = corpus['cases'][0]
        self.report = {'status':'inconclusive','issues':[],'tamSha256':self.case['tamSha256'],'relations':[]}

    def score(self):
        return score_case(self.tam,self.case,self.report,diagnostic=True)

    def test_unreviewed_cannot_be_main_evaluation(self):
        with self.assertRaises(ValueError): score_case(self.tam,self.case,self.report)
        self.assertFalse(self.score()['mainEvaluationEligible'])

    def test_unselected_errors_are_false_negatives(self):
        result = self.score()
        self.assertEqual(result['detection']['FN'],3)
        self.assertEqual(result['untested'],9)
        self.assertEqual(result['observationCoverage'],0)
        self.assertIsNone(result['detection']['precision'])
        self.assertEqual(result['detection']['recall'],0)

    def test_direction_error_separate_from_detection(self):
        self.report['relations'] = [{'relationId':'r2','classification':'under-permission'},
                                    {'relationId':'r1','classification':'over-permission'}]
        result = self.score()
        self.assertEqual((result['detection']['TP'],result['detection']['FP'],result['detection']['FN']),(1,1,2))
        self.assertEqual(result['wrongDirection'],1)
        self.assertEqual(result['byClass']['over-permission']['FN'],3)

    def test_inconclusive_is_not_observed_match(self):
        self.report['relations'] = [{'relationId':r['id'],'classification':'inconclusive'} for r in self.tam['relations']]
        result = self.score()
        self.assertEqual(result['inconclusive'],9)
        self.assertEqual(result['detection']['FN'],3)
        self.assertEqual(result['observationCoverage'],0)

    def test_invalid_hash_unknown_duplicate_rejected(self):
        self.report['tamSha256']='bad'
        with self.assertRaises(ValueError): self.score()
        self.report['tamSha256']=self.case['tamSha256']
        for rows in ([{'relationId':'unknown','classification':'match'}],
                     [{'relationId':'r1','classification':'match'}]*2):
            self.report['relations']=rows
            with self.assertRaises(ValueError): self.score()

    def test_invalid_case_and_undefined_negative_recall(self):
        self.case = build_corpus()['cases'][21]
        with self.assertRaises(ValueError): self.score()
        self.case = build_corpus()['cases'][18]
        self.report['relations'] = [{'relationId':r['id'],'classification':'match'} for r in self.tam['relations']]
        result = self.score()
        self.assertIsNone(result['detection']['recall'])
        self.assertIsNone(result['detection']['precision'])
        self.assertIsNone(result['detection']['f1'])
        self.assertEqual(result['detection']['fpr'],0)
