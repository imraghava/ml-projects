# How many draws are valid? For up to EXACT_MAX people count_draws() knows exactly. For a bigger group (an office
# party of 40) exact counting is out of reach, so a small learned model estimates it. The target is the log of
# the share of random shuffles that break no rule:  y = log(valid draws) - log(n!).
#
# Two textbook estimates are the baselines:
#   Poisson:      each of the k forbidden (giver, recipient) cells, the diagonal included, is hit by a random
#                 shuffle with chance 1/n, roughly independently:   y ~ -k / n   (exact limit for derangements)
#   row product:  each giver independently lands on one of their d_i allowed recipients:  y ~ sum log(d_i / n)
# The model is a linear regression (lm) that learns a correction to the row product from a few shape features
# (couples, how uneven the rules are, size), trained on simulated groups of 4..16 people, chosen on groups of
# 17..18, and tested on held-out groups, including bigger ones (19..20 exactly, 20..40 against Monte Carlo).

santa_features <- function(A) {
  n <- nrow(A)
  d <- rowSums(A)
  r <- colSums(A)
  k <- n * n - sum(A)
  mutual <- sum(!A & t(!A)) - n # forbidden both ways, off the diagonal (couples, households)
  fr <- (n - d) / n               # share of recipients each giver may not have
  f <- c(
    poisson = -k / n,
    row_product = sum(log(pmax(d, 0.5) / n)),
    col_product = sum(log(pmax(r, 0.5) / n)),
    mutual = mutual / n,
    spread = sum((fr - mean(fr))^2),
    per_giver_sq = sum(fr^2),
    inv_n = 1 / n
  )
  # corrections that fade as the group grows (x / n, x / n^2), so the model leans on the row product for big groups
  c(f, col_minus_row = f[["col_product"]] - f[["row_product"]],
    poisson_n = f[["poisson"]] / n, row_product_n = f[["row_product"]] / n, mutual_n = f[["mutual"]] / n,
    poisson_n2 = f[["poisson"]] / n^2, row_product_n2 = f[["row_product"]] / n^2, mutual_n2 = f[["mutual"]] / n^2,
    inv_n2 = 1 / n^2, shape_n = f[["per_giver_sq"]] / n)
}

feature_frame <- function(As) {
  as.data.frame(do.call(rbind, lapply(As, santa_features)))
}

# Uses SANTA_MODEL from trained.R (written by train/train.R).
predict_log_share <- function(A, model = SANTA_MODEL) {
  f <- santa_features(A)
  base <- if (is.null(model$offset)) 0 else f[[model$offset]]
  x <- f[model$features]
  if (isTRUE(model$intercept)) x <- c(1, x)
  base + sum(x * model$coef)
}

estimate_log_count <- function(A, model = SANTA_MODEL) {
  lfactorial(nrow(A)) + min(0, predict_log_share(A, model))
}
