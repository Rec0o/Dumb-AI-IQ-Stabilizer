import unittest
from solution import chunk_list


class TestChunkList(unittest.TestCase):
    def test_list_with_remainder(self):
        self.assertEqual(chunk_list([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])

    def test_string(self):
        self.assertEqual(chunk_list("abcdef", 2), ["ab", "cd", "ef"])

    def test_chunk_larger_than_items(self):
        self.assertEqual(chunk_list([1, 2], 5), [[1, 2]])


if __name__ == "__main__":
    unittest.main()
