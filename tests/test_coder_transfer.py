import unittest
from scripts.coder_transfer import NAME, payload, evaluate
from scripts.relay_holdout import generate


class CodeModel(unittest.TestCase):
    def test_no_retrieval(self):
        for _, files in generate():
            data = dict(request={"target": "x"}, policy=files["after"]["items"][-1])
            body = payload(data)
            self.assertNotIn("think", body)
            self.assertEqual(body["model"], NAME)
            self.assertEqual(body["messages"][-1]["content"], '{"target": "x"}')
            self.assertEqual(body["options"]["num_ctx"], 4096)

    def test_truncated_response(self):
        result = evaluate(dict(model=NAME, done=False, message=dict(content="[")), {}, {}, [])
        self.assertFalse(result["passed"])
        self.assertIsNone(result["runtimeVerified"])
        self.assertIn("error", result)
