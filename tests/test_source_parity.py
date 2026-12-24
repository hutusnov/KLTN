import unittest
from datetime import datetime, timezone

from scripts.source_parity import CLIENT, SOURCES, compare_sources, fixture


class SourceParity(unittest.TestCase):
    def setUp(self):
        def stamp(value):
            return datetime.fromtimestamp(value, timezone.utc).isoformat()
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
                        protocol="TCP", port=8080, attempt=i+1, startedAt=stamp(100+4*i),
                        endedAt=stamp(102+4*i), rawOutcome="connected"))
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

    def test_same_stage_different_pair_window(self):
        for row in self.e["samples"][:3]:
            for k in ("startedAt", "endedAt"):
                row[k] = datetime.fromtimestamp(datetime.fromisoformat(row[k]).timestamp()+30,
                                                timezone.utc).isoformat()
        first, second, *_ = compare_sources(self.e, self.logs)
        self.assertEqual((first["directCount"], first["status"]), (0, "inconclusive"))
        self.assertEqual(second["status"], "agree")

    def test_bad_clock_or_repeated_attempt(self):
        self.e["samples"][0]["endedAt"] = self.e["samples"][2]["endedAt"]
        with self.assertRaisesRegex(ValueError, "timestamps"):
            compare_sources(self.e, self.logs)
        self.e["samples"][1]["attempt"] = 1
        with self.assertRaisesRegex(ValueError, "missing attempt"):
            compare_sources(self.e, self.logs)
