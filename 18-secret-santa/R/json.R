# A tiny JSON writer in base R (no jsonlite), so results and app answers are plain text both natively and in webR.
# Unnamed lists become arrays, named lists objects, vectors of length 1 scalars and longer vectors arrays.
# Wrap a vector in as.list() to force an array of one.

json_num <- function(x) {
  out <- ifelse(is.na(x) | is.infinite(x), "null", as.character(signif(x, 10)))
  out
}

json_str <- function(x) {
  x <- gsub("\\\\", "\\\\\\\\", x)
  x <- gsub("\"", "\\\\\"", x)
  x <- gsub("\n", "\\\\n", x)
  x <- gsub("\t", "\\\\t", x)
  ifelse(is.na(x), "null", paste0("\"", x, "\""))
}

to_json <- function(x, indent = NULL, level = 0L) {
  nl <- if (is.null(indent)) "" else paste0("\n", strrep(" ", indent * (level + 1L)))
  end <- if (is.null(indent)) "" else paste0("\n", strrep(" ", indent * level))
  sep <- if (is.null(indent)) ":" else ": "
  if (is.null(x)) return("null")
  if (is.matrix(x)) x <- lapply(seq_len(nrow(x)), function(i) x[i, ])
  if (is.list(x)) {
    if (!length(x)) return(if (is.null(names(x))) "[]" else "{}")
    parts <- vapply(x, to_json, "", indent = indent, level = level + 1L)
    if (!is.null(names(x))) {
      return(paste0("{", nl, paste0(json_str(names(x)), sep, parts, collapse = paste0(",", nl)), end, "}"))
    }
    return(paste0("[", nl, paste(parts, collapse = paste0(",", nl)), end, "]"))
  }
  vals <- if (is.logical(x)) ifelse(is.na(x), "null", ifelse(x, "true", "false"))
          else if (is.numeric(x)) json_num(x)
          else json_str(as.character(x))
  if (length(x) == 1L) vals else paste0("[", paste(vals, collapse = ","), "]")
}
