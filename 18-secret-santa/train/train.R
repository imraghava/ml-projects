# Trains and tests the count estimator, and runs the fairness test (paper hat vs this app).
#   Rscript train/train.R [reports_dir] [trained_R_path]      (native R, about a minute)
#   node scripts/rscript.mjs train/train.R                    (webR in Node, a few minutes)
# Writes reports/results.json, reports/RESULTS.md and R/trained.R. Every number in the README comes from here.

args <- commandArgs(trailingOnly = TRUE)
out_dir <- if (length(args) >= 1) args[1] else "reports"
model_path <- if (length(args) >= 2) args[2] else "R/trained.R"
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
for (f in c("R/json.R", "R/santa.R", "R/features.R", "R/simulate.R")) source(f)

say <- function(...) cat(sprintf(...), "\n", sep = "")
bits <- function(x) x / log(2)

# ---- 1. data: simulated groups, exact counts --------------------------------------------------------
set.seed(2026)
make <- function(count, sizes) {
  As <- lapply(seq_len(count), function(i) sim_group(if (length(sizes) == 1) sizes else sample(sizes, 1)))
  n <- vapply(As, nrow, 0L)
  y <- vapply(As, function(A) log(count_draws(A)), 0) - lfactorial(n)
  X <- feature_frame(As)
  X$y <- y
  X$n <- n
  X
}
train <- make(3000, 4:16)
dev <- make(300, 17:18)
test <- make(1500, 4:16)
bigger <- make(150, 19:20)
say("groups: %d train (4-16 people), %d dev (17-18), %d test (4-16), %d bigger test groups (19-20)",
    nrow(train), nrow(dev), nrow(test), nrow(bigger))

# ---- 2. model: linear regression, feature set and weighting chosen on the dev groups -------------------
# The app needs the estimate for groups bigger than it can count (over EXACT_MAX people), so the dev groups are
# the biggest sizes still countable (17-18) and the candidates learn a correction to the row product that fades
# as groups grow. Candidates: the row product alone (no learning), four correction models, each fitted with
# equal weights or with weights n or n^2 (bigger groups count more).
candidates <- list(
  row_product_only = y ~ 0 + offset(row_product),
  correction_small = y ~ 0 + offset(row_product) + mutual_n + inv_n + shape_n,
  correction_n = y ~ 0 + offset(row_product) + col_minus_row + mutual_n + poisson_n + row_product_n + inv_n,
  correction_n2 = y ~ 0 + offset(row_product) + col_minus_row + mutual_n + mutual_n2 + poisson_n + poisson_n2 +
    row_product_n + row_product_n2 + inv_n + inv_n2,
  correction_shape = y ~ 0 + offset(row_product) + col_minus_row + mutual_n + mutual_n2 + poisson_n + poisson_n2 +
    row_product_n + row_product_n2 + inv_n + inv_n2 + spread + shape_n
)
weightings <- list(equal = function(n) rep(1, length(n)), n = function(n) n, n_squared = function(n) n^2)
mae_bits <- function(pred, y) mean(abs(bits(pmin(0, pred) - y)))
grid <- expand.grid(model = names(candidates), weights = names(weightings), stringsAsFactors = FALSE)
grid$dev_mae <- mapply(function(m, w) {
  d <- train
  d$w <- weightings[[w]](d$n)
  fit <- lm(candidates[[m]], d, weights = w)
  mae_bits(predict(fit, dev), dev$y)
}, grid$model, grid$weights)
grid$dev_mae[grid$model == "row_product_only"] <- grid$dev_mae[grid$model == "row_product_only"][1]
for (i in seq_len(nrow(grid))) say("  dev %-17s %-9s %.4f bits", grid$model[i], grid$weights[i], grid$dev_mae[i])
pick <- grid[which.min(grid$dev_mae), ]
best <- pick$model
say("dev error (bits, 17-18 people): best '%s' with %s weights, %.3f (row product alone %.3f)",
    best, pick$weights, pick$dev_mae, grid$dev_mae[grid$model == "row_product_only"][1])
