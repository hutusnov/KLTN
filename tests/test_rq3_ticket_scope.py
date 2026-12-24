import unittest

from scripts.rq3_ticket_scope import DOCS, link, read
from scripts.run_ticket_slice import inputs


class TicketScopeTests(unittest.TestCase):
    def test_distinct_runs_same_candidate(self):
        trial = dict(case="demo", patchSha256="p", oamSha256="new")
        row = dict(case="demo", candidateSha256="p", oamSha256="old")
        proposal = dict(tamSha256="t", beforeSha256="b", afterSha256="p",
                        targetRelationId="r", targetClassification="under-permission")
        self.assertEqual(link(row, proposal, trial, proposal), "new")
        for k in proposal:
            with self.assertRaises(ValueError):
                link(row, proposal, trial, dict(proposal, **{k: "different"}))
        with self.assertRaises(ValueError):
            link(row, proposal, dict(trial, oamSha256="old"), proposal)

    def test_price_scope(self):
        small, wide = [inputs(c) for c in ("price-peer", "price-wide")]
        def policy(f):
            p, = [x for x in f["after"]["items"] if x["metadata"]["name"] == "app-ts-price-service"]
            return p
        self.assertEqual(policy(small), policy(wide))
        self.assertNotIn("r014", {r["id"] for r in small["tam"]["relations"]})
        self.assertIn("r014", {r["id"] for r in wide["tam"]["relations"]})
        rows = read(DOCS / "rq3-ticket-scope.json")["cases"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(sum(bool(r["separateKindOam"]) for r in rows.values()), 4)
        self.assertEqual([k for k,v in rows.items() if v["predictedAfter"]], ["price-peer"])
        self.assertEqual(rows["price-peer"]["predictedAfter"], {"r014": "under-permission"})
        self.assertEqual(rows["price-peer"]["predictedBefore"]["r014"], "under-permission")
        self.assertTrue(all(not r["permissions"]["newMissing"] and not r["permissions"]["newExtra"]
                            for r in rows.values()))
