import json
import unittest
from unittest.mock import patch

from scripts.review_explanations import inspect, PINS


class Package:
    def __init__(self, explanation, expected):
        pin = PINS["extra-peer"]
        prefix = "trial/extra-peer-" + pin["patch"]
        text = json.dumps({"explanation": explanation})
        self.data = {
            "run/" + pin["key"] + ".response.json":
                {"candidates": [{"content": {"parts": [{"text": text}]}}]},
            prefix + "/verification.json":
                {"stages": {"baseline": {"labels": {f"link-{i:02}": "match" for i in range(1, 10)}}}},
            prefix + "/tam.json": {"relations": [
                dict(id=f"link-{i:02}", expected=expected, destination="relay",
                     source="viewer", port=7312) for i in range(1, 10)]},
        }
    def namelist(self):
        return list(self.data)

    def read(self, name):
        return json.dumps(self.data[name])


@patch("scripts.review_explanations.bind")
@patch("scripts.review_explanations.validate")
class ReviewTests(unittest.TestCase):
    def test_no_text(self, validate, bind):
        with self.assertRaisesRegex(ValueError, "Missing explanation"):
            inspect(Package(" ", "deny"), "extra-peer")

    def test_reversed_intent(self, validate, bind):
        with self.assertRaisesRegex(ValueError, "Expectation"):
            inspect(Package("proposal", "allow"), "extra-peer")
        bind.assert_called_once()
        validate.assert_called_once()
