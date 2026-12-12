# Implementation log

SilentFail_EXECUTION.md revision **1.1**  
SHA-256 `d13e1b6cda5e12a40eaeebecacb6e4119949fc731079c8d2acffa696aeaf482d`

## 2026-12-12 · initial inspection

- Inspected with `ls -la`, `find`, `git status --short --branch`, `sha256sum`, `command -v`, `python --version` and `python -m pip list`. Fedora 44 linux-64, Python 3.14.7, Conda 26.7.1. No existing checkout, project files, conventions or tests. Initialized main after checking outside the read-only Git mount. No commit, push or publication.
- R, Bioconductor and DESeq2 absent initially. Sandbox DNS unavailable. Approved network access to Bioconda and PyPI worked. Started the isolated R install during the source review. Created .venv with `python -m venv .venv` and pinned Python packages with `python -m pip freeze --all` before installing the local package.
- Before any fit, fixed the thresholds in case.yaml. Of 400 genes (40 up, 40 down), require at least 15 up with true log2 effect ≥2 and simulated control mean ≥100. At least 90% of that entire subset must have both expected signs. At least 50 paired finite effects must exceed 1e-8 in magnitude to count as informative. Compare all finite pairs including near-zero values at absolute tolerance 1e-10, allowing small double-precision rounding in contrast algebra on a single fit exported with 17 significant digits. Check non-finite patterns separately. Keep thresholds fixed on discrepancies.
- Licensing recommendation pending owner approval. Consider Apache-2.0 for original code, CC BY 4.0 for lessons, CC0 for original generated counts, metadata and truth. No license grant yet. Generate locally from scratch. Before redistribution inventory dependencies and their licenses and keep applicable notices, attribution and source offers. In particular review DESeq2 and R copyleft terms if shipping binaries or an image. No third-party data included.

## M0 baseline

Created the package, taxonomy, models, preliminary JSON schemas, case and intent declarations, Python lock, setup, scope and case standard. Documented prior art and the pending pinned-document check in SCIENTIFIC_SOURCES.md. Ran `python -m pip install --no-build-isolation -e '.[dev]'`, `python -m silentfail.models`, and `python -m pytest -q` (12 passed, 0 failed or skipped). Evidence fields remain provisional until the real call. Worked on input safety while the Conda download proceeded.

## M1 development

- While the 392 MiB Conda environment downloaded, wrote provisional Python decisions and CLI plumbing, plus the generator and validator. The R wrapper, evidence contract and numerical expectations require checking against actual output. This parallel ordering shortens installation wait time without using fixtures as reproduction evidence.
- Ran `python -m pytest -q` after input handling (25 passed), then after rule, CLI, offline reports and fixture tests (96 passed). No skips or failures. Exercised all three help/version commands. Checked `bash -n cases/bulk_rnaseq/SF-RNA-001/reproduce.sh` and `python -m compileall -q src`. Read the cached 1.46.0 package vignette and DESCRIPTION while installation continued.

## Reproduction and handoff · 2026-12-12

**M0 COMPLETE · M1 COMPLETE locally · internally_reproduced.** The milestone gate concerns this fixture only. No independent domain review. No M2 work.

### Environment and commands

Fedora Linux 44 x86-64, CPython 3.14.7, Pydantic 2.14.4, PyYAML 6.0.4, pytest 9.2.0. See environment/python.lock. Conda 26.7.1 installed R 4.4.3, BiocVersion 3.20.0, DESeq2 1.46.0, jsonlite 2.0.0, digest 0.6.39 and yaml 2.3.12. The 163-package explicit Linux lock includes archive SHA-256 values. GenomeInfoDbData also uses Bioconda's post-link installer. See each bundle's session_info.txt for R packages and BLAS. Only this platform and dependency combination was tested.

```bash
conda create -y --prefix ./environment/.r --override-channels -c conda-forge -c bioconda --strict-channel-priority "r-base=4.4" "bioconductor-deseq2=1.46.0" "bioconductor-biocversion=3.20" r-jsonlite r-digest r-yaml
conda list --prefix ./environment/.r --explicit --sha256 > environment/conda-linux-64.lock
```

Checked the installed `help("results", package="DESeq2")` and the pinned vignette before fitting. The smoke fit used `Rscript --vanilla artifacts/smoke.R` with makeExampleDESeqDataSet (200 genes, 12 samples, seed 1) and an explicit B over A contrast. Fit and metadata succeeded. The sandbox denied timedatectl during the smoke session display. The case scripts set TZ=UTC and LC_ALL=C. No warning recurred in the reproduction.

