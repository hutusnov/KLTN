from unittest import TestCase
from scripts.verify_gemini import PINS, bind


class ResponsePin(TestCase):
    def test_case_binding(self):
        self.assertEqual(len(set(v["response"] for v in PINS.values())), 4)
        self.assertEqual(PINS["lost-port"]["patch"], PINS["extra-peer"]["patch"])
        self.assertNotEqual(PINS["lost-port"]["target"], PINS["extra-peer"]["target"])
        for case in PINS:
            with self.assertRaisesRegex(ValueError, "Response"):
                bind(case, {"modelVersion": "gemini-3.1-flash-lite"})
