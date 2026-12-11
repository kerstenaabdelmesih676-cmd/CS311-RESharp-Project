import unittest
from resharp_matcher import DerivativeMatcher, fullmatch


class DerivativeMatcherTests(unittest.TestCase):
    def test_paper_presentation_example(self):
        self.assertTrue(fullmatch("a(b|c)*d", "abccd"))
        self.assertTrue(fullmatch("a(b|c)*d", "ad"))
        self.assertFalse(fullmatch("a(b|c)*d", "abce"))

    def test_concatenation_and_repetition(self):
        self.assertTrue(fullmatch("ab+c", "abbc"))
        self.assertFalse(fullmatch("ab+c", "ac"))
        self.assertTrue(fullmatch("ab?c", "ac"))
        self.assertTrue(fullmatch("ab?c", "abc"))

    def test_intersection(self):
        # Strings that are both a*b and ab*
        self.assertTrue(fullmatch("a*b&ab*", "ab"))
        self.assertFalse(fullmatch("a*b&ab*", "aab"))
        self.assertFalse(fullmatch("a*b&ab*", "abb"))

    def test_complement(self):
        # Complement of the single literal "a" over the character universe.
        self.assertTrue(fullmatch("~a", "b"))
        self.assertFalse(fullmatch("~a", "a"))
        self.assertTrue(fullmatch("~a", ""))

    def test_dot_and_escaping(self):
        self.assertTrue(fullmatch("a.c", "abc"))
        self.assertTrue(fullmatch(r"a\.c", "a.c"))

    def test_lazy_cache_reuses_transitions(self):
        matcher = DerivativeMatcher("a(b|c)*d")
        self.assertTrue(matcher.fullmatch("abccd"))
        before = matcher.stats()["cached_transitions"]
        self.assertTrue(matcher.fullmatch("abccd"))
        self.assertEqual(matcher.stats()["cached_transitions"], before)


if __name__ == "__main__":
    unittest.main()
