# Written by train/train.R: the count estimator (linear regression on santa_features(); see features.R).
# Chosen on 300 dev groups: 'correction_n2', n_squared weights. Do not edit by hand.
SANTA_MODEL <- list(
  offset = "row_product",
  intercept = FALSE,
  features = c("col_minus_row", "mutual_n", "mutual_n2", "poisson_n", "poisson_n2", "row_product_n", "row_product_n2", "inv_n", "inv_n2"),
  coef = c(0.465330828404, -1.5329877972, 11.5112633189,  -3.280904758,  21.359309884, 2.10060444037, -15.8570476586, -0.881905437621, 5.00196109884)
)
