import json
import tempfile
import unittest
from pathlib import Path

from scripts.replay_medium_fragments import match_cases


class MatchedCases(unittest.TestCase):
    def test_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp) / name for name in ("small", "medium")]
            for n, root in enumerate(roots):
                root.mkdir()
                (root / "order.json").write_text("{}")
                docs = [{"kind": "Deployment", "spec": {"replicas": 3 ** n}} for _ in range(14)]
                (root / "after.json").write_text(json.dumps(docs))
                for strategy in ("full-matrix", "change-aware"):
                    for app in ("teastore", "online-boutique"):
                        p = root / strategy / app
                        p.mkdir(parents=True)
                        (p / "tam.json").write_text("{}")
                        (p / "evidence.json").write_text('{"effectiveConfig": {}}')
            self.assertEqual(match_cases(*roots), {})
            (p / "tam.json").write_text('{"modified": true}')
            with self.assertRaisesRegex(ValueError, "Different TAM"):
                match_cases(*roots)
            docs[0]["spec"]["other"] = "unexpected"
            (root / "after.json").write_text(json.dumps(docs))
            with self.assertRaisesRegex(ValueError, "beyond scaling"):
                match_cases(*roots)
            (root / "order.json").write_text('{"round": 2}')
            with self.assertRaisesRegex(ValueError, "Different order"):
                match_cases(*roots)
