# Secret Santa Matcher: the core, in base R (no packages), so the same file runs in native R and in webR.
#
# A draw is an assignment: giver i gives to recipient to[i], every person gives once and receives once,
# nobody gets themselves, and no excluded pair ("Asha & Ben" are a couple, "Cara -> Dev" was last year).
# The allowed pairs form an n x n TRUE/FALSE matrix A; a valid draw is a perfect matching in it.
#
#   allowed_matrix()   names + exclusions -> A
#   max_matching()     is a draw possible at all? (augmenting paths)
#   hall_blocker()     if not, which people are stuck, in plain words (Hall's theorem)
#   count_draws()      exact number of valid draws (dynamic programming over subsets, n <= EXACT_MAX)
#   draw_exact()       one draw, exactly uniform among all valid draws (same DP, sampled backwards)
#   pair_chances()     exact chance that each giver gets each recipient (forward-backward DP)
#   draw_hat()         the paper-hat method people use at parties (the baseline: valid, but not fair)
#   draw_large()       n > EXACT_MAX: rejection sampling (uniform) or a swap Markov chain; picked with the
#                      learned estimate of how many random shuffles are valid (see features.R, trained.R)

EXACT_MAX <- 18L
MAX_PEOPLE <- 60L

# ---- input --------------------------------------------------------------------------------------------

clean_names <- function(txt) {
  x <- trimws(unlist(strsplit(txt, "[\n,;]+")))
  x[nzchar(x)]
}

# Rules, one per line:  "Asha & Ben" (they can't draw each other),  "Cara -> Dev" (Cara can't give to Dev).
parse_rules <- function(txt, names) {
  lines <- trimws(unlist(strsplit(txt, "\n")))
  lines <- lines[nzchar(lines)]
  from <- integer(0)
  to <- integer(0)
  bad <- character(0)
  key <- tolower(names)
  for (ln in lines) {
    if (grepl("->|>", ln)) {
      p <- trimws(strsplit(ln, "->|>")[[1]])
      both <- FALSE
    } else if (grepl("&|\\+|<->", ln) || grepl("\\band\\b", ln, ignore.case = TRUE)) {
      p <- trimws(strsplit(ln, "(?i)<->|&|\\+|\\band\\b", perl = TRUE)[[1]])
      both <- TRUE
    } else {
      bad <- c(bad, ln)
      next
    }
    p <- p[nzchar(p)]
    idx <- match(tolower(p), key)
    if (length(p) < 2 || anyNA(idx)) {
      bad <- c(bad, ln)
      next
    }
    if (both) {
      # "A & B & C" is a household: nobody draws anyone else in it
      for (a in idx) for (b in idx) if (a != b) { from <- c(from, a); to <- c(to, b) }
    } else {
      if (length(idx) != 2) { bad <- c(bad, ln); next }
      from <- c(from, idx[1])
      to <- c(to, idx[2])
    }
  }
  keep <- from != to
  list(from = from[keep], to = to[keep], bad = bad)
}

allowed_matrix <- function(n, from = integer(0), to = integer(0)) {
  A <- matrix(TRUE, n, n)
  diag(A) <- FALSE
  if (length(from)) A[cbind(from, to)] <- FALSE
  A
}

# ---- can it be done? ----------------------------------------------------------------------------------

# Kuhn's augmenting-path algorithm. Returns to[i] (0 if giver i is unmatched) and the matching size.
max_matching <- function(A) {
  n <- nrow(A)
  owner <- integer(n) # owner[v] = giver currently assigned to recipient v
  seen <- logical(n)
  aug <- function(u) {
    for (v in which(A[u, ])) {
      if (!seen[v]) {
        seen[v] <<- TRUE
        if (owner[v] == 0L || aug(owner[v])) {
          owner[v] <<- u
          return(TRUE)
        }
      }
    }
    FALSE
  }
  for (u in seq_len(n)) {
    seen[] <- FALSE
    aug(u)
  }
  to <- integer(n)
  to[owner[owner > 0L]] <- which(owner > 0L)
  list(to = to, size = sum(owner > 0L))
}

