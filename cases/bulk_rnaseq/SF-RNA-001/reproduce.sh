#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/../../.." && pwd)
dest=${1:-"$root/artifacts/SF-RNA-001"}
if (( $# > 1 )) || [[ -z "$dest" || -e "$dest" || -L "$dest" ]]; then
    echo "Supply one fresh destination. Existing runs are preserved." >&2
    exit 2
fi
if [[ -x "$root/environment/.r/bin/Rscript" ]]; then
    export PATH="$root/environment/.r/bin:$PATH"
fi
export LC_ALL=C TZ=UTC OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p -- "$(dirname -- "$dest")"
stage=$(mktemp -d -- "$(dirname -- "$dest")/.sf-rna-001.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
Rscript --vanilla "$here/generate_data.R" "$stage/input"
Rscript --vanilla "$here/run_analysis.R" "$stage"
Rscript --vanilla "$here/validate_reproduction.R" "$stage" "$here/case.yaml"
mv -Tn -- "$stage" "$dest"
[[ ! -e "$stage" ]] || { echo "Destination already in use" >&2; exit 2; }
trap - EXIT
echo "Reproduced SF-RNA-001 in $dest"
