import json
import unittest
from scripts.run_s3_pilot import normalized_repository, decode_hubble, api_result_matches


class MutationPilotEvidenceTests(unittest.TestCase):
    def test_reordered_repository_is_stable_but_revision_or_content_change_is_not(self):
        rules=[{'labels':[{'key':'a','value':'b'}],'ingress':[]},{'egress':[]}]
        repo={'revision':7,'policy':json.dumps(rules)}
        reordered={'revision':7,'policy':json.dumps(list(reversed(rules)))}
        self.assertEqual(normalized_repository(repo),normalized_repository(reordered))
        reordered['revision']=8
        self.assertNotEqual(normalized_repository(repo),normalized_repository(reordered))
        reordered={'revision':7,'policy':json.dumps([{'egress':[{}]},rules[0]])}
        self.assertNotEqual(normalized_repository(repo),normalized_repository(reordered))

    def test_hubble_lost_event_notice_is_preserved_and_not_a_policy_drop(self):
        text='{"lost_events":{"num_events_lost":"1"}}\n{"flow":{"verdict":"DROPPED"}}\n'
        flows,notices=decode_hubble(text)
        self.assertEqual(flows,[{'verdict':'DROPPED'}])
        self.assertEqual(notices,[{'lost_events':{'num_events_lost':'1'}}])
        self.assertEqual(decode_hubble('{"lost_events":{}}')[0],[])
        with self.assertRaises(json.JSONDecodeError): decode_hubble('{broken')

    def test_api_rejection_requires_field_error_not_infrastructure_failure(self):
        protocol={'exitCode':1,'stderr':'The NetworkPolicy "api-ingress" is invalid: spec.ingress[0].ports[0].protocol: Unsupported value: "FOO"'}
        port={'exitCode':1,'stderr':'The NetworkPolicy "api-ingress" is invalid: spec.ingress[0].ports[0].port: Invalid value: 65536'}
        self.assertTrue(api_result_matches('S3-023',False,protocol))
        self.assertTrue(api_result_matches('S3-022',False,port))
        self.assertFalse(api_result_matches('S3-023',False,port))
        self.assertFalse(api_result_matches('S3-023',False,{'exitCode':1,'stderr':'Unable to connect: connection refused'}))
        self.assertFalse(api_result_matches('S3-023',False,{'exitCode':0,'stderr':''}))
