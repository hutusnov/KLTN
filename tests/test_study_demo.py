import unittest

from scripts.study_demo import compact


class DemoTests(unittest.TestCase):
    def test_unmeasured_is_not_match_and_pod_details_are_omitted(self):
        row = dict(relationId="r1", source="client", destination="api", port=8080,
                   expected="deny", classification="untested", probes=[])
        self.assertEqual(compact({"relations": [row]})["r1"][-2:], ["untested", 0])
        row.update(classification="over-permission", probes=[{"uid": "private"}])
        self.assertEqual(compact({"relations": [row]}),
                         {"r1": ["client", "api", 8080, "deny", "over-permission", 1]})

    def test_partial_archive_digest_before_extraction(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.study_demo import partial_views

        with TemporaryDirectory() as folder:
            for layout in ("single", "split"):
                (Path(folder) / f"NetPolGuard-RQ2-retry-{layout}-50493697089-1.zip").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Partial archive"):
                partial_views(Path(folder))

    def test_revision_archive_digest_before_extraction(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.study_demo import revision_views

        with TemporaryDirectory() as folder:
            for layout in ("single", "split"):
                (Path(folder) / f"NetPolGuard-Intent-retry-{layout}-50509485882-1.zip").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Revision archive"):
                revision_views(Path(folder))
