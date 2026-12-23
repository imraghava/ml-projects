// Tests: the LeetCode examples, edge cases, the largest input, and random strings checked against sorting.
var sol = new Solution();
int failed = 0, run = 0;
void Check(bool got, bool want, string name)
{
    run++;
    if (got != want) { failed++; Console.WriteLine($"FAIL {name}: got {got}, want {want}"); }
}

Check(sol.IsAnagram("anagram", "nagaram"), true, "example 1");
Check(sol.IsAnagram("rat", "car"), false, "example 2");
Check(sol.IsAnagram("a", "a"), true, "single letter");
Check(sol.IsAnagram("a", "b"), false, "single different");
Check(sol.IsAnagram("ab", "a"), false, "different lengths");
Check(sol.IsAnagram("aacc", "ccac"), false, "same letters, different counts");
string big = new string('z', 50_000);
Check(sol.IsAnagram(big, big), true, "largest input (5 * 10^4)");
Check(sol.IsAnagramUnicode("café", "éfac"), true, "unicode follow-up");
Check(sol.IsAnagramUnicode("🙂a", "a🙂"), true, "surrogate pairs");
Check(sol.IsAnagramUnicode("🙂a", "a🙃"), false, "different emoji");

var rng = new Random(242);
for (int k = 0; k < 500; k++)
{
    int n = rng.Next(1, 30);
    var a = new char[n];
    for (int i = 0; i < n; i++) a[i] = (char)('a' + rng.Next(4));
    var b = rng.Next(2) == 0 ? a.OrderBy(_ => rng.Next()).ToArray() : Enumerable.Range(0, n).Select(_ => (char)('a' + rng.Next(4))).ToArray();
    bool want = new string(a.OrderBy(c => c).ToArray()) == new string(b.OrderBy(c => c).ToArray());
    Check(sol.IsAnagram(new string(a), new string(b)), want, $"random {k}");
    Check(sol.IsAnagramUnicode(new string(a), new string(b)), want, $"random unicode {k}");
}

Console.WriteLine($"{run - failed} of {run} checks passed");
return failed == 0 ? 0 : 1;
