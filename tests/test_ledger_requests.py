import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from scripts import ledger_requests as mod


class RequestExport(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / "raw.zip"
        self.dest = Path(tmp.name) / "out.zip"
        self.pins = {}
        with ZipFile(self.source, "w") as archive:
            for index, case in enumerate(mod.CASES):
                objects = dict(request={"id": index}, tam={}, policy={}, oam={})
                self.pins[case] = dict(target=index, inputs={k: mod.digest(v) for k,v in objects.items()})
                for key, item in dict(objects, baseline="excluded", proposal="excluded").items():
                    archive.writestr(f"inputs/{case}/{key}.json", json.dumps(item))

    def run_export(self):
        with patch.object(mod, "read", return_value={"cases":self.pins}), patch.object(
                mod, "model_request", side_effect=lambda t,o,p,r: {"id":r}):
            mod.export(self.source,self.dest)

    def test_only_requests(self):
        self.run_export()
        with ZipFile(self.dest) as result:
            self.assertEqual(len(result.namelist()), 2)
            for name in result.namelist():
                self.assertRegex(name, r"^[a-f0-9]{16}\.json$")
                self.assertEqual(set(json.loads(result.read(name))), {"id"})
        with self.assertRaises(FileExistsError):
            self.run_export()

    def test_reject_mismatched_oam_before_export(self):
        self.pins[mod.CASES[-1]]["inputs"]["oam"] = "changed"
        with self.assertRaisesRegex(ValueError, "Changed input"):
            self.run_export()
        self.assertFalse(self.dest.exists())

    def test_reject_inconsistent_target(self):
        self.pins[mod.CASES[0]]["target"] = 3
        with self.assertRaisesRegex(ValueError, "Request differs"):
            self.run_export()
        self.assertFalse(self.dest.exists())