train$w <- weightings[[pick$weights]](train$n)
fit <- lm(candidates[[best]], train, weights = w)

has_int <- "(Intercept)" %in% names(coef(fit))
feat_names <- setdiff(names(coef(fit)), "(Intercept)")
coefs <- unname(coef(fit))
has_offset <- any(grepl("offset", deparse(candidates[[best]])))

lines <- c("# Written by train/train.R: the count estimator (linear regression on santa_features(); see features.R).",
           sprintf("# Chosen on %d dev groups: '%s', %s weights. Do not edit by hand.", nrow(dev), best, pick$weights),
           "SANTA_MODEL <- list(",
           sprintf("  offset = %s,", if (has_offset) "\"row_product\"" else "NULL"),
           sprintf("  intercept = %s,", if (has_int) "TRUE" else "FALSE"),
           sprintf("  features = c(%s),", paste(sprintf("\"%s\"", feat_names), collapse = ", ")),
           sprintf("  coef = c(%s)", paste(formatC(coefs, digits = 12, format = "g"), collapse = ", ")),
           ")")
writeLines(lines, model_path)
source(model_path)
chk <- sim_group(12)
stopifnot(abs(predict_log_share(chk) - predict(fit, as.data.frame(t(santa_features(chk))))) < 1e-8)

# ---- 3. test, once --------------------------------------------------------------------------------
score <- function(X) {
  pm <- pmin(0, predict(fit, X))
  res <- function(pred) {
    e <- abs(bits(pred - X$y))
    list(mae_bits = mean(e), median_bits = median(e), p90_bits = unname(quantile(e, 0.9)),
         within_1_bit = mean(e <= 1))
  }
  list(groups = nrow(X), people = list(min = min(X$n), max = max(X$n)),
       mean_true_bits = mean(bits(X$y + lfactorial(X$n))),
       poisson = res(X$poisson), row_product = res(X$row_product), model = res(pm))
}
t_in <- score(test)
t_big <- score(bigger)
for (nm in c("poisson", "row_product", "model")) {
  say("test %-12s MAE %.3f bits (within 1 bit: %.1f%%)   bigger groups: MAE %.3f bits",
      nm, t_in[[nm]]$mae_bits, 100 * t_in[[nm]]$within_1_bit, t_big[[nm]]$mae_bits)
}

# ---- 4. big groups (20-40 people): no exact count, so compare with a Monte Carlo estimate ------------
set.seed(77)
mc_rows <- list()
for (g in 1:60) {
  n <- sample(20:40, 1)
  A <- sim_group(n)
  S <- 50000L
  P <- t(apply(matrix(runif(S * n), S, n), 1L, order))
  hits <- sum(rowSums(matrix(A[cbind(rep(seq_len(n), each = S), as.vector(P))], S, n)) == n)
  f <- santa_features(A)
  mc_rows[[g]] <- c(n = n, hits = hits, mc = log(max(hits, 1) / S), poisson = f[["poisson"]],
                    row_product = f[["row_product"]], model = predict_log_share(A))
}
MC <- as.data.frame(do.call(rbind, mc_rows))
usable <- MC[MC$hits >= 50, ]
mc_res <- function(col) mean(abs(bits(pmin(0, usable[[col]]) - usable$mc)))
big_mc <- list(groups = nrow(MC), usable = nrow(usable), shuffles = 50000L,
               median_share_valid = median(MC$hits / 50000),
               poisson = mc_res("poisson"), row_product = mc_res("row_product"), model = mc_res("model"))
say("big groups (20-40 people), %d of %d with >= 50 valid shuffles: MAE vs Monte Carlo poisson %.3f, row product %.3f, model %.3f bits",
    nrow(usable), nrow(MC), big_mc$poisson, big_mc$row_product, big_mc$model)

