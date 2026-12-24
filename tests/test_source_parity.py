import unittest
from datetime import datetime, timezone

from scripts.source_parity import CLIENT, SOURCES, compare_sources, fixture


class SourceParity(unittest.TestCase):
    def setUp(self):
        start = datetime.fromtimestamp(100, timezone.utc).isoformat()
        end = datetime.fromtimestamp(110, timezone.utc).isoformat()
        api = [dict(uid=str(i), ip=f"10.244.0.{i}") for i in (2, 3)]
        self.e = dict(inventoryStable=True, status="complete", originalInventory={"api": api},
                      sourceInventory={}, sourceMapping=[], samples=[])
        self.logs = {}
        for src in SOURCES:
            self.e["originalInventory"][src] = [dict(uid=src, namespace="kltn-s2")]
            self.e["sourceInventory"][src] = [dict(name=src, uid=src+"-probe")]
            self.e["sourceMapping"].append(dict(namespace="kltn-s2", probeName=src, originalUID=src))
            self.logs[src] = []
            for dst in api:
                for i in range(3):
                    self.e["samples"].append(dict(sourcePod=src+"-probe", destinationPod=dst["uid"],
                        protocol="TCP", port=8080, startedAt=start, endedAt=end, rawOutcome="connected"))
                    self.logs[src].append(dict(uid=src, ip=dst["ip"], start=101+i, end=102+i, outcome="connected"))

    def test_comparison(self):
        self.assertEqual([r["status"] for r in compare_sources(self.e, self.logs)], ["agree"]*6)
        for row in self.logs["frontend"]:
            row["outcome"] = "timeout"
        self.assertEqual(compare_sources(self.e, self.logs)[0]["status"], "disagree")
        self.logs["frontend"][0]["outcome"] = "error"
        self.assertEqual(compare_sources(self.e, self.logs)[0]["status"], "inconclusive")

    def test_missing_or_stale(self):
        self.assertTrue(all(r["status"] == "inconclusive" for r in compare_sources(self.e, dict.fromkeys(SOURCES, []))))
        for change in (dict(uid="other"), dict(ip="10.244.0.8"), dict(start=99), dict(end=111), dict(start=102)):
            original = self.logs["frontend"][0]
            self.logs["frontend"][0] = dict(original, **change)
            self.assertEqual(compare_sources(self.e, self.logs)[0]["status"], "inconclusive")
            self.logs["frontend"][0] = original

    def test_pinned_api(self):
        pods = [dict(metadata=dict(namespace="kltn-s2", labels=dict(app="api")),
                     status=dict(podIP=f"10.244.0.{i}", conditions=[dict(type="Ready", status="True")]))
                for i in (2, 3)]
        compile(CLIENT, "fixture", "exec")
        for item in fixture(pods)["items"]:
            spec = item["spec"]["template"]["spec"]
            self.assertFalse(spec["automountServiceAccountToken"])
            self.assertEqual(spec["containers"][0]["command"][-2:], ["10.244.0.2", "10.244.0.3"])
        pods[1]["status"]["podIP"] = "192.0.2.1"
        with self.assertRaises(ValueError):
            fixture(pods)
