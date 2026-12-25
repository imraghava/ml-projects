# What the web page calls (through webR). Each function takes the text boxes as they are and returns JSON text.

santa_setup <- function(names_txt, rules_txt) {
  nm <- clean_names(names_txt)
  n <- length(nm)
  if (n < 3L) return(list(error = "Add at least 3 people, one per line."))
  if (n > MAX_PEOPLE) return(list(error = sprintf("Up to %d people, please.", MAX_PEOPLE)))
  dup <- nm[duplicated(tolower(nm))]
  if (length(dup)) return(list(error = sprintf("%s is on the list twice. Add an initial to tell them apart.", dup[1])))
  rules <- parse_rules(rules_txt, nm)
  A <- allowed_matrix(n, rules$from, rules$to)
  list(names = nm, n = n, A = A, rules = rules)
}

blocker_text <- function(nm, b) {
  g <- nm[b$givers]
  r <- nm[b$recipients]
  join <- function(x) if (length(x) <= 1L) x else paste(paste(x[-length(x)], collapse = ", "), "and", x[length(x)])
  if (!length(r)) return(sprintf("%s can't give to anyone. Remove one of their rules.", join(g)))
  sprintf("No fair draw exists: %s (%d %s) can only give to %s (%d %s). Remove a rule for one of them.",
          join(g), length(g), if (length(g) == 1L) "person" else "people",
          join(r), length(r), if (length(r) == 1L) "person" else "people")
}

santa_draw <- function(names_txt, rules_txt, seed) {
  set.seed(seed)
  s <- santa_setup(names_txt, rules_txt)
  if (!is.null(s$error)) return(to_json(list(ok = FALSE, error = s$error)))
  A <- s$A
  n <- s$n
  base <- list(names = as.list(s$names), n = n, rules = length(unique(paste(s$rules$from, s$rules$to))),
               bad_lines = as.list(s$rules$bad), options = as.list(rowSums(A)))
  m <- max_matching(A)
  if (m$size < n) {
    b <- hall_blocker(A, m)
    return(to_json(c(list(ok = FALSE, error = blocker_text(s$names, b),
                          stuck = as.list(b$givers - 1L), only = as.list(b$recipients - 1L)), base)))
  }
  if (n <= EXACT_MAX) {
    fwd <- forward_counts(A)
    log_count <- log(fwd[2^n])
    to <- draw_exact(A, fwd)
    method <- "exact"
    exact <- TRUE
    tries <- 1L
  } else {
    log_count <- estimate_log_count(A)
    exact <- FALSE
    share <- exp(log_count - lfactorial(n))
    res <- if (share >= 1e-4) draw_rejection(A) else NULL
    if (!is.null(res)) {
      to <- res$to
      method <- "rejection"
      tries <- res$tries
    } else {
      to <- draw_mcmc(A)
      method <- "mcmc"
      tries <- 0L
    }
  }
  stopifnot(is_valid_draw(A, to))
  out <- c(list(ok = TRUE, to = as.list(to - 1L), cycles = lapply(draw_cycles(to), function(cy) as.list(cy - 1L)),
                exact = exact, log10_count = log_count / log(10), bits = log_count / log(2),
                share_valid = exp(log_count - lfactorial(n)), method = method, tries = tries), base)
  to_json(out)
}

# The fairness check: exact chances vs many paper-hat draws vs many draws by this app.
santa_fairness <- function(names_txt, rules_txt, draws = 2000L, seed = 1L) {
  set.seed(seed)
  s <- santa_setup(names_txt, rules_txt)
  if (!is.null(s$error)) return(to_json(list(ok = FALSE, error = s$error)))
  A <- s$A
  n <- s$n
  if (n > EXACT_MAX) return(to_json(list(ok = FALSE, error = sprintf("The fairness check works for up to %d people.", EXACT_MAX))))
  if (max_matching(A)$size < n) return(to_json(list(ok = FALSE, error = "There is no valid draw to check.")))
  P <- pair_chances(A)
  fwd <- forward_counts(A)
  H <- matrix(0, n, n)
  E <- matrix(0, n, n)
  for (k in seq_len(draws)) {
    h <- draw_hat(A)
    e <- draw_exact(A, fwd)
    H[cbind(seq_len(n), h)] <- H[cbind(seq_len(n), h)] + 1
    E[cbind(seq_len(n), e)] <- E[cbind(seq_len(n), e)] + 1
  }
  H <- H / draws
  E <- E / draws
  dh <- abs(H - P)
  w <- which(dh == max(dh), arr.ind = TRUE)[1, ]
  to_json(list(ok = TRUE, names = as.list(s$names), n = n, draws = draws,
               exact = round(P, 4), hat = round(H, 4), app = round(E, 4),
               hat_max_gap = max(dh), app_max_gap = max(abs(E - P)),
               hat_mean_gap = mean(dh[A]), app_mean_gap = mean(abs(E - P)[A]),
               worst = list(giver = s$names[w[1]], recipient = s$names[w[2]],
                            hat = H[w[1], w[2]], fair = P[w[1], w[2]])))
}