# Hall's theorem: a draw exists exactly when every group of k givers can reach at least k recipients.
# If the matching is not perfect, the givers reachable by alternating paths from an unmatched giver form a
# group S with fewer allowed recipients N(S) than people: that is the reason, and it's what we show.
hall_blocker <- function(A, m = max_matching(A)) {
  if (m$size == nrow(A)) return(NULL)
  owner <- integer(nrow(A))
  owner[m$to[m$to > 0L]] <- which(m$to > 0L)
  start <- which(m$to == 0L) # all unmatched givers at once: the biggest stuck group this matching shows
  S <- start
  N <- integer(0)
  queue <- start
  while (length(queue)) {
    u <- queue[1]
    queue <- queue[-1]
    for (v in which(A[u, ])) {
      if (!(v %in% N)) {
        N <- c(N, v)
        w <- owner[v]
        if (w > 0L && !(w %in% S)) {
          S <- c(S, w)
          queue <- c(queue, w)
        }
      }
    }
  }
  list(givers = sort(S), recipients = sort(N))
}

# ---- counting and exact sampling (n <= EXACT_MAX) ----------------------------------------------------

# Subsets of recipients are bitmasks 0 .. 2^n - 1. fwd[m + 1] = number of ways to give the first popcount(m)
# givers exactly the recipients in m. The answer is fwd at the full mask. Every value is a whole number below
# n! < 2^53, so the count is exact (unlike the permanent via Ryser's formula, which cancels large terms).
popcounts <- function(n) {
  pc <- 0L
  for (k in seq_len(n)) pc <- c(pc, pc + 1L)
  pc
}

forward_counts <- function(A) {
  n <- nrow(A)
  pc <- popcounts(n)
  masks <- seq.int(0L, 2L^n - 1L)
  fwd <- numeric(2^n)
  fwd[1] <- 1
  for (i in seq_len(n)) {
    layer <- masks[pc == i - 1L]
    layer <- layer[fwd[layer + 1L] > 0]
    vals <- fwd[layer + 1L]
    for (j in which(A[i, ])) {
      b <- bitwShiftL(1L, j - 1L)
      ok <- bitwAnd(layer, b) == 0L
      tgt <- layer[ok] + b + 1L
      fwd[tgt] <- fwd[tgt] + vals[ok]
    }
  }
  fwd
}

count_draws <- function(A) {
  n <- nrow(A)
  if (n > EXACT_MAX + 2L) stop("too many people to count exactly")
  forward_counts(A)[2^n]
}

# Sample backwards: the last giver takes recipient j with probability fwd[full - j] / fwd[full], and so on.
# Each valid draw comes out with probability exactly 1 / count.
draw_exact <- function(A, fwd = forward_counts(A)) {
  n <- nrow(A)
  m <- 2L^n - 1L
  to <- integer(n)
  for (i in n:1) {
    js <- which(A[i, ])
    js <- js[bitwAnd(m, bitwShiftL(1L, js - 1L)) != 0L]
    w <- fwd[m - bitwShiftL(1L, js - 1L) + 1L]
    j <- if (length(js) == 1L) js else sample(js, 1L, prob = w)
    to[i] <- j
    m <- m - bitwShiftL(1L, j - 1L)
  }
  to
}

# bwd[m + 1] = number of ways to give the remaining givers (popcount(m) + 1 .. n) the recipients not in m.
# P(i gives to j) = sum over masks m of size i - 1 without j of fwd[m] * bwd[m + j] / count.
pair_chances <- function(A) {
  n <- nrow(A)
  pc <- popcounts(n)
  masks <- seq.int(0L, 2L^n - 1L)
  fwd <- forward_counts(A)
  total <- fwd[2^n]
  bwd <- numeric(2^n)
  bwd[2^n] <- 1
  for (i in n:1) {
    layer <- masks[pc == i - 1L]
    for (j in which(A[i, ])) {
      b <- bitwShiftL(1L, j - 1L)
      ok <- bitwAnd(layer, b) == 0L
      src <- layer[ok]
      bwd[src + 1L] <- bwd[src + 1L] + bwd[src + b + 1L]
    }
  }
  P <- matrix(0, n, n)
  if (total == 0) return(P)
  for (i in seq_len(n)) {
    layer <- masks[pc == i - 1L]
    for (j in which(A[i, ])) {
      b <- bitwShiftL(1L, j - 1L)
      src <- layer[bitwAnd(layer, b) == 0L]
      P[i, j] <- sum(fwd[src + 1L] * bwd[src + b + 1L]) / total
    }
  }
  P
}

