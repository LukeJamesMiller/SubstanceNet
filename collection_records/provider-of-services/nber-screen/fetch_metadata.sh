#!/usr/bin/env bash
# Preserve metadata responses and errors; do not follow redirects implicitly.
set -u
label="$1"
address="$2"
method="${3:-GET}"
shift $(( $# >= 3 ? 3 : 2 ))
root="evidence/${label}"
if [[ -e "${root}.url" ]]; then exit 9; fi
printf '%s\n' "$address" > "${root}.url"
date -u +%FT%TZ > "${root}.time"
method_flags=()
if [[ "$method" == HEAD ]]; then method_flags+=(--head); fi
curl --silent --show-error --connect-timeout 5 --max-time 20 --max-filesize 5000000 --proto '=https,http' --user-agent 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)' "${method_flags[@]}" --dump-header "${root}.headers" --output "${root}.body" --write-out '%{http_code} %{size_download} %{url_effective}\n' "$@" "$address" > "${root}.result" 2> "${root}.error"
code=$?
printf '%s\n' "$code" > "${root}.exit"
cat "${root}.result" "${root}.error"
exit "$code"
