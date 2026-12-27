import unittest
from collections import Counter
from pathlib import Path

from scripts.s2_worker_requests import LARGE, scenario, project, groups
from scripts.prepare_s2 import read


class WorkerRequests(unittest.TestCase):
    def test_totals_and_local_shortage(self):
        saved = read(Path(__file__).resolve().parents[1] / "docs/experiments/s2-worker-requests.json")
        for name, profiles, totals in (
            ("paired", LARGE, (79, 199, 10345, 21432)),
            ("ticket", {"train-ticket": 1}, (40, 111, 5715, 7688)),
        ):
            result = scenario(profiles)
            self.assertEqual(result, saved[name])
            for layout in ("roundRobin", "halfOnFirst"):
                counts = Counter()
                for worker in result[layout].values():
                    counts.update(worker["requests"])
                self.assertEqual(tuple(counts[k] for k in ("probes", "pods", "cpuMilli", "memoryMi")), totals)
            self.assertFalse(any(w["shortfall"] for w in result["roundRobin"].values()))
        self.assertEqual(saved["paired"]["halfOnFirst"]["0"]["shortfall"], {"pods": 10})

    def test_source_and_probe_stay_together(self):
        bundle = groups(LARGE)
        key = "teastore/teastore-webui/0"
        free = {"a": dict(pods=1, cpuMilli=50, memoryMi=256)}
        result = project({key: bundle[key]}, {key: "a"}, free)
        self.assertEqual(result["a"]["shortfall"], dict(pods=1, cpuMilli=5, memoryMi=16))
        with self.assertRaisesRegex(ValueError, "placement"):
            project(bundle, {key: "a"}, free)