# ---- 5. fairness: paper hat vs this app's samplers, on held-out groups --------------------------------
set.seed(99)
draws <- 2000L
fair_rows <- list()
for (g in 1:40) {
  n <- sample(5:9, 1)
  A <- sim_group(n)
  P <- pair_chances(A)
  fwd <- forward_counts(A)
  H <- E <- M <- matrix(0, n, n)
  to <- draw_mcmc(A, steps = 30L * n^2)
  for (k in seq_len(draws)) {
    h <- draw_hat(A)
    e <- draw_exact(A, fwd)
    to <- draw_mcmc(A, steps = 5L * n, start = to)
    H[cbind(seq_len(n), h)] <- H[cbind(seq_len(n), h)] + 1
    E[cbind(seq_len(n), e)] <- E[cbind(seq_len(n), e)] + 1
    M[cbind(seq_len(n), to)] <- M[cbind(seq_len(n), to)] + 1
  }
  gap <- function(Q) max(abs(Q / draws - P))
  fair_rows[[g]] <- c(n = n, hat = gap(H), exact = gap(E), mcmc = gap(M))
}
F <- as.data.frame(do.call(rbind, fair_rows))
fairness <- list(groups = nrow(F), draws_per_group = draws,
                 hat_mean_max_gap = mean(F$hat), exact_mean_max_gap = mean(F$exact), mcmc_mean_max_gap = mean(F$mcmc),
                 hat_worst = max(F$hat), exact_worst = max(F$exact), mcmc_worst = max(F$mcmc),
                 hat_over_5pp = mean(F$hat > 0.05), exact_over_5pp = mean(F$exact > 0.05), mcmc_over_5pp = mean(F$mcmc > 0.05))
say("fairness, largest gap from the true chance (mean over %d groups): hat %.1f pp, exact %.1f pp, swap chain %.1f pp",
    nrow(F), 100 * fairness$hat_mean_max_gap, 100 * fairness$exact_mean_max_gap, 100 * fairness$mcmc_mean_max_gap)

# ---- 6. the app's sample group ------------------------------------------------------------------------
set.seed(5)
SAMPLE_NAMES <- "Asha\nBen\nCara\nDev\nElla\nFarid\nGrace\nHiro"
SAMPLE_RULES <- "Asha & Ben\nCara & Dev\nElla & Farid\nGrace -> Asha\nHiro -> Cara"
source("R/api.R")
st <- santa_setup(SAMPLE_NAMES, SAMPLE_RULES)
A <- st$A
P <- pair_chances(A)
H <- matrix(0, 8, 8)
for (k in 1:20000) { h <- draw_hat(A); H[cbind(1:8, h)] <- H[cbind(1:8, h)] + 1 }
H <- H / 20000
w <- which(abs(H - P) == max(abs(H - P)), arr.ind = TRUE)[1, ]
sample_group <- list(people = 8L, rules = SAMPLE_RULES, valid_draws = count_draws(A),
                     bits = bits(log(count_draws(A))), hat_draws = 20000L,
                     worst = list(giver = st$names[w[1]], recipient = st$names[w[2]], hat = H[w[1], w[2]], fair = P[w[1], w[2]]),
                     hat_max_gap = max(abs(H - P)))
say("sample group: %d valid draws; paper hat gives %s -> %s %.1f%% of the time (fair: %.1f%%)",
    sample_group$valid_draws, sample_group$worst$giver, sample_group$worst$recipient,
    100 * sample_group$worst$hat, 100 * sample_group$worst$fair)

# ---- 7. write -----------------------------------------------------------------------------------------
r4 <- function(x) if (is.list(x)) lapply(x, r4) else if (is.numeric(x) && !is.integer(x)) round(x, 4) else x
results <- r4(list(model = list(chosen = best, weights = pick$weights, dev_mae_bits = pick$dev_mae,
                                dev_mae_bits_row_product = grid$dev_mae[grid$model == "row_product_only"][1],
                                features = as.list(feat_names), train_groups = nrow(train), train_people = "4-16",
                                dev_groups = nrow(dev), dev_people = "17-18"),
                   test = t_in, bigger_groups = t_big, big_groups_monte_carlo = big_mc,
                   fairness = fairness, sample_group = sample_group, exact_max = EXACT_MAX))
