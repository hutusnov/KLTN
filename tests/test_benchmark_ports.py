import unittest

from scripts.benchmark_ports import audit, resolve
from scripts.pre_policy_scale import prepare_open


class BenchmarkPorts(unittest.TestCase):
    def test_endpoints(self):
        for profile in ("small", "medium", "train-ticket"):
            for name, data in prepare_open(profile)["inputs"].items():
                counts = data["ports"]
                total = {"teastore": 7, "online-boutique": 11, "train-ticket": 68}[name]
                self.assertEqual(counts["destinations"], total)
                self.assertEqual(sum(counts["readiness"].values()), total)

    def test_service_port_is_not_pod_port(self):
        data = prepare_open("small")["inputs"]["online-boutique"]
        relation = next(r for r in data["tam"]["relations"] if r["destination"] == "emailservice")
        relation["port"] = 5000
        with self.assertRaisesRegex(ValueError, "Unknown Pod port"):
            audit(data["app"], data["tam"])

    def test_ambiguous_named_port(self):
        c = {"ports": [{"name": "web", "containerPort": 8080}]}
        self.assertEqual(resolve("web", [c]), 8080)
        with self.assertRaises(ValueError):
            resolve("web", [c, c])

    def test_train_ticket_drift(self):
        for error in ("image", "readiness", "selector", "deny"):
            data = prepare_open("train-ticket")["inputs"]["train-ticket"]
            items = data["app"]["items"]
            c = next(x for x in items if x["kind"] == "Deployment")["spec"]["template"]["spec"]["containers"][0]
            if error == "image":
                c["image"] = "example:latest"
            elif error == "readiness":
                c.pop("readinessProbe")
            elif error == "selector":
                next(x for x in items if x["kind"] == "Service")["spec"]["selector"] = {"missing": "true"}
            else:
                next(r for r in data["tam"]["relations"] if r["expected"] == "deny")["expected"] = "allow"
            with self.subTest(error=error), self.assertRaises(ValueError):
                audit(data["app"], data["tam"])
