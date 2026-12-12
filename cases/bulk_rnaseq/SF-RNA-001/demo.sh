#!/usr/bin/env bash
# Reserve a fresh destination so a second invocation preserves previous results.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root=$(cd -- "$here/../../.." && pwd)
mkdir -p "$root/artifacts"
run=$(mktemp -d "$root/artifacts/demo.XXXXXXXX")
art="$run/SF-RNA-001"
bash "$here/reproduce.sh" "$art"

expect_exit() {
    local want=$1 got=0
    shift
    "$@" || got=$?
    if (( got != want )); then
        echo "Expected exit $want, observed $got" >&2
        exit 1
    fi
}

expect_exit 1 silentfail audit --intent "$here/intent.yaml" --analysis "$art/flawed" --out "$art/reports/flawed"
expect_exit 0 silentfail audit --intent "$here/intent.yaml" --analysis "$art/corrected" --out "$art/reports/corrected"
expect_exit 0 silentfail audit --intent "$here/intent_reversed.yaml" --analysis "$art/flawed" --out "$art/reports/alternative"
echo "Reports in $art/reports"
