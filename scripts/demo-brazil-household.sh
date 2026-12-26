#!/usr/bin/env bash
set -euo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
binary=${LEDGELINE_BIN:-"$repo/target/debug/ledgeline"}
if [[ ! -x "$binary" ]]; then
    echo 'Build Ledgeline first or set LEDGELINE_BIN to its executable.' >&2
    exit 1
fi

demo_dir=$(mktemp -d /tmp/ledgeline-brazil-demo.XXXXXX)
mkdir -p "$demo_dir/books" "$demo_dir/config" "$demo_dir/cache" "$demo_dir/data"
cp "$repo/fixtures/brazil-household/demo.journal" "$demo_dir/books/demo.journal"
if [[ -f "$repo/fixtures/brazil-household/ledgeline.toml" ]]; then
    cp "$repo/fixtures/brazil-household/ledgeline.toml" "$demo_dir/books/ledgeline.toml"
fi
echo "Synthetic demo and isolated app settings: $demo_dir"
env -i PATH="$PATH" \
    XDG_CONFIG_HOME="$demo_dir/config" \
    XDG_CACHE_HOME="$demo_dir/cache" \
    XDG_DATA_HOME="$demo_dir/data" \
    LEDGELINE_CONFIG_DIR="$demo_dir/config/ledgeline" \
    LEDGELINE_DATA_DIR="$demo_dir/data/ledgeline" \
    LEDGELINE_IGNORE_USER_HLEDGER_CONF=1 \
    LEDGELINE_UI_PREFS_IN_BROWSER=1 \
    "$binary" --server "$demo_dir/books/demo.journal" --port "${1:-5067}"
