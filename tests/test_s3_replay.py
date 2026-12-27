import unittest
from copy import deepcopy

from scripts.replay_s3_history import matches, replay, read, ROOT


class HistoricalPilotTests(unittest.TestCase):
    def test_drop_requires_matching_time_direction_and_identity(self):
        row = dict(source="client", destination="api", sourceIP="10.0.0.1", ip="10.0.0.2",
                   sourcePort=45678, port=8080, startedAt="2026-10-14T16:14:23+00:00",
                   endedAt="2026-10-14T16:14:24+00:00")
        pods = {key: {"name": key, "namespace": "demo", "ip": ip}
                for key, ip in [("client", row["sourceIP"]), ("api", row["ip"])]}
        flow = {"verdict": "DROPPED", "drop_reason_desc": "POLICY_DENIED",
                "time": "2026-10-14T16:14:23.743621342Z",
                "IP": {"source": row["sourceIP"], "destination": row["ip"]},
                "source": {"pod_name": "client", "namespace": "demo"},
                "destination": {"pod_name": "api", "namespace": "demo"},
                "l4": {"TCP": {"source_port": 45678, "destination_port": 8080, "flags": {"SYN": True}}}}
        self.assertTrue(matches(row, flow, pods))
        for key, value in [("time", "2026-10-14T16:14:25Z"), ("drop_reason_desc", "UNKNOWN"),
                           ("source", {"pod_name": "client", "namespace": "other"})]:
            self.assertFalse(matches(row, {**flow, key: value}, pods))
        ack = deepcopy(flow)
        ack["l4"]["TCP"]["flags"]["ACK"] = True
        self.assertFalse(matches(row, ack, pods))
        self.assertFalse(matches(dict(row, sourcePort=45679), flow, pods))

    def test_selection_uses_no_authored_labels_and_counts_skipped_drift(self):
        corpus = read(ROOT / "benchmarks/mutations/v2/corpus.json")
        spec = corpus["cases"][0]
        del spec["expected"]
        actual = {r["id"]: r["expected"] for r in corpus["tam"]["relations"]}
        result = replay(corpus, spec, actual)
        self.assertEqual(result["S2"]["fallback"], "missing-deployment")
        self.assertEqual(len(result["S2"]["selected"]), 9)
        skipped = sorted(set(actual) - set(result["S1"]["selected"]))
        self.assertTrue(skipped)
        rid = skipped[0]
        actual[rid] = "deny" if actual[rid] == "allow" else "allow"
        self.assertEqual(replay(corpus, spec, actual)["S1"]["missed"], [rid])
