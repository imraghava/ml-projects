# Simulated gift groups, for training and testing the count estimator and for the fairness test.
# There is no public dataset of real Secret Santa rule lists, so these are made up from the rules people
# actually use: couples, households, "not the same person as last year", a few one-off requests, and now and then
# a heavily constrained group. Groups with no valid draw are drawn again.

sim_group <- function(n) {
  repeat {
    from <- integer(0)
    to <- integer(0)
    add <- function(a, b) { from <<- c(from, a); to <<- c(to, b) }
    people <- sample.int(n)
    pos <- 1L
    # households of 3-4 (everyone in one can't draw the others)
    if (n >= 8 && runif(1) < 0.35) {
      for (h in seq_len(sample(1:2, 1))) {
        size <- sample(3:4, 1)
        if (pos + size - 1L > n) break
        hh <- people[pos:(pos + size - 1L)]
        pos <- pos + size
        for (a in hh) for (b in hh) if (a != b) add(a, b)
      }
    }
    # couples (they can't draw each other)
    share <- runif(1, 0, 0.8)
    while (pos + 1L <= n && runif(1) < share) {
      add(people[pos], people[pos + 1L]); add(people[pos + 1L], people[pos])
      pos <- pos + 2L
    }
    # not the same as last year (one-way)
    if (runif(1) < 0.5) {
      last <- sample.int(n)
      while (any(last == seq_len(n))) last <- sample.int(n)
      for (i in seq_len(n)) if (runif(1) < 0.9) add(i, last[i])
    }
    # one-off requests (one-way)
    for (r in seq_len(rpois(1, n * runif(1, 0, 0.4)))) {
      ab <- sample.int(n, 2L)
      add(ab[1], ab[2])
    }
    # sometimes a heavily constrained group
    if (runif(1) < 0.15) {
      dens <- runif(1, 0.2, 0.5)
      for (i in seq_len(n)) for (j in seq_len(n)) if (i != j && runif(1) < dens) add(i, j)
    }
    A <- allowed_matrix(n, from, to)
    if (max_matching(A)$size == n) return(A)
  }
}
