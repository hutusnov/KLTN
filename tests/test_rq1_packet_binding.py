from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from scripts.package_rq1_review import package
from scripts.rq1_packet_binding import packet, signature


class BindingTests(TestCase):
    def test_order_and_identity(self):
        a, b = [dict(kind="NetworkPolicy", metadata=dict(name="policy", namespace=n)) for n in ("one", "two")]
        self.assertEqual(signature([a, b]), signature([b, a]))
        self.assertNotEqual(signature([a]), signature([dict(a, spec={})]))
        with self.assertRaises(ValueError):
            signature([a, a])

    def test_browser_must_match_archive(self):
        with TemporaryDirectory() as temp:
            root = Path(temp) / "reviews"
            package(root)
            self.assertEqual(packet(root, "slot-1"), packet(root, "slot-2"))
            edited = root / "edited"
            edited.mkdir()
            with ZipFile(root / "slot-1.zip") as src, ZipFile(edited / "slot-1.zip", "x") as out:
                for name in src.namelist():
                    data = src.read(name)
                    if name == "teastore.html":
                        data = data.replace(b'"slot": "slot-1"', b'"slot": "slot-2"')
                    out.writestr(name, data)
            with self.assertRaisesRegex(ValueError, "Browser payload"):
                packet(edited, "slot-1")
