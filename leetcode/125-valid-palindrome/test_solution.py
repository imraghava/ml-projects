"""Tests for 125. Valid Palindrome. Run: python3 test_solution.py"""

import random
import string

from solution import is_palindrome


def reference(s: str) -> bool:
    kept = [c.lower() for c in s if c.isascii() and c.isalnum()]
    return kept == kept[::-1]


def main() -> None:
    # LeetCode's three examples
    assert is_palindrome("A man, a plan, a canal: Panama") is True
    assert is_palindrome("race a car") is False
    assert is_palindrome(" ") is True
    # edge cases
    assert is_palindrome("") is True
    assert is_palindrome("a") is True
    assert is_palindrome(".,") is True
    assert is_palindrome("0P") is False  # digits count, and '0' is not 'p'
    assert is_palindrome("ab_a") is True  # underscore is skipped
    assert is_palindrome("No 'x' in Nixon") is True
    assert is_palindrome("12321") is True and is_palindrome("1231") is False
    assert is_palindrome("é,a,é") is True  # only ASCII letters and digits count, as in LeetCode
    # random strings against the filter-and-reverse answer
    rng = random.Random(125)
    alphabet = "abAB01 ,.:'"
    for _ in range(5000):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 12)))
        if rng.random() < 0.5:
            s = s + s[::-1].swapcase()
        assert is_palindrome(s) == reference(s), s
    # 200,000 characters
    half = "".join(rng.choice(string.ascii_letters + string.digits) for _ in range(100_000))
    assert is_palindrome(half + half[::-1].upper()) is True
    print("125 valid palindrome: all tests passed")


if __name__ == "__main__":
    main()
