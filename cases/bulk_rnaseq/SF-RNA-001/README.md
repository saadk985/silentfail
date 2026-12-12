# SF-RNA-001 · The Reversed Contrast

Version 0.1.0 · SilentFail project, Codex-assisted · **internally_reproduced**  
Deterministic given supported evidence · method_configuration and interpretation

## The question

How does treatment change expression relative to control? [The declaration](intent.yaml) makes treatment the numerator and control the denominator. If treatment increases expression, its log2 ratio should be positive for that comparison.

Both calls below are legitimate. DESeq2 uses the factor, numerator and denominator in that order. It reports the comparison in the results metadata. A reversal is silent only if nobody checks it against the intended question.

```r
# Directions shown here. The adapter specifies all testing options.
results(dds, contrast = c("condition", "control", "treatment"))
results(dds, contrast = c("condition", "treatment", "control"))
```

## Reproduce and inspect

Follow the [locked setup](../../../README.md). From the repository root run the following commands.

```bash
source .venv/bin/activate
bash cases/bulk_rnaseq/SF-RNA-001/demo.sh
SILENTFAIL_REQUIRE_INTEGRATION=1 python -m pytest -q -s integration
```

To run the analysis alone use `bash cases/bulk_rnaseq/SF-RNA-001/reproduce.sh`. It defaults to `artifacts/SF-RNA-001` and refuses to replace a previous run. The demo uses a fresh run directory each time. Compare `flawed/results.tsv` to `corrected/results.tsv` by gene_id. Look at each adjacent `evidence.json` for the recorded call, comparison description, input digests and common fit_id. Each bundle has its own run_id and session_info.txt. The demo's reports are in `reports/{flawed,corrected,alternative}`.

| Observed with DESeq2 1.46.0 | Flawed for this intent | Corrected |
| --- | --- | --- |
| Direction | control over treatment | treatment over control |
| gene_0001 log2 fold change | −2.248887 | +2.248887 |
| gene_0001 Wald statistic | −9.206160 | +9.206160 |
| gene_0001 adjusted p-value | 1.3520 × 10⁻¹⁸ | 1.3520 × 10⁻¹⁸ |
| Audit against intent.yaml | FAIL · REVERSED_CONTRAST | PASS · COMPARISON_MATCHES_INTENT |

The small adjusted p-value in both columns does not identify the intended direction. Reading the first column as treatment relative to control would reverse the reported effect. Confirm the protocol, select the corresponding explicit contrast, then export fresh results and evidence. If control relative to treatment was intended, use [the alternative declaration](intent_reversed.yaml). The original flawed bundle then passes unchanged.

## Fixture and acceptance criteria

[generate_data.R](generate_data.R) makes original synthetic counts for 400 genes and 12 independent samples, six per group, with varying library factors. The negative binomial has mean equal to baseline expression times the sample factor times the simulated treatment multiplier. Its size is inverse dispersion. Baselines span the sampling range 40–500, dispersions 0.04–0.16. Forty genes have true log2 fold change +2, forty −2 and 320 zero. Seed 20461 and RNG details are recorded in input/generation.log. The simulation uses base R 4.4.3 and no external data. The separate truth table only enters validation. Reuse terms await owner approval, with CC0 proposed for these generated data.

[run_analysis.R](run_analysis.R) fits one `~ condition` model with explicit control reference and mean dispersion trend. This simple trend avoids data-dependent trend selection in the fixture. Both exports use the same two-sided Wald fit with zero threshold, greaterAbs, BH, alpha 0.1, independent filtering and Cook's cutoff enabled, without shrinkage. Tables use sorted IDs, native result columns, 17 significant digits, NA, UTF-8 and LF endings.

[case.yaml](case.yaml) fixed the acceptance thresholds before the first fit. [The R validator](validate_reproduction.R) and [independent Python calculation](../../../integration/test_sf_rna_001.py) found 400 informative genes and maximum absolute discrepancy 0 across all six columns at tolerance 1e-10. Log2 fold change and stat were negated. baseMean, lfcSE, pvalue and padj were unchanged. All 35 treatment-up genes with simulated baseline ≥100 and true log2 effect ≥2 had positive corrected and negative flawed effects. Minimum requirements were 15 selected and 90% concordant. No claim depends on a particular gene being significant.

## Detection boundary

The [rule](../../../src/silentfail/rules/contrast.py) compares labels exactly. It needs a separate intent, a completed DESeq2 record, a supported explicit contrast, additive main effects and matching artifact hashes. The adapter reads back the log2 fold change description and refuses to complete if it disagrees. A mismatched label can reflect spelling or a stale declaration. A researcher must resolve that ambiguity. Internally consistent hand edits can escape detection, as can shared errors in intent and code.

This deliberately simple example does not measure the frequency of reversal. Factor order combined with a default call or coefficient selection is a plausible practical route. Alphabetical ordering can choose an unintended reference. Default results, name or coefficient selection, numeric and list contrasts, interaction models and shrinkage remain unverified. The adapter does not reconstruct an uninstrumented script. No general inference about sample provenance, confounding, clinical use or biological validity follows. No external reviewer has assessed this case.

See [source notes](../../../docs/SCIENTIFIC_SOURCES.md) for the pinned DESeq2 1.46.0 results help (Arguments, Details and Value), vignette sections on factor levels, result columns, interactions and contrasts, and [implementation log](../../../docs/IMPLEMENTATION_LOG.md) for observed descriptions, digests and the environment.
