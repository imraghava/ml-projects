# Tests for the Secret Santa core, with a tiny runner (no testthat needed, so it runs in native R and in webR):
#   Rscript tests/run_tests.R              (native R)
#   node scripts/rscript.mjs tests/run_tests.R   (webR in Node)

for (f in c("R/json.R", "R/santa.R", "R/features.R", "R/simulate.R", "R/trained.R", "R/api.R")) source(f)

passed <- 0L
failed <- 0L
test <- function(name, code) {
  ok <- tryCatch({ force(code); TRUE }, error = function(e) { cat("  FAIL:", name, "\n   ", conditionMessage(e), "\n"); FALSE })
  if (ok) { passed <<- passed + 1L; cat("  ok:", name, "\n") } else failed <<- failed + 1L
}
expect <- function(cond, msg = "expectation failed") if (!isTRUE(cond)) stop(msg)

all_perms <- function(n) {
  if (n == 1L) return(matrix(1L, 1, 1))
  p <- all_perms(n - 1L)
  do.call(rbind, lapply(seq_len(n), function(k) cbind(k, ifelse(p >= k, p + 1L, p))))
}
brute <- function(A) {
  n <- nrow(A)
  P <- all_perms(n)
  ok <- apply(P, 1, function(to) all(A[cbind(seq_len(n), to)]))
  list(count = sum(ok), valid = P[ok, , drop = FALSE])
}
rand_A <- function(n, dens) {
  A <- matrix(runif(n * n) > dens, n, n)
  diag(A) <- FALSE
  A
}

cat("Secret Santa core tests\n")
set.seed(42)

test("names: one per line or commas, blanks dropped", {
  expect(identical(clean_names(" Asha \n\nBen, Cara;Dev\n"), c("Asha", "Ben", "Cara", "Dev")))
})

test("rules: couples both ways, arrows one way, households, unknown names reported", {
  nm <- c("Asha", "Ben", "Cara", "Dev", "Ella")
  r <- parse_rules("Asha & Ben\ncara -> dev\nBen and Cara and Ella\nZed & Asha\nnonsense", nm)
  pairs <- paste(r$from, r$to)
  expect(all(c("1 2", "2 1", "3 4", "2 3", "3 2", "2 5", "5 2", "3 5", "5 3") %in% pairs))
  expect(!("4 3" %in% pairs), "an arrow is one way only")
  expect(identical(r$bad, c("Zed & Asha", "nonsense")))
})

test("counts match the derangement numbers 2, 9, 44, 265, 1854, 14833", {
  got <- vapply(3:8, function(n) count_draws(allowed_matrix(n)), 0)
  expect(all(got == c(2, 9, 44, 265, 1854, 14833)), paste(got, collapse = " "))
})

test("counts match brute force on 40 random rule sets (3-7 people)", {
  for (k in 1:40) {
    n <- sample(3:7, 1)
    A <- rand_A(n, runif(1, 0, 0.6))
    expect(count_draws(A) == brute(A)$count, sprintf("case %d", k))
  }
})

test("exact chances match brute force, and every row and column sums to 1", {
  for (k in 1:15) {
    n <- sample(4:7, 1)
    A <- rand_A(n, 0.3)
    b <- brute(A)
    if (!b$count) next
    P <- pair_chances(A)
    Q <- matrix(0, n, n)
    for (r in seq_len(nrow(b$valid))) Q[cbind(seq_len(n), b$valid[r, ])] <- Q[cbind(seq_len(n), b$valid[r, ])] + 1
    expect(max(abs(P - Q / b$count)) < 1e-12)
    expect(max(abs(rowSums(P) - 1)) < 1e-12 && max(abs(colSums(P) - 1)) < 1e-12)
  }
})

test("exact sampler: always valid, and all 9 draws of 4 people come out equally often (chi-square)", {
  A <- allowed_matrix(4)
  fwd <- forward_counts(A)
  keys <- replicate(9000, { to <- draw_exact(A, fwd); expect(is_valid_draw(A, to)); paste(to, collapse = "") })
  tab <- table(keys)
  expect(length(tab) == 9)
  p <- suppressWarnings(chisq.test(as.vector(tab))$p.value)
  expect(p > 0.001, sprintf("p = %.4f", p))
})

