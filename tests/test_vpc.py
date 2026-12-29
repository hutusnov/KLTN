import json
import unittest
from unittest.mock import Mock

from netpolguard.runtime.core import ValidationError
from netpolguard.runtime.vpc import check_agents, matches, endpoint_state


class TestVpc(unittest.TestCase):
    def test_exact_deny(self):
        event = {'ts': '2026-12-01T00:00:01.001Z', 'Src IP': '10.0.0.1', 'Dest IP': '10.0.0.2',
                 'Src Port': 40555, 'Dest Port': 443, 'Verdict': 'DENY', 'Proto': 'TCP'}
        result = dict(startedAt='2026-12-01T00:00:01+00:00', endedAt='2026-12-01T00:00:03+00:00',
                      sourcePort=40555, outcome='timeout')
        def accepts(line):
            return matches(line, {'ip': '10.0.0.1'}, {'ip': '10.0.0.2'}, 443, result)
        self.assertTrue(accepts(json.dumps(event)))
        text = 'Flow Info: Src IP: 10.0.0.1 Src Port: 40555 Dest IP: 10.0.0.2 Dest Port: 443 Proto TCP Verdict DENY Direction ingress, Tier NETWORK_POLICY'
        self.assertTrue(accepts(json.dumps(dict(ts=event['ts'], msg=text))))
        self.assertFalse(accepts(json.dumps(dict(ts=event['ts'], msg=text.replace('NETWORK_POLICY', 'OTHER')))))
        for key, value in [('ts', '2026-12-01T00:00:00Z'), ('ts', '2026-12-01T00:00:04Z'),
                           ('Src IP', '10.0.0.3'), ('Dest IP', '10.0.0.3'), ('Verdict', 'ACCEPT'),
                           ('Src Port', 40554), ('Dest Port', 444), ('Proto', 'UDP')]:
            self.assertFalse(accepts(json.dumps({**event, key: value})))
        for line in ('DENY', '{}', '[]', 'null'):
            self.assertFalse(accepts(line))

    def test_unavailable_agent(self):
        client = Mock()
        client.run.return_value = dict(status={'desiredNumberScheduled': 2, 'numberReady': 1})
        with self.assertRaises(ValidationError):
            check_agents(client)

    def test_endpoint_coverage(self):
        policy = dict(metadata=dict(namespace='lab', name='db', uid='u'), spec=dict(podSelector={}))
        pod = dict(namespace='lab', name='one', ip='10.0.0.1', labels={})
        endpoint = dict(metadata=dict(namespace='lab', uid='e', resourceVersion='2', ownerReferences=[dict(controller=True,kind='NetworkPolicy',uid='u')]),
                        spec=dict(policyRef=dict(name='db'), podSelectorEndpoints=[dict(podIP=pod['ip'])]))
        self.assertEqual(endpoint_state([policy], [endpoint], [pod]), {'u': [('e', '2')]})
        for wrong in ([], [{**endpoint, 'metadata': {'namespace': 'other'}}]):
            with self.assertRaises(ValidationError):
                endpoint_state([policy], wrong, [pod])
        with self.assertRaises(ValidationError):
            endpoint_state([policy], [endpoint], [dict(pod, ip='10.0.0.2')])
