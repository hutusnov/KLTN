from pathlib import Path
from copy import deepcopy
from unittest import TestCase, main
from tempfile import TemporaryDirectory
import hashlib
import json
import yaml
import paired as p


HERE=Path(__file__).resolve().parent
RAW=HERE/"trial"


class Checks(TestCase):
    def setUp(self):
        self.policy=p.read(RAW/"tea-rule.json")["after"]

    def test_bytes(self):
        expected=p.read(HERE/"scores.json")["sha256"]
        self.assertEqual(expected,{f.relative_to(RAW).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
                                   for f in RAW.rglob("*") if f.is_file()})

    def test_yaml_and_response(self):
        for case in ("tea","catalog"):
            with self.subTest(case=case):
                sub=RAW/case
                response=json.loads(p.read(sub/"raw-response.json")["message"]["content"])
                self.assertEqual(response,p.read(sub/"response.json"))
                self.assertEqual([response["policy"]],list(yaml.safe_load_all((sub/"candidate.yaml").read_bytes())))
                self.assertEqual(response["policy"],p.read(sub/"proposal.json")["after"])
                self.assertEqual(p.read(sub/"generation.json")["runtimeExecuted"],False)

    def test_no_overwrite(self):
        with TemporaryDirectory() as td:
            path=Path(td)/"result"
            p.write(path,{})
            with self.assertRaises(FileExistsError):
                p.write(path,{"different":1})

    def test_plan(self):
        p.check_plan(RAW)
        plan=p.read(RAW/"plan.json")
        plan["options"]["seed"]+=1
        with TemporaryDirectory() as td:
            p.write(Path(td)/"plan.json",plan)
            with self.assertRaises(ValueError):
                p.check_plan(Path(td))

    def test_grouping(self):
        alt=deepcopy(self.policy)
        rows=alt["spec"]["ingress"]
        rows[0]["from"].extend(rows.pop()["from"])
        self.assertIsNotNone(p.expand(alt))
        self.assertEqual(p.expand(self.policy),p.expand(alt))
        rows[0]["ports"][0]["port"]+=1
        self.assertNotEqual(p.expand(self.policy),p.expand(alt))

    def test_unsupported(self):
        for key in ("ports","from"):
            alt=deepcopy(self.policy)
            del alt["spec"]["ingress"][0][key]
            self.assertIsNone(p.expand(alt))


if __name__=="__main__":
    main()
