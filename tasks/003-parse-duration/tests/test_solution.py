import unittest
from solution import parse_duration


class TestParseDuration(unittest.TestCase):
    def test_hours_and_minutes(self):
        self.assertEqual(parse_duration("1h30m"), 5400)

    def test_minutes_and_seconds(self):
        self.assertEqual(parse_duration("2m30s"), 150)

    def test_hours_only(self):
        self.assertEqual(parse_duration("1h"), 3600)


if __name__ == "__main__":
    unittest.main()
