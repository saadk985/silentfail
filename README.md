# SilentFail v0.1

Does the comparison recorded by DESeq2 match the comparison you asked for? This local demonstration checks one explicit bulk RNA-seq contrast against a separate intent file. See the [case](cases/bulk_rnaseq/SF-RNA-001/README.md), [scope](docs/ARCHITECTURE.md) and [implementation log](docs/IMPLEMENTATION_LOG.md).

## Local setup

Use Linux x86-64 and Python 3.14.7 for the tested lock. The package targets Python 3.11+ on POSIX. Native Windows is unsupported. Use a Linux environment in WSL if needed.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r environment/python.lock
python -m pip install --no-build-isolation -e '.[dev]'
python -m pytest
```

For development without the lock, `python -m pip install -e '.[dev]'` also declares the dependencies. Only reproduction and integration need R.

Install the pinned R environment from the root using Conda. Leave the Python virtual environment active. The reproduction script finds R in `environment/.r`. The initial dependency install needs network access unless all packages, including GenomeInfoDbData, are cached.

```bash
conda create -y --prefix ./environment/.r --file environment/conda-linux-64.lock
SILENTFAIL_REQUIRE_INTEGRATION=1 python -m pytest -q -s integration
```

The Linux lock includes R 4.4.3, Bioconductor 3.20, DESeq2 1.46.0, digest 0.6.39, jsonlite 2.0.0 and yaml 2.3.12. An optional container recipe is in [environment](environment/Dockerfile). From the repository root, build with `docker build --platform linux/amd64 -f environment/Dockerfile -t silentfail-local .` and run with `docker run --rm --network none silentfail-local`. The container and hosted CI remain untested.

## Run the demonstration

If the dependencies are already installed in this workspace, start here. This script creates a new directory on each invocation and prints the report location.

```bash
source .venv/bin/activate
bash cases/bulk_rnaseq/SF-RNA-001/demo.sh
```

Both analyses complete normally. One fitted object supplies two unshrunken results. The same reversed output can earn two different audit decisions because the question changes.

| Declaration | Bundle | Finding | Exit |
| --- | --- | --- | --- |
| Treatment over control | flawed | FAIL · REVERSED_CONTRAST | 1 |
| Treatment over control | corrected | PASS · COMPARISON_MATCHES_INTENT | 0 |
| Control over treatment | flawed | PASS · COMPARISON_MATCHES_INTENT | 0 |

## Run each step yourself

From a fresh checkout after setup, or use the existing bundles if already generated. The default destination is preserved on subsequent runs. For another location, pass one unused directory to `reproduce.sh` and adjust `art` accordingly.

```bash
set -euo pipefail
case_dir=cases/bulk_rnaseq/SF-RNA-001
art=artifacts/SF-RNA-001
bash "$case_dir/reproduce.sh"

code=0
silentfail audit --intent "$case_dir/intent.yaml" --analysis "$art/flawed" \
  --out "$art/reports/flawed" || code=$?
test "$code" -eq 1
silentfail audit --intent "$case_dir/intent.yaml" --analysis "$art/corrected" \
  --out "$art/reports/corrected"
silentfail audit --intent "$case_dir/intent_reversed.yaml" --analysis "$art/flawed" \
  --out "$art/reports/alternative"
```

Open each `report.html` locally or inspect `report.json`. Use `silentfail audit --help` for flags. Existing reports cause exit 2 unless `--force` is given, which replaces only those two filenames. The report directory must be outside the analysis bundle. Set `SOURCE_DATE_EPOCH` in whole seconds to reproduce reports for the same evidence. Run and fit IDs change on new analyses.

## Read the verdict narrowly

- **0** requires at least one applicable PASS with no concerns. It establishes agreement for this rule only.
- **1** means at least one supported contradiction (FAIL).
- **2** means the audit itself failed, for example invalid input, unsafe paths or output conflicts.
- **3** means WARNING, NOT_VERIFIED or NO_APPLICABLE_CHECKS. Missing evidence or a missing or changed artifact is unverified. An out-of-domain intent is NOT_APPLICABLE. Warnings are reserved for future rules.

The audit checks explicit factor contrasts under additive main effects only. No assessment of sample identity, confounding, statistical significance or biological truth is implied. DESeq2 reports what it computed. Default comparisons, coefficient selection, interactions and shrinkage remain outside this rule.

**Integrity has limits.** Consistent hand edits to both the comparison and its recorded description can go undetected even with an intact result digest. The same mistake can also enter the intent and the code. Prefer a protocol or a collaborator's independently recorded question. A CSV on its own is insufficient. All audits run locally without telemetry. R session files can contain local library paths and stay in the bundle.

[Case and observed results](cases/bulk_rnaseq/SF-RNA-001/README.md) · [File contracts](docs/ARCHITECTURE.md) · [Source and overlap review](docs/SCIENTIFIC_SOURCES.md) · [Review standard](docs/CASE_STANDARD.md) · [Implementation record](docs/IMPLEMENTATION_LOG.md)

This is a locally reproduced prototype. External scientific review, naming, licensing and public release remain pending.
