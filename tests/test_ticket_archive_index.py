from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.ticket_archive_index import index, unpack


class TicketArchiveTests(unittest.TestCase):
    def test_distinguish_selection_and_drift(self):
        tam = dict(relations=[dict(id=k, expected="deny") for k in "abc"])
        rows = index(tam, [("run", list("abc"), list("ab"), {"a": "over-permission"})])
        self.assertEqual([r["selectedPairs"] for r in rows], [["run"], ["run"], []])
        self.assertEqual([r["driftPairs"] for r in rows], [["run"], [], []])

    def test_reject_inconsistent_pairs(self):
        tam = dict(relations=[dict(id="a", expected="allow")])
        pair = ("run", ["a"], ["a"], {})
        for cases in ([pair, pair], [("run", ["a"], [], {"a": "under-permission"})],
                      [("run", ["a"], ["a"], {"a": "over-permission"})]):
            with self.assertRaises((ValueError, RuntimeError, AssertionError)):
                index(tam, cases)

    def test_zip_guards(self):
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / "run.zip"
            with ZipFile(archive, "w") as f:
                f.writestr("../other.json", "{}")
            with self.assertRaisesRegex(Exception, "Archive mismatch"):
                unpack(archive, Path(tmp) / "out", "wrong")
            with self.assertRaisesRegex(Exception, "Archive paths"):
                unpack(archive, Path(tmp) / "out", sha256(archive.read_bytes()).hexdigest())
            self.assertFalse((Path(tmp) / "other.json").exists())
