from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from netpolguard.mutations import build_corpus, verify_corpus, write_corpus
from netpolguard.mutations.corpus import apply_mutation, digest
from netpolguard.mutations.model import evaluate, UnsupportedPolicy
from netpolguard.probe_planner import build_plan


class MutationCorpusTests(unittest.TestCase):
    def setUp(self):
        self.corpus = build_corpus()

    def test_deterministic_and_authored_labels(self):
        self.assertEqual(self.corpus, build_corpus())
        report = verify_corpus(self.corpus)
        self.assertEqual((report['validChanging'], report['equivalentOnF'], report['invalid']), (20,3,2))
        self.assertFalse(report['mainEvaluationEligible'])

    def test_patch_is_immutable_and_guards_exact_old_value(self):
        before = deepcopy(self.corpus['baseline'])
        patch = self.corpus['cases'][0]['mutation']
        apply_mutation(before, patch)
        self.assertEqual(before, self.corpus['baseline'])
        bad = deepcopy(patch); bad['before'] = 'stale'
        with self.assertRaises(ValueError):
            apply_mutation(before, bad)

    def test_reject_tamper_hash_snapshot_labels_partition(self):
        for field, replacement in [('baselineSha256','bad'), ('tamSha256','bad'), ('afterSha256','bad'), ('after',[])]:
            corpus = deepcopy(self.corpus); corpus['cases'][0][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_corpus(corpus)
        for field, replacement in [('labels',{}), ('affectedRelationIds',[]), ('unchangedRelationIds',[]), ('category','invalid')]:
            corpus = deepcopy(self.corpus); corpus['cases'][0]['expected'][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_corpus(corpus)

    def test_invalid_tam_and_duplicate_cases_rejected(self):
        self.corpus['tam']['relations'][0]['destination'] = 'missing'
        with self.assertRaises(ValueError):
            verify_corpus(self.corpus)
        self.corpus = build_corpus()
        self.corpus['cases'].append(deepcopy(self.corpus['cases'][0]))
        with self.assertRaises(ValueError):
            verify_corpus(self.corpus)

    def test_empty_peer_list_is_all_sources_not_deny(self):
        docs = deepcopy(self.corpus['baseline'])
        policy = next(o for o in docs if o['metadata']['name'] == 'api-ingress')
        policy['spec']['ingress'][0]['from'] = []
        result = evaluate(docs, self.corpus['tam'])
        self.assertEqual(result['r2'], 'allow')
        self.assertEqual(result['r4'], 'allow')
        self.assertEqual(result['r5'], 'deny')

    def test_policy_types_defaulting_and_bidirectional_masking(self):
        cases = {c['id']:c for c in self.corpus['cases']}
        self.assertEqual(evaluate(cases['S3-014']['after'], self.corpus['tam'])['r8'], 'allow')
        self.assertEqual(evaluate(cases['S3-012']['after'], self.corpus['tam'])['r7'], 'deny')
        self.assertEqual(evaluate(cases['S3-004']['after'], self.corpus['tam'])['r4'], 'allow')

    def test_unsupported_features_are_errors_not_deny(self):
        for addition in [{'ipBlock': {'cidr':'10.0.0.0/8'}}, {'podSelector': {'matchExpressions':[]}}]:
            docs = deepcopy(self.corpus['baseline'])
            policy = next(o for o in docs if o['metadata']['name'] == 'api-ingress')
            policy['spec']['ingress'][0]['from'] = [addition]
            with self.assertRaises(UnsupportedPolicy):
                evaluate(docs, self.corpus['tam'])

    def test_planner_contract_without_ground_truth_input(self):
        tam = self.corpus['tam']
        for case in self.corpus['cases']:
            if not case['expected']['apiValid']:
                continue
            plan = build_plan(tam, 'change-aware', self.corpus['baseline'], case['after'], baseline_tam=tam)
            selected = {r['relationId'] for r in plan['selectedRelations']}
            with self.subTest(case=case['id']):
                self.assertTrue(set(case['expected']['affectedRelationIds']) <= selected)
                self.assertEqual(plan['executionStatus'], 'not-run')
                self.assertEqual(plan['ciVerdict'], 'not-evaluated')
                self.assertEqual(selected | set(plan['omittedRelationIds']), {r['id'] for r in tam['relations']})

    def test_undeclared_relations_never_inferred(self):
        tam = deepcopy(self.corpus['tam']); tam['relations'] = tam['relations'][:1]
        self.assertEqual(evaluate(self.corpus['baseline'], tam), {'r1':'allow'})

    def test_preserved_corpus_and_no_overwrite(self):
        stored = Path(__file__).resolve().parents[1]/'benchmarks/mutations/v2/corpus.json'
        self.assertEqual(json.loads(stored.read_text(encoding='utf-8')), self.corpus)
        root = stored.parent
        def read(path): return json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(read(root/'tam.json'),self.corpus['tam'])
        self.assertEqual(read(root/'baseline.json')['items'],self.corpus['baseline'])
        for case in self.corpus['cases']:
            self.assertEqual(read(root/case['id']/'after.json')['items'],case['after'])
            self.assertEqual(read(root/case['id']/'case.json'),{k:v for k,v in case.items() if k != 'after'})
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'corpus'
            write_corpus(self.corpus, folder)
            with self.assertRaises(FileExistsError):
                write_corpus(self.corpus, folder)


if __name__ == '__main__':
    unittest.main()
