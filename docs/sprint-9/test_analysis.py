import unittest
from pathlib import Path
import json
from unittest.mock import patch
import analyze as a


class Replay(unittest.TestCase):
    def test_saved(self):
        self.assertEqual(a.analyze(),json.loads(Path(__file__).with_name("metrics-01.json").read_bytes()))

    def test_missing_is_not_negative(self):
        row=dict.fromkeys(a.FIELDS,0)
        row.update(untested=48)
        r=a.stats([row])
        self.assertEqual(r["tn"],0)
        for k in ("precision","recallObserved","f1Observed","fprObserved"):
            self.assertIsNone(r[k])

    def test_ratio(self):
        row=dict(tp=1,fp=2,fn=3,tn=4,wrongDirection=0,over=1,under=2,untested=38)
        r=a.stats([row])
        self.assertEqual(r["precision"],1/3)
        self.assertEqual(r["recallObserved"],1/4)
        self.assertEqual(r["f1Observed"],2/7)
        self.assertEqual(r["fprObserved"],2/6)

    def test_missing_pair(self):
        original=Path.read_text
        def changed(p,*args,**kwargs):
            s=original(p,*args,**kwargs)
            if p.parent.name=="ec2-180":
                return "\n".join(s.splitlines()[:-1])
            return s
        with patch.object(Path,"read_text",changed),self.assertRaisesRegex(ValueError,"schedule"):
            a.analyze()

    def test_bad_time(self):
        with self.assertRaises(ValueError):
            a.timing([(2,1,0,2)])


if __name__=="__main__":
    unittest.main()
