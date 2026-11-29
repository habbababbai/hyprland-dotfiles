#!/usr/bin/env bash
set -euo pipefail
geometry=$(slurp) || exit 0
[[ -n "$geometry" ]] || exit 0
image=$(mktemp)
trap 'rm -f -- "$image"' EXIT
grim -g "$geometry" "$image"
wl-copy --type image/png < "$image"
