from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.run_relay import prepare


class Relay(unittest.TestCase):
    def test_isolated_changes(self):
        with TemporaryDirectory() as tmp:
            for case, rid, label in [("extra-peer", "link-08", "over-permission"),
                                     ("lost-port", "link-06", "under-permission")]:
                files, seq = prepare(case, Path(tmp) / case)
                self.assertEqual({k: v for k, v in files["static_labels"].items() if v != "match"}, {rid: label})
                self.assertEqual(len(files["tam"]["relations"]), 9)
                self.assertEqual(set(files["plan"]["selected"]), set(files["static_labels"]))
                self.assertEqual([s["stage"] for s in seq], ["open", "baseline", "reference", "selected", "restore"])
                self.assertEqual(seq[2]["snapshot"], seq[3]["snapshot"])
                self.assertEqual(seq[-1]["snapshot"], "before")
