// 128. Longest Consecutive Sequence: the length of the longest run of consecutive integers in an unsorted array,
// in O(n) time.
#pragma once
#include <unordered_set>
#include <vector>

class Solution {
public:
    int longestConsecutive(const std::vector<int>& nums) {
        // long long, so x - 1 and x + 1 can't overflow at the ends of int
        std::unordered_set<long long> seen(nums.begin(), nums.end());
        int best = 0;
        for (long long x : seen) {
            if (seen.count(x - 1)) continue;  // x is not the start of a run
            int len = 1;
            while (seen.count(x + len)) len++;
            if (len > best) best = len;
        }
        return best;
    }
};