test("impossible rules: Hall's theorem names the stuck people", {
  nm <- c("Asha", "Ben", "Cara", "Dev", "Ella")
  r <- parse_rules("Asha -> Ben\nAsha -> Cara\nBen -> Asha\nBen -> Cara\nCara -> Asha\nCara -> Ben\nAsha -> Dev\nBen -> Dev\nCara -> Dev", nm)
  A <- allowed_matrix(5, r$from, r$to)
  m <- max_matching(A)
  expect(m$size == 3)
  b <- hall_blocker(A, m)
  expect(identical(b$givers, 1:3) && identical(b$recipients, 5L))
  expect(count_draws(A) == 0)
  expect(grepl("Asha, Ben and Cara \\(3 people\\) can only give to Ella", blocker_text(nm, b)))
})

test("matching finds a valid draw whenever one exists (200 random cases)", {
  for (k in 1:200) {
    n <- sample(3:8, 1)
    A <- rand_A(n, runif(1, 0, 0.7))
    m <- max_matching(A)
    expect((m$size == n) == (count_draws(A) > 0))
    if (m$size == n) expect(is_valid_draw(A, m$to))
  }
})

test("paper hat: always valid in the end", {
  for (k in 1:100) {
    A <- sim_group(sample(4:10, 1))
    expect(is_valid_draw(A, draw_hat(A)))
  }
})

test("big groups: rejection sampling finds a valid draw for a plain 30-person party", {
  r <- draw_rejection(allowed_matrix(30, c(1, 2), c(2, 1)))
  expect(!is.null(r) && is_valid_draw(allowed_matrix(30, c(1, 2), c(2, 1)), r$to))
})

test("big groups: rejection sampling and the swap chain give valid draws for 25-40 people", {
  for (k in 1:5) {
    A <- sim_group(sample(25:40, 1))
    r <- draw_rejection(A, max_batches = 3L) # NULL when too few shuffles are valid: the app then uses the chain
    expect(is.null(r) || is_valid_draw(A, r$to))
    expect(is_valid_draw(A, draw_mcmc(A, steps = 2000L)))
  }
})

test("swap chain: chances close to exact on a constrained group", {
  set.seed(7)
  A <- allowed_matrix(6, c(1, 2, 3, 4, 5, 6, 1, 3), c(2, 1, 4, 3, 6, 5, 3, 5))
  P <- pair_chances(A)
  Q <- matrix(0, 6, 6)
  to <- max_matching(A)$to
  for (k in 1:3000) { to <- draw_mcmc(A, steps = 60L, start = to); Q[cbind(1:6, to)] <- Q[cbind(1:6, to)] + 1 }
  expect(max(abs(Q / 3000 - P)) < 0.04, sprintf("max gap %.3f", max(abs(Q / 3000 - P))))
})

test("cycles cover everyone once", {
  cy <- draw_cycles(c(2L, 3L, 1L, 5L, 4L))
  expect(length(cy) == 2 && identical(sort(unlist(cy)), 1:5))
})

test("JSON writer", {
  expect(to_json(list(a = 1, b = "x\"y", c = as.list(1:2), d = TRUE, e = NA)) == "{\"a\":1,\"b\":\"x\\\"y\",\"c\":[1,2],\"d\":true,\"e\":null}")
  expect(to_json(matrix(1:4, 2)) == "[[1,3],[2,4]]")
})

test("app: a draw for the sample group, and a clear message when rules make it impossible", {
  out <- santa_draw("Asha\nBen\nCara\nDev\nElla\nFarid", "Asha & Ben\nCara & Dev", 1)
  expect(grepl("\"ok\":true", out) && grepl("\"exact\":true", out) && grepl("\"method\":\"exact\"", out))
  # 6 people, 2 couples: 6 people's derangements that avoid both couples
  expect(grepl("\"log10_count\":2\\.0644", out), out)  # 116 valid draws
  bad <- santa_draw("Asha\nBen\nCara", "Asha -> Ben\nAsha -> Cara", 1)
  expect(grepl("\"ok\":false", bad) && grepl("Asha can't give to anyone", bad))
  expect(grepl("twice", santa_draw("Asha\nasha\nBen", "", 1)))
})

test("estimator: derangements of 30 people (true share 1/e), and big groups use rejection sampling", {
  A <- allowed_matrix(30)
  expect(abs(predict_log_share(A) - (-1)) < 0.15, sprintf("%.3f", predict_log_share(A)))
  out <- santa_draw(paste("P", 1:30, collapse = "\n"), "P 1 & P 2", 3)
  expect(grepl("\"exact\":false", out) && grepl("\"method\":\"rejection\"", out))
})

cat(sprintf("\n%d passed, %d failed\n", passed, failed))
if (failed > 0L) stop(sprintf("%d test(s) failed", failed))
