# Original synthetic counts. No experiment or external files are read.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L, getRversion() == "4.4.3")
out <- args[[1]]
if (!dir.create(out, recursive = TRUE)) stop("Use a fresh input directory")
invisible(Sys.setlocale("LC_ALL", "C"))
options(OutDec = ".")
RNGkind("Mersenne-Twister", "Inversion", "Rejection")
seed <- 20461L
set.seed(seed)

n <- 400L
ids <- sprintf("gene_%04d", seq_len(n))
samples <- data.frame(sample_id = sprintf("sample_%02d", 1:12),
                      condition = rep(c("control", "treatment"), each = 6L),
                      library_factor = c(0.86, 1.16, 1.04, 0.94, 1.10, 0.90,
                                         1.14, 0.87, 1.03, 1.08, 0.93, 0.95))
label <- rep(c("up", "down", "neutral"), c(40L, 40L, 320L))
effect <- rep(c(2, -2, 0), c(40L, 40L, 320L))
control_mean <- sample(40:500, n, replace = TRUE)
dispersion <- sample(4:16, n, replace = TRUE) / 100
truth <- data.frame(gene_id = ids, label, control_mean, true_log2_fc = effect, dispersion)
counts <- sapply(seq_len(nrow(samples)), function(i) {
  treatment <- samples$condition[i] == "treatment"
  mu <- control_mean * 2^(effect * treatment) * samples$library_factor[i]
  rnbinom(n, mu = mu, size = 1 / dispersion)
})
colnames(counts) <- samples$sample_id
stopifnot(all(counts == floor(counts)), !anyDuplicated(t(counts), MARGIN = 1L))

write_tsv <- function(table, filename) {
  write.table(table, file.path(out, filename), quote = FALSE, sep = "\t",
              row.names = FALSE, eol = "\n", fileEncoding = "UTF-8")
}
write_tsv(data.frame(gene_id = ids, counts), "counts.tsv")
write_tsv(samples, "metadata.tsv")
write_tsv(truth, "simulation_truth.tsv")
writeLines(c(R.version.string, paste("seed", seed), paste("RNGkind", paste(RNGkind(), collapse = "/")),
             "NB mean = control_mean * 2^(true_log2_fc * treated) * library_factor",
             "NB size = 1 / dispersion. Per-gene parameters in simulation_truth.tsv.",
             "400 genes, six independent draws per group, 40 up, 40 down, 320 neutral."),
           file.path(out, "generation.log"))
