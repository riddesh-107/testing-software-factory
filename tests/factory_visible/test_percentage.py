import unittest

from calc import percentage


class TestPercentage(unittest.TestCase):
    def test_percentage_basic(self):
        self.assertEqual(percentage(1, 4), 25.0)

    def test_percentage_rounding(self):
        self.assertEqual(percentage(1, 3), 33.33)

    def test_percentage_zero_part(self):
        self.assertEqual(percentage(0, 10), 0.0)

    def test_percentage_whole_equals_part(self):
        self.assertEqual(percentage(10, 10), 100.0)

    def test_percentage_zero_whole_raises_value_error(self):
        with self.assertRaises(ValueError) as cm:
            percentage(1, 0)
        self.assertEqual(str(cm.exception), "whole must not be zero")

    def test_percentage_both_zero_raises_value_error(self):
        with self.assertRaises(ValueError) as cm:
            percentage(0, 0)
        self.assertEqual(str(cm.exception), "whole must not be zero")
