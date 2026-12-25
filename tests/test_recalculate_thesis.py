import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from scripts.recalculate_thesis import FILES, calculate

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/experiments"


class ThesisReplay(unittest.TestCase):

    def test_ci_timing(self):
        from scripts.recalculate_thesis import ticket_ci
        jobs = json.loads((DATA / "ticket-ci-jobs.json").read_bytes())
        data = json.loads((DATA / "ticket-ci-stages.json").read_bytes())
        self.assertEqual(ticket_ci(jobs, data)["medianSeconds"]["job"], 573)
        with self.assertRaises(ValueError):
            ticket_ci(jobs[:-1] + jobs[:1], data)
        row = next(iter(data["seconds"].values()))
        with self.assertRaisesRegex(ValueError, "CI timestamps"):
            row["cluster"] += 1
            ticket_ci(jobs, data)
        row["cluster"] -= 1
        with self.assertRaisesRegex(ValueError, "CI intervals"):
            row["gateProbe"] = row["gateCommand"] + 1
            ticket_ci(jobs, data)

    def test_thesis(self):
        result = calculate(DATA)
        self.assertEqual(result["RQ1"]["tp"], 160)
        self.assertEqual(result["S2"]["medium"]["hits"], 80)
        self.assertEqual(len(result["sequentialControls"]), 10)
        self.assertEqual(result["ticket"]["staticResidual"], {"price-peer": {"r014": "under-permission"}})

    def test_incomplete_pair_and_invalid_checksum(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in FILES:
                (root/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(DATA/name, root/name)
            sheet = root / "ec2-180/pairs.csv"
            sheet.write_bytes(b"".join(sheet.read_bytes().splitlines(keepends=True)[:-1]))
            with self.assertRaisesRegex(ValueError, "RQ1 scope"):
                calculate(root)
            (root/"sha256.json").write_text(json.dumps(dict.fromkeys(FILES, "0"*64)))
            cmd = [sys.executable, "-I", str(ROOT/"scripts/recalculate_thesis.py"), tmp]
            result = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(FILES[0].encode(), result.stderr)
            self.assertFalse(result.stdout)
    def test_balanced_ticket_rejects_reuse_and_time_change(self):
        from scripts.recalculate_thesis import balanced_ticket
        data = json.loads((DATA / "ticket-balanced.json").read_bytes())
        manifest = json.loads((DATA / "ticket-balanced-manifest.json").read_bytes())
        trials = next(iter(data.values()))["trials"]
        self.assertEqual(balanced_ticket(data, manifest)["scale-50"]["selected"]["commandPct"], 51.48)
        with self.assertRaisesRegex(ValueError, "Ticket manifest"):
            balanced_ticket(data, manifest[:-1])
        trials[0]["runIds"] = trials[1]["runIds"]
        with self.assertRaisesRegex(ValueError, "Ticket coverage"):
            balanced_ticket(data, manifest)
        trials[0]["stages"]["reference"]["seconds"] += 1
        with self.assertRaisesRegex(ValueError, "Ticket reduction"):
            balanced_ticket(data, manifest)

class SyntheticReplay(unittest.TestCase):
    def test_inconsistent_records(self):
        from scripts.recalculate_thesis import synthetic
        for name, change in [
            ("ledger-retrieval-wsl", lambda d: d["verification"]["stages"]["rollback"]["labels"].clear()),
            ("relay-verified", lambda d: d[0]["modes"].append("rule")),
            ("relay-local", lambda d: d["cases"]["lost-port"]["retrieval"].update(afterSha256="wrong")),
            ("coder-transfer", lambda d: d["cases"].pop("extra-peer")),
        ]:
            def read(file):
                data = json.loads((DATA / file).read_bytes())
                if file == name + ".json":
                    change(data)
                return data
            with self.subTest(name=name), self.assertRaises(ValueError):
                synthetic(read)

    def test_offline_archive(self):
        from scripts.package_replay import build
        from zipfile import ZipFile
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / "check.zip"
            build(archive)
            with self.assertRaises(FileExistsError):
                build(archive)
            with ZipFile(archive) as z:
                z.extractall(tmp)
            cmd = [sys.executable, "-I", "recalculate_thesis.py"]
            result = json.loads(subprocess.check_output(cmd, cwd=tmp))
            self.assertEqual(result, calculate(DATA))
            self.assertEqual(result["synthetic"]["relay"]["deployments"], 2)
            self.assertEqual(result["synthetic"]["ledger"]["retrieval"]["verifiedRuns"], 1)
            (Path(tmp) / "data/relay-local.json").write_bytes(b"{}")
            run = subprocess.run(cmd, cwd=tmp, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(b"relay-local.json", run.stderr)