writeLines(to_json(results, indent = 2), file.path(out_dir, "results.json"))

pct <- function(x) sprintf("%.1f%%", 100 * x)
row <- function(name, r) sprintf("| %s | %.2f | %.2f | %.2f | %s |", name, r$mae_bits, r$median_bits, r$p90_bits, pct(r$within_1_bit))
md <- c("# Results (written by train/train.R)", "",
        sprintf("## Counting valid draws: %d held-out simulated groups of %d-%d people", t_in$groups, t_in$people$min, t_in$people$max), "",
        "Error in bits: |log2(estimated count) - log2(true count)|. 1 bit = off by a factor of 2.", "",
        "| Method | Mean error (bits) | Median | 90th percentile | Within 1 bit |", "|---|---|---|---|---|",
        row("Poisson estimate", t_in$poisson), row("Row-product estimate", t_in$row_product), row("**Learned model**", t_in$model), "",
        sprintf("## Bigger groups it never saw: %d groups of %d-%d people", t_big$groups, t_big$people$min, t_big$people$max), "",
        "| Method | Mean error (bits) | Median | 90th percentile | Within 1 bit |", "|---|---|---|---|---|",
        row("Poisson estimate", t_big$poisson), row("Row-product estimate", t_big$row_product), row("**Learned model**", t_big$model), "",
        sprintf("## Big groups (20-40 people): vs a Monte Carlo estimate from %s random shuffles", format(big_mc$shuffles, big.mark = ",")), "",
        sprintf("%d of %d groups had at least 50 valid shuffles (the others are too constrained to measure this way).", big_mc$usable, big_mc$groups), "",
        "| Method | Mean error (bits) |", "|---|---|",
        sprintf("| Poisson estimate | %.2f |", big_mc$poisson), sprintf("| Row-product estimate | %.2f |", big_mc$row_product),
        sprintf("| **Learned model** | %.2f |", big_mc$model), "",
        sprintf("## Fairness: %d held-out groups of 5-9 people, %s draws each", fairness$groups, format(draws, big.mark = ",")), "",
        "Largest gap between how often a giver got a recipient and the true fair chance (percentage points).", "",
        "| Method | Mean largest gap | Worst group | Groups with a gap over 5 points |", "|---|---|---|---|",
        sprintf("| Paper hat (redraw if invalid, restart if stuck) | %.1f | %.1f | %s |", 100 * fairness$hat_mean_max_gap, 100 * fairness$hat_worst, pct(fairness$hat_over_5pp)),
        sprintf("| **This app, exact sampler (up to %d people)** | %.1f | %.1f | %s |", EXACT_MAX, 100 * fairness$exact_mean_max_gap, 100 * fairness$exact_worst, pct(fairness$exact_over_5pp)),
        sprintf("| Swap chain (fallback for big, tightly constrained groups) | %.1f | %.1f | %s |", 100 * fairness$mcmc_mean_max_gap, 100 * fairness$mcmc_worst, pct(fairness$mcmc_over_5pp)), "",
        "The exact sampler is uniform by construction; its gap is sampling noise from 2,000 draws.", "",
        "## The app's sample group (8 people, 3 couples, 2 last-year rules)", "",
        sprintf("%s valid draws (%.1f bits). Over %s paper-hat draws, %s gave to %s %.1f%% of the time; the fair chance is %.1f%%.",
                format(sample_group$valid_draws, big.mark = ","), sample_group$bits, format(sample_group$hat_draws, big.mark = ","),
                sample_group$worst$giver, sample_group$worst$recipient, 100 * sample_group$worst$hat, 100 * sample_group$worst$fair))
writeLines(md, file.path(out_dir, "RESULTS.md"))
say("wrote %s and %s", file.path(out_dir, "results.json"), model_path)
