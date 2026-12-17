import unittest
from solution import merge_intervals


class TestMergeIntervals(unittest.TestCase):
    def test_overlapping(self):
        self.assertEqual(
            merge_intervals([[1, 3], [2, 6], [8, 10]]),
            [[1, 6], [8, 10]],
        )

    def test_unsorted_overlap(self):
        self.assertEqual(merge_intervals([[1, 4], [0, 2]]), [[0, 4]])

    def test_partial_overlap(self):
        self.assertEqual(merge_intervals([[1, 4], [3, 5]]), [[1, 5]])


if __name__ == "__main__":
    unittest.main()
