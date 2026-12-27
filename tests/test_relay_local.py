import unittest
from scripts.verify_relay import groups
from scripts.replay_relay import generate, model_request
from scripts.relay_local import fingerprint, variants


class Distinct(unittest.TestCase):
    def test_no_rejected_patch(self):
        approved = dict(passed=True, predictedDrift={}, afterSha256='a')
        rows = dict(rule=approved, original=approved, fixed=dict(approved, passed=False))
        self.assertEqual(groups(rows), {'a': ['rule', 'original']})
        with self.assertRaises(ValueError):
            groups(dict(test=dict(approved, predictedDrift={'x': 'deny'})))

    def test_retrieval_vs_fixed(self):
        for case, files in generate():
            policy = files['after']['items'][-1]
            rid, = [k for k, v in files['static_labels'].items() if v != 'match']
            rel, = [r for r in files['tam']['relations'] if r['id'] == rid]
            request = dict(tam=files['tam'], target=dict(**rel, relationId=rid))
            data = dict(request=request, policy=policy)
            keys = {k: fingerprint(v) for k, v in variants(data)}
            self.assertEqual(keys['fixed'] == keys['retrieval'], case == 'extra-peer')
            self.assertNotIn('targetRequirement', request)