Ran the generator twice in fresh input directories with Rscript --vanilla, compared with diff and sha256sum, then ran run_analysis.R and validate_reproduction.R directly. Confirmed the provisional metadata format against the actual native columns and mcols before finalizing v1. Used a shared Wald fit with a mean dispersion trend, no coefficient prior and no shrinkage. R's observed formula string is `~condition`. Direct commands for the main run and three audits are in [the README](../README.md). R returned 0 for the paired process. Both exports completed, with one shared fit ID and separate run IDs. There are no separate R subprocess statuses for the two calls.

| Bundle | Verbatim DESeq2 log2FoldChange description | Audit with treatment over control |
| --- | --- | --- |
| flawed | `log2 fold change (MLE): condition control vs treatment` | FAIL · REVERSED_CONTRAST · 1 |
| corrected | `log2 fold change (MLE): condition treatment vs control` | PASS · COMPARISON_MATCHES_INTENT · 0 |

Against intent_reversed.yaml the flawed bundle passed unchanged (0). On copies of actual results the integration test observed NOT_VERIFIED for a changed file (ARTIFACT_DIGEST_MISMATCH, 3) and absent evidence (EVIDENCE_MISSING, 3). Original digests were preserved. All three default JSON and HTML report pairs in artifacts/SF-RNA-001/reports were rechecked against the final implementation with their original audit timestamps.

### Numerical observations

R and Python independently read both files by gene ID. All six columns had 400 finite pairs. All 400 effects exceeded the near-zero threshold. Maximum absolute error was **0** for negation of log2FoldChange and stat, and **0** for equality of baseMean, lfcSE, pvalue and padj. The pre-registered joint direction criterion passed for **35 of 35** selected genes. No tolerance, threshold or invariant was changed.

Two clean reproductions in the required integration test matched byte-for-byte by SHA-256 on each input TSV and both results. Also recreated the locked R environment from cache with `conda create -y --offline --prefix "$check/r" --file environment/conda-linux-64.lock` in a fresh temporary directory. Re-ran the three scripts with its Rscript and compared inputs with diff and results with cmp. Both matched. Session paths, fit and run IDs, evidence and audit timestamps are outside the cross-run identity claim.

| File | Observed SHA-256 |
| --- | --- |
| input/counts.tsv | `1aff964ccf2003b4ea7fe9213d8dfa4b02ce21eabf7d0d57605138d1d08ce65e` |
| input/metadata.tsv | `dc2c626aa31715204c901b436f32dbd8aa06b9cab388023d8b0eafa745ebdba2` |
| input/simulation_truth.tsv | `6fb4466f9c3b1d6e744810f8c05ee055a2d10c520493a571fb032965dff8ef9d` |
| flawed/results.tsv | `1a6dddf0ace486d9cc1e00c65c9668bdbcd68bcc1e25c1568f4c7c4b2122dcaf` |
| corrected/results.tsv | `c5932764fc385e5bcb504cea234888d3bfaa99e1944debe049f9fbdce6236528` |

### Checks and limits

- `python -m pytest -q -W error` after schema regeneration and extra invalid-input tests passed 104, failed 0, skipped 0. Unit evidence is simulated and labeled. The tests exercise the actual decision and CLI code.
- `SILENTFAIL_REQUIRE_INTEGRATION=1 python -m pytest -q -s integration` passed 1, failed 0, skipped 0, twice during development. Each invocation ran two complete real reproductions. A separate negative control with `-m 'not integration'` deliberately deselected the one test and the coverage hook returned 1 as required. No integration success was counted for that probe.
- `bash cases/bulk_rnaseq/SF-RNA-001/demo.sh` passed. `python -m pip check` found no broken requirements. `python -m pip wheel --no-deps --no-build-isolation . -w artifacts/wheels` built the local wheel. Checked local Markdown links, CI YAML and required flag. Hosted Actions and the optional Dockerfile were not run.
- The [case](../cases/bulk_rnaseq/SF-RNA-001/README.md), [rule](../src/silentfail/rules/contrast.py), [architecture](ARCHITECTURE.md) and [sources](SCIENTIFIC_SOURCES.md) describe scope and decisions. Explicit null means comparison unavailable. Absence of the required key is a schema error. Symlinks within bundles are rejected even when their target would remain inside. These choices favor an inspectable, narrow contract.
- Consistently edited evidence and an erroneous intent shared by the analyst and code remain undetectable. No prevalence, general reliability or novelty claim. Next step for owner review is to compare the case and its scope with an independently written protocol and have a qualified DESeq2 reviewer examine the observed evidence before expansion.
