# The audit boundary

Keep the question, the recorded call, and the exported result distinct. A researcher supplies one intent independently of the analysis bundle if possible. A local adapter runs both explicit three-string contrasts on one fitted object and records the result metadata. The Python auditor reads the supplied files, checks each listed artifact, then sends typed values to a rule with no filesystem access. Reports preserve the decision, digests and limits. No data leave the machine.

Only SF-RNA-001 applies, to bulk_rnaseq and DESeq2, unshrunken results, an explicit factor contrast, and additive main effects. Accept simple identifiers joined by plus, with an optional leading tilde and a single occurrence of the declared factor. Require the executed factor in the formula too. Reject interactions, functions, transformations, intercept changes, repeated terms and ambiguous syntax. No R evaluation. No guessing a default, coefficient, vector or list contrast. No inference from signs. Spelling, case and whitespace are significant in comparisons.

| Finding | Meaning |
| --- | --- |
| PASS | This declared and executed comparison agreed. |
| FAIL | Verified records establish a reversal or another mismatch relative to the declaration. |
| WARNING | A plausible concern deserves investigation. Reserved for later checks. |
| NOT_VERIFIED | Evidence is missing, incomplete, inconsistent, outside supported scope or fails integrity checks. |
| NOT_APPLICABLE | The declaration is outside the rule's domain. |

Invalid files, schema versions, unsafe paths and failed audit operations are technical errors (2). Otherwise any failure wins (1), then any warning or unverified finding, or no applicable check (3). Only an applicable pass without concerns earns 0. There is no overall validity score.

Digests bind bytes only. An internally consistent edit of evidence, an incorrect intent, or inaccurate instrumentation can go undetected. Input hashes are recorded by logical name for provenance. Only listed bundle artifacts are verified by the CLI. Reproduction tests separately compare input hashes to the generated files. Study design, sample identity, significance, biological conclusions and clinical decisions remain unassessed. No automatic correction or arbitrary script inspection.

## File contracts and safety

- Use UTF-8 YAML for intent and UTF-8 JSON for evidence. Each is limited to 1 MiB. The loader extends SafeLoader to reject aliases and repeated keys. JSON duplicate keys and non-standard constants are errors too. Pydantic uses strict types, finite numbers, explicit versions and forbidden extra fields. Regenerate the five contracts from the repository root with `python -m silentfail.models`. The Python cross-field checks also enforce distinct levels.
- The comparison field is required. Use `null` to record an unavailable comparison or `{"kind":"unsupported","form":"name"}` for a known unsupported form. An omitted key, a misspelled field or a malformed explicit contrast violates v1. A missing evidence file in an existing directory yields EVIDENCE_MISSING. The entire analysis directory must exist.
- An explicit contrast has kind `factor_contrast`, factor, numerator and denominator. If provided, levels must contain both recorded labels. If present, the description must match the observed DESeq2 1.46.0 format exactly. Missing optional provenance weakens traceability. The rule does not authenticate a method version. Only the pinned adapter has been tested.
- Check every declared result and supporting file using SHA-256 in 64 KiB blocks, at most 256 MiB per artifact. Reject absolute, traversal and symlink paths. Open regular files relative to directory descriptors and never execute bundle content. Unknown or unsafe files in the supplied contracts cause technical errors even if the rule would be out of domain. Unlisted files are ignored.
- Reports contain the supplied declaration, recorded comparison, file verification, coverage, findings and a UTC timestamp. They exclude raw tables. Output directories cannot traverse symlinks or contain parent-directory components. Report replacements are atomic per file. Concurrent edits to the bundle or output during the audit are unsupported.
- A reproduction requires a fresh destination. Write each bundle in a staging directory, install evidence last, validate both outputs in R and publish the entire run by a same-filesystem rename. Ordinary failures clean the staging directory. SIGKILL or a power loss may leave hidden staging files. The script requires GNU mv on Linux.
