# SilentFail

Scope is M0 and M1 only. See docs/IMPLEMENTATION_LOG.md for verified status. Wait for owner review before M2. Preserve existing work. Do not deploy, publish, register, push or finalize licenses without approval.

From the root, create the locked environments as in README.md. Activate .venv, install with `python -m pip install --no-build-isolation -e '.[dev]'` and run `python -m pytest -q`. Regenerate schemas with `python -m silentfail.models`. Run `SILENTFAIL_REQUIRE_INTEGRATION=1 python -m pytest -q -s integration` separately. A skip is never integration success.

Use only synthetic data, offline local audits and deterministic decisions. Never upload inputs, execute bundles, add telemetry, infer intent from signs or claim general validity. Only real pinned DESeq2 counts as a reproduction. Keep unit fixtures identified. Trust the pinned help and vignette on method behavior. On a conflicting scientific result, stop at the affected gate and record it. Do not tune criteria, expectations or tolerances to pass. Record changes, checks, skips, limitations and deviations in the log.
