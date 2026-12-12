# Re-read the exported bytes. Check by gene ID even if rows are reordered.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2L)
root <- args[[1]]
criterion <- yaml::read_yaml(args[[2]], eval.expr = FALSE)$pre_registered_criterion
read_genes <- function(...) {
  x <- read.delim(file.path(root, ...), check.names = FALSE, row.names = "gene_id")
  stopifnot(nrow(x) == 400L, !anyNA(rownames(x)), all(nzchar(rownames(x))))
  x
}
truth <- read_genes("input", "simulation_truth.tsv")
flawed <- read_genes("flawed", "results.tsv")
corrected <- read_genes("corrected", "results.tsv")
ids <- rownames(truth)
stopifnot(setequal(ids, rownames(flawed)), setequal(ids, rownames(corrected)))
flawed <- flawed[ids, ]
corrected <- corrected[ids, ]
signs <- c(baseMean = 1, log2FoldChange = -1, lfcSE = 1, stat = -1, pvalue = 1, padj = 1)
stopifnot(identical(names(flawed), names(signs)), identical(names(corrected), names(signs)))
for (field in names(signs)) {
  x <- flawed[[field]]
  y <- signs[[field]] * corrected[[field]]
  finite <- is.finite(x)
  stopifnot(identical(finite, is.finite(y)), identical(x[!finite], y[!finite]),
            sum(finite) >= criterion$min_informative)
  delta <- max(abs(x[finite] - y[finite]))
  cat(sprintf("%s finite=%d max_abs_error=%.17g\n", field, sum(finite), delta))
  if (delta > criterion$abs_tolerance) stop("Reversal invariant failed for ", field)
}

x <- flawed$log2FoldChange
y <- corrected$log2FoldChange
paired <- is.finite(x) & is.finite(y)
informative <- paired & pmin(abs(x), abs(y)) > criterion$near_zero
stopifnot(sum(informative) >= criterion$min_informative,
          all(sign(x[informative]) == -sign(y[informative])))
subset <- truth$label == criterion$truth_label &
  truth$control_mean >= criterion$min_control_mean &
  truth$true_log2_fc >= criterion$min_true_log2_fc
stopifnot(sum(subset) >= criterion$min_subset_size)
agrees <- paired & y > 0 & x < 0
cat(sprintf("informative=%d direction=%d/%d\n",
            sum(informative), sum(agrees[subset]), sum(subset)))
stopifnot(mean(agrees[subset]) >= criterion$min_concordance)
