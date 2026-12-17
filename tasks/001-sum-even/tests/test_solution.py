import unittest
from solution import sum_even


class TestSumEven(unittest.TestCase):
    def test_mixed_numbers(self):
        self.assertEqual(sum_even([1, 2, 3, 4]), 6)

    def test_negative_even(self):
        self.assertEqual(sum_even([-2, 3, 4]), 2)

    def test_all_odd(self):
        self.assertEqual(sum_even([1, 3, 5, 7]), 0)


if __name__ == "__main__":
    unittest.main()
