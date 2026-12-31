"""125. Valid Palindrome: two pointers from both ends, skipping anything that isn't a letter or a digit."""


def is_palindrome(s: str) -> bool:
    i, j = 0, len(s) - 1
    while i < j:
        if not s[i].isascii() or not s[i].isalnum():
            i += 1
        elif not s[j].isascii() or not s[j].isalnum():
            j -= 1
        elif s[i].lower() != s[j].lower():
            return False
        else:
            i += 1
            j -= 1
    return True
