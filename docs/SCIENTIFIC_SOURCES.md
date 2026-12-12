# Sources and overlap

Checked 2026-12-12. These are documentation checks. Only the versions in the execution log were tested locally.

## Scientific basis

The [DESeq2 package page](https://bioconductor.org/packages/DESeq2/) pointed to 1.54.1 at review. The [release vignette](https://bioconductor.org/packages/release/bioc/vignettes/DESeq2/inst/doc/DESeq2.html) sections on factor levels, contrasts and interactions describe how the two levels in a three-string contrast define direction and how interactions change interpretation. The release page moves. We target the installed 1.46.0 manual and vignette from Bioconductor 3.20. The [archived HTML](https://bioconductor.org/packages/3.20/bioc/vignettes/DESeq2/inst/doc/DESeq2.html) was unavailable via the web reader.

## Overlap review

| Source and section | Existing capability and implication |
| --- | --- |
| [nf-core/rnaseq 3.28.0](https://nf-co.re/rnaseq/3.28.0), introduction | Produces counts and extensive QC. This demonstration starts with counts. |
| [nf-core/differentialabundance 2.0.0](https://nf-co.re/differentialabundance/2.0.0/docs/usage), contrasts file | A close overlap. Reference and target already declare direction and drive the workflow. A separate protocol could be compared with that declaration. Copying the same file into both roles can repeat an error. |
| [seq2science](https://vanheeringen-lab.github.io/seq2science/content/DESeq2.html), design contrasts | Ordered groups already encode the desired direction. |
| [limma](https://bioconductor.org/packages/limma/), [manual pp. 115–116](https://bioconductor.org/packages/release/bioc/manuals/limma/man/limma.pdf), makeContrasts | Encodes linear comparisons in a matrix. Arbitrary coefficient vectors are outside this audit. |
| [nf-schema](https://nextflow-io.github.io/nf-schema/latest/), introduction | Validates parameters and sample sheets. A syntactically valid reversal can meet such a schema. |
| [nf-test](https://www.nf-test.com/), writing assertions and tests | Process and workflow tests, files and snapshots could check the comparison against an independent expectation. |
| [MultiQC](https://seqera.io/multiqc/), overview | Aggregates analysis results for review. An audit could feed a QC report. |
| [Tea](https://tea-lang.org/), overview | Captures hypotheses and domain knowledge to select statistical tests. Formalizing intent is established work. |
| [statcheck 1.6.1](https://cran.r-project.org/web/packages/statcheck/index.html), description | Rechecks reported significance tests against statistics and degrees of freedom. Reporting consistency can be tested independently of intent. |
| [Baggerly and Coombes](https://arxiv.org/abs/1010.1092), abstract and case series | Five forensic examples in genomics show precedents for studying and explaining reproducible processing errors. |
| [W3C PROV overview](https://www.w3.org/TR/prov-overview/) (2013), abstract, and [Workflow Run RO-Crate](https://www.researchobject.org/workflow-run-crate/), profiles | Input and output entities, execution activities and related agents can be represented in established provenance formats. Keep a small typed record here. Evaluate a profile mapping before expanding. No standards compliance claim. |

Targeted searches covered reversed DESeq2 contrasts and direction checks, intent manifests, statistical validators and reproducible genomics error collections. The narrow contribution tested here is joining an independent declaration to a captured call, DESeq2's own description and digested files, with a worked counterexample. The same check could be scripted in an existing pipeline. This review cannot establish novelty, prevalence, better detection, or that a given pipeline lacks an equivalent check. No external tool comparison was run.

## Pinned documentation

DESeq2 1.46.0, published 2024-10-29, LGPL ≥3, Bioconductor 3.20. Inspected the downloaded package's own `doc/DESeq2.Rmd` and rendered HTML. For a local copy run `system.file("doc", "DESeq2.Rmd", package="DESeq2")` in R. The pinned version takes precedence over web release pages.

- Factor levels (lines 596–613) and differential expression analysis (650–672). The simple default uses the last factor's last level over its reference when the last variable is a factor. Implicit alphabetical ordering can put the wrong group first. Explicit selection avoids relying on that order. No frequency estimate follows.
- Result columns (972–980) and multifactor designs (1168–1175). The explicit vector supplies factor, numerator, denominator. The log2 fold change column's mcols description identifies the comparison. DESeq2 prints it too.
- Interactions (1603–1611). An additive model adjusts for the other covariates. With an interaction the main condition effect can be specific to a reference group. The rule declines this case.
- Contrasts (2572–2583). Replacing the contrast vector by its negative changes the sign of its product with fitted coefficients and preserves the quadratic variance term. Under the same two-sided Wald test, expect negated statistics and unchanged standard errors and p-values. Verify adjusted values and filtering empirically as well.

The archived online PDF could not be retrieved. Checked the installed `help("results", package="DESeq2")` for 1.46.0 directly, including Arguments, Details and Value. It confirms the three-element order, separate list and numeric representations, simple default level selection and access to metadata through mcols. It identifies the six native columns, the Wald ratio and its two-tailed p-value. This is the authority used for the adapter. The definition of the comparison is visible in DESeq2. A mismatch can escape notice if the user does not compare it to the question.
