# Tests for 49. Group Anagrams:  Rscript test_solution.R   (or with webR: see README)
source("solution.R")
canon <- function(groups) sort(vapply(groups, function(g) paste(sort(g), collapse = ","), ""))
check <- function(strs, want, label) {
  got <- canon(group_anagrams(strs))
  if (!identical(got, canon(want))) stop(sprintf("%s: got %s", label, paste(got, collapse = " | ")))
  cat("  ok:", label, "\n")
}
check(c("eat", "tea", "tan", "ate", "nat", "bat"), list(c("bat"), c("nat", "tan"), c("ate", "eat", "tea")), "example 1")
check(c(""), list(c("")), "example 2: one empty string")
check(c("a"), list(c("a")), "example 3: one letter")
check(c("", ""), list(c("", "")), "two empty strings group together")
check(c("ab", "ba", "abc", "cab", "bca", "a"), list(c("ab", "ba"), c("abc", "cab", "bca"), c("a")), "different lengths never mix")
check(c("aab", "aba", "abb"), list(c("aab", "aba"), c("abb")), "same letters, different counts")
check(c("if", "fi", "for"), list(c("if", "fi"), c("for")), "words that are R keywords")

# 300 random lists against a brute-force grouping (compare every pair of words by their letter counts)
set.seed(49)
brute <- function(strs) {
  key <- vapply(strs, function(s) paste(table(factor(strsplit(s, "")[[1]], levels = letters)), collapse = "."), "")
  unname(split(strs, factor(key, levels = unique(key))))
}
for (t in 1:300) {
  words <- vapply(seq_len(sample(1:30, 1)), function(i) paste(sample(c("a", "b", "c", "d"), sample(0:4, 1), TRUE), collapse = ""), "")
  if (!identical(canon(group_anagrams(words)), canon(brute(words)))) stop(sprintf("random case %d", t))
}
cat("  ok: 300 random lists match brute force\n")

# the largest input: 10^4 words of up to 100 letters
big <- vapply(1:10000, function(i) paste(sample(letters, sample(1:100, 1), TRUE), collapse = ""), "")
big[5001:10000] <- vapply(big[1:5000], function(s) paste(rev(strsplit(s, "")[[1]]), collapse = ""), "")
t0 <- proc.time()[3]
g <- group_anagrams(big)
stopifnot(sum(lengths(g)) == 10000, length(g) <= 5000)
cat(sprintf("  ok: 10,000 words in %.2f s\n", proc.time()[3] - t0))
cat("all tests passed\n")
