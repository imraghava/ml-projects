// g++ -std=c++17 -O2 -Wall -o /tmp/t128 test_solution.cpp && /tmp/t128
#include <algorithm>
#include <cstdio>
#include <random>
#include <set>

#include "solution.hpp"

static int failures = 0, passed = 0;
static void check(const std::vector<int>& nums, int want, const char* what) {
    int got = Solution().longestConsecutive(nums);
    if (got == want) passed++;
    else { failures++; std::printf("FAIL %s: got %d, want %d\n", what, got, want); }
}

// brute force: sort the distinct values and count runs
static int brute(std::vector<int> v) {
    std::set<long long> s(v.begin(), v.end());
    int best = 0, run = 0;
    long long prev = 0;
    bool first = true;
    for (long long x : s) {
        run = (!first && x == prev + 1) ? run + 1 : 1;
        best = std::max(best, run);
        prev = x;
        first = false;
    }
    return best;
}

int main() {
    check({100, 4, 200, 1, 3, 2}, 4, "LeetCode example 1");
    check({0, 3, 7, 2, 5, 8, 4, 6, 0, 1}, 9, "LeetCode example 2");
    check({1, 0, 1, 2}, 3, "LeetCode example 3 (duplicates)");
    check({}, 0, "empty");
    check({5}, 1, "one number");
    check({-3, -1, -2, 9, 10}, 3, "negative numbers");
    check({2147483647, 2147483646, -2147483647 - 1, -2147483647}, 2, "ends of int, no overflow");
    std::mt19937 rng(128);
    for (int t = 0; t < 500; t++) {
        std::vector<int> v(rng() % 60);
        for (int& x : v) x = (int)(rng() % 80) - 40;
        int want = brute(v);
        check(v, want, "random");
    }
    std::vector<int> big(100000);
    for (int i = 0; i < 100000; i++) big[i] = (i * 7919) % 100000;  // a shuffle of 0..99999
    check(big, 100000, "100,000 numbers in one run");
    std::printf("%d passed, %d failed\n", passed, failures);
    return failures ? 1 : 0;
}
