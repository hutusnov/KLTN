import tempfile
import unittest
from pathlib import Path

from scripts.summarize_s2 import bounded_prefix


class BoundaryTests(unittest.TestCase):
    def test_only_a_clean_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "out"
            rows = [dict(index=i, round=1) for i in range(2)]
            folder = root / "case01"
            folder.mkdir(parents=True)
            (root / "block.json").write_text('{"start": 100}')
            (folder / "budget-stop").write_text("101")
            (root / "case00").mkdir()
            with self.assertRaisesRegex(ValueError, "Missing verified"):
                bounded_prefix(root, rows)
            (root / "case00/verified.json").touch()
            log = root.parent / "run.log"
            log.write_text("Timeout")
            with self.assertRaisesRegex(ValueError, "exit evidence"):
                bounded_prefix(root, rows)
            log.write_text("FileExistsError: [Errno 17] File exists: 'out/case01'")
            self.assertEqual(bounded_prefix(root, rows)[0], rows[:1])
            (folder / "order.json").touch()
            with self.assertRaisesRegex(ValueError, "trial started"):
                bounded_prefix(root, rows)
