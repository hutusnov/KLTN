import unittest

from scripts.s2_matched_round import slots


class MatchedRoundTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(index=i, key=str(i), round=1) for i in range(18)]

    def test_reordered(self):
        self.assertEqual(slots(self.rows[::-1])[0], self.rows[0])

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            slots(self.rows[:-1])

    def test_invalid_case(self):
        for field, value in (("index", 1), ("index", 18), ("key", "1"), ("round", 2)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                slots([dict(self.rows[0], **{field: value}), *self.rows[1:]])
