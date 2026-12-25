# 49. Group Anagrams, in R.
# Two words are anagrams exactly when their sorted letters are the same, so the sorted letters are the key of a
# hash map (an R environment) from key to the words that share it.
group_anagrams <- function(strs) {
  groups <- new.env(hash = TRUE)
  order_seen <- character(0)
  for (s in strs) {
    key <- paste(sort(strsplit(s, "", fixed = TRUE)[[1]], method = "radix"), collapse = "")
    key <- paste0("k", key) # "" is not a valid name, and keys like "if" would be fine but this keeps them uniform
    if (is.null(groups[[key]])) {
      groups[[key]] <- s
      order_seen <- c(order_seen, key)
    } else {
      groups[[key]] <- c(groups[[key]], s)
    }
  }
  unname(lapply(order_seen, function(k) groups[[k]]))
}
