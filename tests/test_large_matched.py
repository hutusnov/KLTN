from scripts.large_matched import compare,reference
from scripts.run_ledger import ROOT,read
import unittest


class Matched(unittest.TestCase):
    def test_same_order_required(self):
        pairs=read(ROOT/"docs/experiments/large25-summary.json")["pairs"]
        tables=reference()
        result=compare(pairs,tables)
        self.assertEqual(result["timeReductionPctAndAttempts"]["large"]["fullAttempts"],2896)
        for profile in ("small","medium"):
            copy=reference()
            copy[profile][1,0]["first"]="change-aware"
            with self.assertRaisesRegex(ValueError,"Order"):
                compare(pairs,copy)

    def test_planned_subset(self):
        tables=reference()
        for s in read(ROOT/"docs/experiments/large-reduced.json")["series"]:
            for records in tables.values():
                r=records[s["round"],s["index"]]
                self.assertEqual((r["case"],r["first"]),(s["key"],s["order"][0]))


class BootMetadata(unittest.TestCase):
    def test_memory_only(self):
        from scripts.large_matched import verify_environments
        from copy import deepcopy
        env = read(ROOT / "docs/experiments/large25-summary.json")["environment"]
        other = deepcopy(env)
        other["capacity"]["memory"] = "64771456Ki"
        verify_environments([env, other])
        for key, value in (("cpu", "8"), ("pods", "150"), ("memory", "64775456Ki"), ("memory", "64Gi")):
            changed = deepcopy(other)
            changed["capacity"][key] = value
            with self.assertRaises(ValueError):
                verify_environments([env, changed])
