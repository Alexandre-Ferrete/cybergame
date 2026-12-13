import unittest

from cyberjogo import grading
from cyberjogo.model import Exercise


class TestGrade(unittest.TestCase):
    def test_choice(self):
        ex = Exercise("choice", "?", options=("a", "b"), answer=1)
        self.assertTrue(grading.grade(ex, 1))
        self.assertFalse(grading.grade(ex, 0))

    def test_truefalse(self):
        ex = Exercise("truefalse", "?", answer=False)
        self.assertTrue(grading.grade(ex, False))
        self.assertFalse(grading.grade(ex, True))

    def test_short_ignores_case_and_spaces(self):
        ex = Exercise("short", "?", answers=("MAC address",))
        self.assertTrue(grading.grade(ex, "  mac   ADDRESS "))
        self.assertFalse(grading.grade(ex, "IP address"))

    def test_order(self):
        ex = Exercise("order", "?", items=("a", "b", "c"))
        self.assertTrue(grading.grade(ex, ("a", "b", "c")))
        self.assertFalse(grading.grade(ex, ("b", "a", "c")))


class TestParseOrder(unittest.TestCase):
    def test_maps_positions_to_items(self):
        self.assertEqual(grading.parse_order("3 1 2", ("x", "y", "z")), ("z", "x", "y"))

    def test_accepts_commas(self):
        self.assertEqual(grading.parse_order("2,1", ("x", "y")), ("y", "x"))

    def test_rejects_invalid(self):
        for text in ("1 1 2", "1 2", "1 2 4", "a b c", ""):
            with self.subTest(text=text):
                self.assertIsNone(grading.parse_order(text, ("x", "y", "z")))


class TestStars(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(grading.stars(0.69), 0)
        self.assertEqual(grading.stars(0.70), 1)
        self.assertEqual(grading.stars(0.89), 1)
        self.assertEqual(grading.stars(0.90), 2)
        self.assertEqual(grading.stars(1.0), 2)

    def test_ratio_of_empty_lesson(self):
        self.assertEqual(grading.ratio(0, 0), 0.0)
