import json
from pathlib import Path
import unittest

from scripts.ledger_holdout import freeze, generate, model, CLIENTS, PORTS
from scripts.run_synthetic_lab import steps


class LedgerTests(unittest.TestCase):
    def test_frozen(self):
        path = Path(__file__).resolve().parents[1] / "research-design/ledger-holdout.json"
        self.assertEqual(freeze(), json.loads(path.read_bytes()))

    def test_controls_and_single_fault(self):
        for case, f in generate():
            with self.subTest(case=case):
                self.assertEqual(len(list(steps(f))), 5)
                self.assertEqual(len(f["tam"]["relations"]), 12)
                self.assertEqual(len(f["plan"]["selected"]), 6)
                self.assertEqual(sum(v != "match" for v in f["static_labels"].values()), 1)
                tam = f["tam"]
                tam["workloads"].append(dict(id="sentinel", name="sentinel", kind="Deployment",
                    namespace="npg-ledger", matchLabels={"identity":"sentinel"}))
                checks = [("witness", d, port, "allow") for d in ("journal","vault") for port in PORTS]
                checks += [(s, "sentinel", p, e) for s in CLIENTS for p, e in ((8090,"allow"),(8091,"deny"))]
                tam["relations"] = [dict(id=str(i),source=s,destination=d,port=p,protocol="TCP",expected=e)
                                    for i,(s,d,p,e) in enumerate(checks)]
                for stage in ("before", "after"):
                    self.assertEqual(model(f[stage]["items"],tam),{r["id"]:r["expected"] for r in tam["relations"]})

    def test_static_evidence(self):
        from scripts.ledger_npguard import ROOT, read
        result = read(ROOT / "research-design/ledger-npguard.json")
        self.assertFalse(result["runtimeExecuted"])
        self.assertEqual(len(result["results"]), 4)
        for case, data in generate():
            self.assertEqual(result["results"][case + "-before"]["predicted"], {})
            expected = {"ledger/" + k: v for k, v in data["static_labels"].items() if v != "match"}
            self.assertEqual(result["results"][case + "-after"]["predicted"], expected)
