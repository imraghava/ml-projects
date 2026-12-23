// 242. Valid Anagram: https://leetcode.com/problems/valid-anagram/
public class Solution
{
    // Count each letter up for s and down for t; an anagram leaves every count at zero.
    public bool IsAnagram(string s, string t)
    {
        if (s.Length != t.Length) return false;
        var count = new int[26];
        for (int i = 0; i < s.Length; i++)
        {
            count[s[i] - 'a']++;
            count[t[i] - 'a']--;
        }
        foreach (int c in count)
            if (c != 0) return false;
        return true;
    }

    // Follow-up (any Unicode characters): the same idea with a dictionary instead of a 26-slot array.
    public bool IsAnagramUnicode(string s, string t)
    {
        if (s.Length != t.Length) return false;
        var count = new Dictionary<int, int>();
        for (int i = 0; i < s.Length; )
        {
            int cp = char.ConvertToUtf32(s, i);
            count[cp] = count.GetValueOrDefault(cp) + 1;
            i += char.IsSurrogatePair(s, i) ? 2 : 1;
        }
        for (int i = 0; i < t.Length; )
        {
            int cp = char.ConvertToUtf32(t, i);
            int left = count.GetValueOrDefault(cp) - 1;
            if (left < 0) return false;
            count[cp] = left;
            i += char.IsSurrogatePair(t, i) ? 2 : 1;
        }
        return count.Values.All(v => v == 0);
    }
}
