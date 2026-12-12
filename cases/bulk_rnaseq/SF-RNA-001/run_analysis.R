# Instrumented paired export. Both results() calls use this one fitted object.
suppressPackageStartupMessages(library(DESeq2))
stopifnot(getRversion() == "4.4.3", packageVersion("DESeq2") == "1.46.0",
          packageVersion("BiocVersion") == "3.20.0")
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
root <- args[[1]]
sha256 <- function(path) digest::digest(file = path, algo = "sha256")
input_file <- function(name) file.path(root, "input", paste0(name, ".tsv"))
input_hashes <- function() {
  lapply(c("counts", "metadata"), function(name) list(name = name, sha256 = sha256(input_file(name))))
}
inputs <- input_hashes()
counts <- as.matrix(read.delim(input_file("counts"), row.names = 1L, check.names = FALSE))
samples <- read.delim(input_file("metadata"), row.names = 1L)
stopifnot(identical(colnames(counts), rownames(samples)), is.integer(counts),
          all(counts >= 0), ncol(counts) == 12L, nrow(counts) == 400L)
samples$condition <- factor(samples$condition, levels = c("control", "treatment"))
stopifnot(!anyNA(samples$condition), all(table(samples$condition) == 6L))

dds <- DESeqDataSetFromMatrix(counts, samples, design = ~ condition)
dds <- DESeq2::DESeq(dds, test = "Wald", fitType = "mean", betaPrior = FALSE, quiet = TRUE)
fit_id <- basename(tempfile(pattern = "fit-"))

# Keep the native column order, explicit row identifiers and full double precision.
export_table <- function(res, path) {
  ids <- rownames(res)
  stopifnot(length(ids) > 0L, !anyDuplicated(ids), all(grepl("^gene_[0-9]+$", ids)))
  indices <- order(ids, method = "radix")
  fmt <- function(x) ifelse(is.na(x), "NA", sprintf("%.17g", x))
  body <- lapply(as.data.frame(res), function(column) fmt(column[indices]))
  lines <- do.call(paste, c(list(ids[indices]), unname(body), list(sep = "\t")))
  header <- paste(c("gene_id", names(res)), collapse = "\t")
  con <- file(path, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(c(header, lines)), con, sep = "\n", useBytes = TRUE)
}

export_contrast <- function(dds, contrast, destination) {
  stopifnot(is.character(contrast), length(contrast) == 3L, !file.exists(destination))
  stage <- tempfile(pattern = ".bundle-", tmpdir = dirname(destination))
  stopifnot(dir.create(stage, mode = "0700"))
  on.exit(unlink(stage, recursive = TRUE))
  options_used <- list(alpha = 0.1, lfc_threshold = 0, alt_hypothesis = "greaterAbs",
                       p_adjust_method = "BH", independent_filtering = TRUE,
                       cooks_cutoff = TRUE, shrinkage = "none")
  res <- DESeq2::results(dds, contrast = contrast,
                         alpha = options_used$alpha, lfcThreshold = options_used$lfc_threshold,
                         altHypothesis = options_used$alt_hypothesis,
                         pAdjustMethod = options_used$p_adjust_method,
                         independentFiltering = options_used$independent_filtering,
                         cooksCutoff = options_used$cooks_cutoff)
  description <- mcols(res)$description[[match("log2FoldChange", names(res))]]
  message("DESeq2 metadata: ", description)
  expected <- paste("log2 fold change (MLE):", contrast[1], contrast[2], "vs", contrast[3])
  if (!identical(description, expected)) stop("DESeq2 comparison metadata disagrees with the call")

  result_path <- file.path(stage, "results.tsv")
  session_path <- file.path(stage, "session_info.txt")
  export_table(res, result_path)
  invisible(loadNamespace("jsonlite"))
  writeLines(c(paste("BiocVersion", packageVersion("BiocVersion")),
               "DESeq(test='Wald', fitType='mean', betaPrior=FALSE)",
               capture.output(sessionInfo())), session_path)
  stopifnot(identical(inputs, input_hashes()))
  factor <- contrast[[1]]
  evidence <- list(
    schema_version = "1.0", run_id = basename(tempfile(pattern = "run-")), fit_id = fit_id,
    analysis_type = "bulk_rnaseq", method = "DESeq2",
    method_version = as.character(packageVersion("DESeq2")), execution_status = "COMPLETED",
    model_formula = paste(deparse(design(dds)), collapse = " "),
    factor_levels = setNames(list(levels(colData(dds)[[factor]])), factor),
    comparison = list(kind = "factor_contrast", factor = factor,
                      numerator = contrast[[2]], denominator = contrast[[3]]),
    reported_comparison_description = description, results_options = options_used, inputs = inputs,
    result_artifact = list(path = basename(result_path), sha256 = sha256(result_path)),
    supporting_artifacts = list(list(role = "session_info", path = basename(session_path),
                                     sha256 = sha256(session_path)))
  )
  temp <- file.path(stage, ".evidence.tmp")
  jsonlite::write_json(evidence, temp, auto_unbox = TRUE, pretty = TRUE, digits = NA)
  stopifnot(file.rename(temp, file.path(stage, "evidence.json")))
  stopifnot(file.rename(stage, destination))
}

export_contrast(dds, c("condition", "control", "treatment"), file.path(root, "flawed"))
export_contrast(dds, c("condition", "treatment", "control"), file.path(root, "corrected"))
