import unittest
from solution import top_k_frequent


class TestTopKFrequent(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(
            top_k_frequent(["b", "a", "a", "c", "a", "b"], 2),
            ["a", "b"],
        )

    def test_numbers(self):
        self.assertEqual(top_k_frequent([1, 2, 2, 3, 3, 3], 2), [3, 2])

    def test_tie_break(self):
        self.assertEqual(
            top_k_frequent([10, 20, 20, 30, 30, 30, 40, 40], 3),
            [30, 20, 40],
        )


if __name__ == "__main__":
    unittest.main()