# ---- the paper hat (baseline) -------------------------------------------------------------------------

# People draw in turn. If you pull a slip you can't have (yourself, your partner, ...) you put it back and draw
# again, which is the same as picking at random among the slips you can have. If none is left, everybody puts
# their slip back and the whole draw starts again. Always valid in the end, but not every draw is equally likely.
draw_hat <- function(A, order = seq_len(nrow(A)), max_restarts = 10000L) {
  n <- nrow(A)
  for (attempt in seq_len(max_restarts)) {
    left <- rep(TRUE, n)
    to <- integer(n)
    ok <- TRUE
    for (i in order) {
      js <- which(A[i, ] & left)
      if (!length(js)) { ok <- FALSE; break }
      j <- if (length(js) == 1L) js else js[sample.int(length(js), 1L)]
      to[i] <- j
      left[j] <- FALSE
    }
    if (ok) return(to)
  }
  stop("the hat draw kept getting stuck")
}

# ---- big groups (n > EXACT_MAX) -----------------------------------------------------------------------

# Shuffle uniformly and keep the first shuffle that breaks no rule: exactly uniform among valid draws, and fast
# whenever a decent share of shuffles is valid (about 1 in 3 for a plain office party).
draw_rejection <- function(A, batch = 2000L, max_batches = 25L) {
  n <- nrow(A)
  rows <- rep(seq_len(n), each = batch)
  for (k in seq_len(max_batches)) {
    P <- t(apply(matrix(runif(batch * n), batch, n), 1L, order))
    okc <- matrix(A[cbind(rows, as.vector(P))], batch, n)
    hit <- which(rowSums(okc) == n)
    if (length(hit)) return(list(to = P[hit[1], ], tries = (k - 1L) * batch + hit[1]))
  }
  NULL
}

# Markov chain on valid draws: start from any valid draw, then repeatedly pick two (or three) givers and swap
# (rotate) their recipients if the result is still valid. The moves are symmetric, so the chain settles on the
# uniform distribution over the draws it can reach (checked against the exact chances in train/train.R).
draw_mcmc <- function(A, steps = 30L * nrow(A)^2, start = NULL) {
  n <- nrow(A)
  to <- if (is.null(start)) max_matching(A)$to else start
  if (any(to == 0L)) stop("no valid draw to start from")
  for (s in seq_len(steps)) {
    if (runif(1) < 0.5) {
      ab <- sample.int(n, 2L)
      a <- ab[1]; b <- ab[2]
      if (A[a, to[b]] && A[b, to[a]]) { t <- to[a]; to[a] <- to[b]; to[b] <- t }
    } else {
      abc <- sample.int(n, 3L)
      a <- abc[1]; b <- abc[2]; c3 <- abc[3]
      if (A[a, to[b]] && A[b, to[c3]] && A[c3, to[a]]) { t <- to[a]; to[a] <- to[b]; to[b] <- to[c3]; to[c3] <- t }
    }
  }
  to
}

# ---- cycles (for the picture) -------------------------------------------------------------------------

draw_cycles <- function(to) {
  n <- length(to)
  seen <- logical(n)
  out <- list()
  for (s in seq_len(n)) {
    if (seen[s]) next
    cyc <- integer(0)
    i <- s
    while (!seen[i]) { seen[i] <- TRUE; cyc <- c(cyc, i); i <- to[i] }
    out[[length(out) + 1L]] <- cyc
  }
  out
}

is_valid_draw <- function(A, to) {
  n <- nrow(A)
  length(to) == n && all(sort(to) == seq_len(n)) && all(A[cbind(seq_len(n), to)])
}
